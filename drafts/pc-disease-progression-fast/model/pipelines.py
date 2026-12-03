"""Training pipelines for pc-disease-progression-fast; see pipelines.proposed.md.

One fixed tree runs the EMBARK, LATITUDE, ARCHES, PEACE-1, PREVAIL and KEYNOTE-921
regimens. Every stage is written out explicitly; edit the tree in _Assemble to add or
remove arms.

Each stage holds one constant regimen, assigned by a single event at stage time 0 that
sets every drug input (including zeros). No state, growth reference or immune pool is
reset at a boundary; the first stage starts from the population's initial conditions.
Time unit is day (the design's model-wide unit).

Three pipelines share the tree:

    training        the full tree, scored by constraints/training/
    reachable       the stages a patient can reach without distant detection
                    (REACHABLE_STAGES; formerly problem_reachable.py), scored by
                    constraints/reachable/
    reachable_data  the EMBARK arms without metastasis (DATA_STAGES; formerly
                    problem_reachable_data.py), scored by constraints/reachable_data/

Each pipeline's stage output times include its own constraint table's times, as the
former Problem subclasses did through their constraints directories.
"""

import os
from pathlib import Path

import pandas
import torch

from turin import Branch, Event, EventAction, Sequence, SimulationStatus, Stage
from turin.core import NamedTensor

from extensions.inputs import DATA_STAGES, PIPELINE_INPUTS, REACHABLE_STAGES


WORKSPACE = Path(__file__).resolve().parents[1]


DRUG_INPUTS = {
    "ADT": ("systemic.ADT",),
    "Abiraterone": ("systemic.Abiraterone", "tumor.Abiraterone"),
    "Enzalutamide": ("tumor.Enzalutamide",),
    "Docetaxel": ("tumor.Docetaxel",),
    "Cabazitaxel": ("tumor.Cabazitaxel",),
    "PD1_blockade": ("tumor.PD1_blockade",),
    "JNJ_6143": ("tumor.JNJ_6143",),
}


def _RegimenEvent(*drugs_on):
    """Stage-start event setting the named drugs to reference exposure 1.0 and all others to 0.0."""
    unknown = set(drugs_on) - set(DRUG_INPUTS)
    if unknown:
        raise ValueError(f"Unknown drugs in regimen: {sorted(unknown)}")
    assignments = {
        name: (1.0 if drug in drugs_on else 0.0)
        for drug, names in DRUG_INPUTS.items()
        for name in names
    }
    label = "_".join(drugs_on) if drugs_on else "no_drug"
    return Event(f"set_regimen_{label}", {0.0}, EventAction(assignments))


class _PSAProgressionTracker:
    """PCWG3-as-applied PSA progression, with optional castrate condition and
    optional radiographic progression.

    Progression: PSA at least 25% and at least 2 ug/L above the running nadir,
    confirmed by a second qualifying value at least psa_confirm_days later. With
    require_castrate, systemic.Androgen must be at or below T_c at confirmation.
    The nadir is the lowest of the stage-start value and later checks. State is
    stage-local: it is reinitialized at stage time 0.

    With radiographic, progression also fires on the design's burden-proxy
    radiographic progression: the distant diameter d_ref x (Distant_burden /
    D_detection)^(1/3) at least max(1.2 x nadir, nadir + 5 mm) over earlier checks,
    while Distant_burden is at or above D_detection. It is unconfirmed and evaluated
    on the same check schedule as PSA.
    """

    # Per-patient bookkeeping is stored in the stage namespace under this tensor
    # name, one column per field. The object itself holds only configuration.
    tensor_name = "psa_progression"
    fields = ("PSA_nadir", "PSA_rise_time", "PSA_progressed", "Rad_nadir_diameter", "Rad_progressed")

    def __init__(self, require_castrate, confirm_days, T_c, radiographic=False,
                 D_detection=1.0, d_ref=10.0):
        # Configuration shared by Update (event action) and Progressed (event trigger).
        self.require_castrate = require_castrate
        self.confirm_days = float(confirm_days)
        self.T_c = float(T_c)
        self.radiographic = radiographic
        self.D_detection = float(D_detection)
        self.d_ref = float(d_ref)

    def _Diameter(self, distant):
        """Lumped distant diameter in mm."""
        return self.d_ref * (distant / self.D_detection).clamp_min(1e-12).pow(1 / 3)

    def Update(self, t, namespace, active):
        """Event action: advance the nadir, pending rise and progression flag at check time t."""
        # Current PSA, shape (pop, 1). Detached: bookkeeping is a discrete
        # decision and should not carry gradients.
        psa = namespace.Lookup(["systemic.PSA_tumor"]).detach()
        distant = namespace.Lookup(["tumor.Distant_burden"]).detach()
        diameter = self._Diameter(distant)

        # Stage start (or first check if t = 0 was skipped): the baseline PSA is
        # the initial nadir, no rise is pending (NaN) and nothing has progressed.
        if t == 0 or self.tensor_name not in namespace.map_named_tensors:
            values = torch.cat(
                [psa, torch.full_like(psa, float("nan")), torch.zeros_like(psa),
                 diameter, torch.zeros_like(psa)], -1
            )
            namespace.SetTensor(self.tensor_name, NamedTensor(list(self.fields), values))
            return

        # Bookkeeping from the previous check.
        nadir = namespace.Lookup(["PSA_nadir"])
        rise_time = namespace.Lookup(["PSA_rise_time"])
        progressed = namespace.Lookup(["PSA_progressed"])
        rad_nadir = namespace.Lookup(["Rad_nadir_diameter"])
        rad_progressed = namespace.Lookup(["Rad_progressed"])

        # PCWG3 as applied: PSA at least 25% and at least 2 ug/L above the nadir.
        qualifies = (psa >= 1.25 * nadir) & (psa >= nadir + 2.0)
        # A rise is pending if an earlier check qualified and has not lapsed.
        pending = ~torch.isnan(rise_time)
        # Confirmed: the pending rise still qualifies at least confirm_days later.
        confirmed = pending & qualifies & (t - rise_time >= self.confirm_days)
        # Castration resistance additionally requires castrate androgen at confirmation.
        # Otherwise the rise stays pending and can confirm at a later check.
        if self.require_castrate:
            androgen = namespace.Lookup(["systemic.Androgen"]).detach()
            confirmed = confirmed & (androgen <= self.T_c)

        # Rise time: start a new pending rise at t on a first qualifying value,
        # keep the original time while it keeps qualifying, and clear it (NaN)
        # when PSA no longer qualifies.
        new_rise_time = torch.where(
            qualifies & ~pending,
            torch.full_like(rise_time, float(t)),
            torch.where(qualifies, rise_time, torch.full_like(rise_time, float("nan"))),
        )
        # Nadir is the lowest PSA seen in this stage, baseline included. It is
        # updated after the qualification test so the rise is judged against
        # the prior nadir.
        new_nadir = torch.minimum(nadir, psa)
        # Progression is sticky: once confirmed it stays set for the stage.
        new_progressed = torch.where(confirmed, torch.ones_like(progressed), progressed)

        # Write back only for active (simulating) patients; others keep their values.
        mask = active.unsqueeze(-1)
        namespace["PSA_nadir"] = torch.where(mask, new_nadir, nadir)
        namespace["PSA_rise_time"] = torch.where(mask, new_rise_time, rise_time)
        namespace["PSA_progressed"] = torch.where(mask, new_progressed, progressed)

        # Burden-proxy radiographic progression against the nadir of earlier checks;
        # unconfirmed and sticky. The nadir is updated after the test.
        rad_qualifies = (distant >= self.D_detection) & (
            diameter >= torch.maximum(1.2 * rad_nadir, rad_nadir + 5.0))
        new_rad_progressed = torch.where(rad_qualifies, torch.ones_like(rad_progressed), rad_progressed)
        namespace["Rad_nadir_diameter"] = torch.where(mask, torch.minimum(rad_nadir, diameter), rad_nadir)
        namespace["Rad_progressed"] = torch.where(mask, new_rad_progressed, rad_progressed)

    def Progressed(self, t, namespace):
        """Event trigger: one boolean per patient, True once progression is confirmed."""
        # The kernel calls triggers for every patient even if Update never ran
        # (for example, all patients skipped at t = 0). Report no progression then.
        if self.tensor_name not in namespace.map_named_tensors:
            pop_size = len(namespace.GetTensor("Y").values)
            return torch.zeros(pop_size, dtype=torch.bool)
        # Flag is stored as 0/1 float; convert to a (pop,) boolean mask.
        progressed = namespace.Lookup(["PSA_progressed"]) > 0.5
        if self.radiographic:
            progressed = progressed | (namespace.Lookup(["Rad_progressed"]) > 0.5)
        return progressed.squeeze(-1)


def _HaltedIn(prior_traj_set, stage_name):
    return prior_traj_set[stage_name].sim_status == SimulationStatus.HALTED


def _Detected(universe, prior_traj_set):
    """Distant detection fired in the untreated stage."""
    return _HaltedIn(prior_traj_set, "untreated_to_metastatic")


def _CastrationResistant(universe, prior_traj_set):
    """Castration resistance fired on ADT (that stage includes only detected patients)."""
    return _HaltedIn(prior_traj_set, "ADT_to_mCRPC")


def _ARPIProgressed(universe, prior_traj_set):
    """PSA progression fired on prior enzalutamide (includes only castration-resistant patients)."""
    return _HaltedIn(prior_traj_set, "prior_ARPI_to_progression")


def _DistantDetected(t, namespace):
    """Distant burden at or above the detection threshold."""
    threshold = float(PIPELINE_INPUTS["D_detection_gigacell"])
    return (namespace.Lookup(["tumor.Distant_burden"]) >= threshold).squeeze(-1)


def _CheckDays(duration):
    """PSA check times from stage start through the stage duration."""
    step = float(PIPELINE_INPUTS["psa_check_days"])
    return set(torch.arange(0.0, duration + 1e-9, step).tolist())


def _ConstraintTimes(pipeline_name):
    """{stage name: set of times} from the pipeline's constraint table, if any."""
    path = WORKSPACE / "constraints" / pipeline_name / "constraints.csv"
    table = pandas.read_csv(path) if os.path.isfile(path) else pandas.DataFrame(columns=["Stage", "Time"])
    return {stage: {float(t) for t in group["Time"]} for stage, group in table.groupby("Stage")}


def _OutTimes(constraint_times, stage_name, duration, *schedules):
    """Visit grid, stage endpoints, event check times and the stage's constraint times."""
    step = float(PIPELINE_INPUTS["visit_days"])
    visits = set(torch.arange(0.0, duration, step).tolist()) if duration > 0 else set()
    times = visits | {0.0, float(duration)} | constraint_times.get(stage_name, set())
    for schedule in schedules:
        times |= {float(t) for t in schedule}
    return sorted(t for t in times if t <= duration)


def _PSAProgression(require_castrate, radiographic=False):
    s = PIPELINE_INPUTS
    return _PSAProgressionTracker(
        require_castrate, s["psa_confirm_days"], s["T_c_nmol_per_L"], radiographic,
        s["D_detection_gigacell"], s["d_ref_mm"],
    )


def _Assemble(pipeline_name, keep=None):
    """Build the training tree for a pipeline, keeping only the stages in `keep` (all when None).

    Stages and containers are constructed only for kept stages, so nothing unused is
    declared. A container with no kept children is dropped, as problem_reachable._Prune did.
    """
    s = PIPELINE_INPUTS
    constraint_times = _ConstraintTimes(pipeline_name)
    embark_days = float(s["embark_followup_days"])
    untreated_days = float(s["untreated_max_days"])
    scan_days = {float(t) for t in s["untreated_scan_days"]}
    mhspc_days = float(s["mhspc_followup_days"])
    peace1_doc_days = float(s["peace1_docetaxel_days"])
    peace1_after_days = mhspc_days - peace1_doc_days
    crpc_days = float(s["crpc_max_days"])
    mcrpc_days = float(s["mcrpc_followup_days"])
    arpi_days = float(s["arpi_max_days"])
    k921_doc_days = float(s["k921_docetaxel_days"])
    k921_after_days = float(s["k921_followup_days"]) - k921_doc_days

    # Regimens used more than three times.
    ADT_only = _RegimenEvent("ADT")
    ADT_enzalutamide = _RegimenEvent("ADT", "Enzalutamide")

    crpc_checks = _CheckDays(crpc_days)
    arpi_checks = _CheckDays(arpi_days)
    castration_resistance = _PSAProgression(require_castrate=True)
    arpi_progression = _PSAProgression(require_castrate=False, radiographic=True)

    def Make(name, duration, events, schedules=(), inclusion_criterion=None):
        return Stage(
            name,
            duration=duration,
            out_times=_OutTimes(constraint_times, name, duration, *schedules),
            events=events,
            inclusion_criterion=inclusion_criterion,
        )

    factories = {
        # ---- Shared start ----
        "entry": lambda: Stage("entry", duration=0.0, out_times=[0.0], events=[_RegimenEvent()]),
        # ---- EMBARK: nonmetastatic, from baseline ----
        "embark_leuprolide": lambda: Make("embark_leuprolide", embark_days, [ADT_only]),
        "embark_enza_leuprolide": lambda: Make("embark_enza_leuprolide", embark_days, [ADT_enzalutamide]),
        "embark_enza_mono": lambda: Make("embark_enza_mono", embark_days, [_RegimenEvent("Enzalutamide")]),
        # ---- Untreated progression to distant detection ----
        "untreated_to_metastatic": lambda: Make(
            "untreated_to_metastatic", untreated_days,
            [
                _RegimenEvent(),
                Event(
                    "distant_detection",
                    scan_days,
                    EventAction({}),
                    trigger_fn=_DistantDetected,
                    halt=True,
                ),
            ],
            schedules=(scan_days,),
        ),
        # ---- mHSPC: LATITUDE, ARCHES ----
        "mhspc_ADT": lambda: Make("mhspc_ADT", mhspc_days, [ADT_only], inclusion_criterion=_Detected),
        "mhspc_ADT_abi": lambda: Make("mhspc_ADT_abi", mhspc_days, [_RegimenEvent("ADT", "Abiraterone")], inclusion_criterion=_Detected),
        "mhspc_ADT_enza": lambda: Make("mhspc_ADT_enza", mhspc_days, [ADT_enzalutamide], inclusion_criterion=_Detected),
        # ---- mHSPC: PEACE-1 ----
        "peace1_ADT_doc": lambda: Make("peace1_ADT_doc", peace1_doc_days, [_RegimenEvent("ADT", "Docetaxel")], inclusion_criterion=_Detected),
        "peace1_ADT": lambda: Make("peace1_ADT", peace1_after_days, [ADT_only], inclusion_criterion=_Detected),
        "peace1_ADT_doc_abi": lambda: Make("peace1_ADT_doc_abi", peace1_doc_days, [_RegimenEvent("ADT", "Docetaxel", "Abiraterone")], inclusion_criterion=_Detected),
        "peace1_ADT_abi": lambda: Make("peace1_ADT_abi", peace1_after_days, [_RegimenEvent("ADT", "Abiraterone")], inclusion_criterion=_Detected),
        # ---- ADT to castration resistance ----
        "ADT_to_mCRPC": lambda: Make(
            "ADT_to_mCRPC", crpc_days,
            [
                ADT_only,
                Event("track_psa", crpc_checks, castration_resistance.Update),
                Event(
                    "castration_resistance",
                    crpc_checks,
                    EventAction({}),
                    trigger_fn=castration_resistance.Progressed,
                    halt=True,
                ),
            ],
            schedules=(crpc_checks,),
            inclusion_criterion=_Detected,
        ),
        # ---- Chemo-naive mCRPC: PREVAIL ----
        "mcrpc_ADT": lambda: Make("mcrpc_ADT", mcrpc_days, [ADT_only], inclusion_criterion=_CastrationResistant),
        "mcrpc_ADT_enza": lambda: Make("mcrpc_ADT_enza", mcrpc_days, [ADT_enzalutamide], inclusion_criterion=_CastrationResistant),
        # ---- Prior AR-pathway inhibitor (enzalutamide) to PSA or radiographic progression ----
        "prior_ARPI_to_progression": lambda: Make(
            "prior_ARPI_to_progression", arpi_days,
            [
                ADT_enzalutamide,
                Event("track_psa", arpi_checks, arpi_progression.Update),
                Event(
                    "psa_or_radiographic_progression",
                    arpi_checks,
                    EventAction({}),
                    trigger_fn=arpi_progression.Progressed,
                    halt=True,
                ),
            ],
            schedules=(arpi_checks,),
            inclusion_criterion=_CastrationResistant,
        ),
        # ---- Post-ARPI mCRPC: KEYNOTE-921 ----
        "k921_ADT_doc": lambda: Make("k921_ADT_doc", k921_doc_days, [_RegimenEvent("ADT", "Docetaxel")], inclusion_criterion=_ARPIProgressed),
        "k921_ADT": lambda: Make("k921_ADT", k921_after_days, [ADT_only], inclusion_criterion=_ARPIProgressed),
        "k921_ADT_doc_PD1": lambda: Make("k921_ADT_doc_PD1", k921_doc_days, [_RegimenEvent("ADT", "Docetaxel", "PD1_blockade")], inclusion_criterion=_ARPIProgressed),
        "k921_ADT_PD1": lambda: Make("k921_ADT_PD1", k921_after_days, [_RegimenEvent("ADT", "PD1_blockade")], inclusion_criterion=_ARPIProgressed),
    }
    unknown = set(keep or ()) - set(factories)
    if unknown:
        raise ValueError(f"Unknown stages to keep: {sorted(unknown)}")

    def S(name):
        return factories[name]() if keep is None or name in keep else None

    def Seq(*items):
        children = [item for item in items if item is not None]
        return Sequence(children) if children else None

    def Br(*items):
        children = [item for item in items if item is not None]
        return Branch(children) if children else None

    return Seq(
        S("entry"),
        Br(
            S("embark_leuprolide"),
            S("embark_enza_leuprolide"),
            S("embark_enza_mono"),
            Seq(
                S("untreated_to_metastatic"),
                Br(
                    S("mhspc_ADT"),
                    S("mhspc_ADT_abi"),
                    S("mhspc_ADT_enza"),
                    Seq(S("peace1_ADT_doc"), S("peace1_ADT")),
                    Seq(S("peace1_ADT_doc_abi"), S("peace1_ADT_abi")),
                    Seq(
                        S("ADT_to_mCRPC"),
                        Br(
                            S("mcrpc_ADT"),
                            S("mcrpc_ADT_enza"),
                            Seq(
                                S("prior_ARPI_to_progression"),
                                Br(
                                    Seq(S("k921_ADT_doc"), S("k921_ADT")),
                                    Seq(S("k921_ADT_doc_PD1"), S("k921_ADT_PD1")),
                                ),
                            ),
                        ),
                    ),
                ),
            ),
        ),
    )


training = _Assemble("training")
reachable = _Assemble("reachable", set(REACHABLE_STAGES))
reachable_data = _Assemble("reachable_data", set(DATA_STAGES))
