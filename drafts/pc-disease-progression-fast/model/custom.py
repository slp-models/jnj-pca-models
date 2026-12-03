"""Convention functions and helper classes for pc-disease-progression-fast.

- AlgebraicCalculator: the design's explicit algebraics (instantiated in reactions.py).
- ClinicalReadouts and AtVisits: the design's Explicit Readout Functions and Learned
  Readout Mapping, plus RECIST at visits through the stock Turin calculators.
- DefineNoiseModel and SamplePostSimulationTransforms: the kernel hooks.

Every transform runs after every stage. "Arm" quantities (cumulative hazard and OS,
distant detection, PSA baseline/nadir/progression/response) start at the first stage of a
treatment arm and carry across the continuation stages in CONTINUATION_STAGES, so a
two-stage arm reads as one arm from randomization.
"""

import math

import torch

from turin import (
    BaseAlgebraicCalculator,
    BORCalculator,
    GaussianNoise,
    NoiseModel,
    ORRCalculator,
    PostSimulationTransform,
    RECISTEndpointCalculator,
    RelativeGaussianNoise,
    Species,
    Trajectory,
)

from extensions.inputs import PIPELINE_INPUTS

# One intra-op thread: the RHS work is small per call, and threading overhead dominated
# (notes/performance-notes.md). Formerly set in _DefineSimulatorOptions.
torch.set_num_threads(1)


CONTINUATION_STAGES = {"peace1_ADT", "peace1_ADT_abi", "k921_ADT", "k921_ADT_PD1"}


NET_REGROWTH_WINDOW_DAYS = 84.0     # w_g


BACKGROUND_HAZARD = 0.0             # h_bg, 1/day


CANCER_HAZARD_MAX = 0.01            # y_max of Cancer_hazard_score, 1/day


CANCER_HAZARD_START = 1e-4          # starting Cancer_hazard_score at zero inputs, 1/day (24g)


BURDEN_FLOOR = 1e-9                 # gigacell; keeps log(burden) defined at zero burden


D_REF_MM = 10.0                     # d_ref, RECIST minimum measurable size


PSA_RESPONSE_ELIGIBILITY = 1.0      # ug/L, minimum baseline for PSA response


PSA_NADIR_THRESHOLD = 0.2           # ug/L


RECIST_CATEGORIES = ["PD", "SD", "PR", "CR"]


ARREACT_POSITIVE_WIDTH = 0.05       # tau


ARREACT_POSITIVE_THRESHOLD = 0.5    # theta


COMPOSITION_STATES = {
    growth: [f"tumor.{location}_{growth}_{availability}"
             for location in ("local", "distant") for availability in ("BindHi", "BindLo")]
    for growth in ("AdDep", "ArReact", "ArIndiff")
}


def _IsVisit(times, visit_days):
    """Boolean mask of reported times on the visit grid (multiples of visit_days)."""
    return torch.isclose(times, torch.round(times / visit_days) * visit_days)


def _LastVisitIndex(is_visit):
    """For each reported time, the position in the visit list of the latest visit at or before it."""
    return is_visit.long().cumsum(0) - 1


DEFAULT_NOISE = 0.1


BIOMARKERS = ["systemic.PSA_tumor", "systemic.Androgen"]


CLINICAL_ENDPOINTS = [
    "OS_survival",
    "MFS_survival",
    "DM_free",
    "CR_free",
    "CRFS_survival",
    "PSA_PFS_survival",
    "PSA_PF",
    "PSA50_response",
    "PSA90_response",
    "PSA_below_0_2",
    "Target_diameter",
]


class AlgebraicCalculator(BaseAlgebraicCalculator):
    """The design's explicit algebraics.

    The calculator declares the states it reads (species and CavgPK drug inputs, by
    qualified name); the kernel delivers exactly those columns, in this order, to
    ComputeFromStateTensor and Evaluate. Because that subset is gathered into a fresh
    tensor, algebraics are evaluated on a copy of Y, which keeps the former
    InplaceSafeODEModel behavior (bug-report-event-inplace-write.md).
    """

    # Algebraic outputs, in the order _Compute returns them.
    names = [
        'systemic.Androgen_input',
        'tumor.Local_burden',
        'tumor.Distant_burden',
        'tumor.Total_burden',
        'tumor.Effective_androgen',
        'tumor.Enzalutamide_unblocked',
        'tumor.AR_sensitive_drive',
        'tumor.AR_signal',
        'tumor.AR_drive_ArReact',
        'tumor.AR_signal_ArReact',
        'tumor.Engagement_BindHi',
        'tumor.Engagement_BindLo',
        'tumor.Checkpoint_unblocked',
        'tumor.Checkpoint_permissive',
        'tumor.local_Immune_stimulus',
        'tumor.distant_Immune_stimulus',
    ]

    # State columns _Compute reads, in its column order.
    input_state_names = [
        'tumor.local_AdDep_BindHi', 'tumor.local_AdDep_BindLo', 'tumor.local_ArReact_BindHi',
        'tumor.local_ArReact_BindLo', 'tumor.local_ArIndiff_BindHi', 'tumor.local_ArIndiff_BindLo',
        'tumor.distant_AdDep_BindHi', 'tumor.distant_AdDep_BindLo', 'tumor.distant_ArReact_BindHi',
        'tumor.distant_ArReact_BindLo', 'tumor.distant_ArIndiff_BindHi', 'tumor.distant_ArIndiff_BindLo',
        'systemic.Androgen', 'tumor.Local_androgen',
        'tumor.JNJ_6143', 'tumor.Enzalutamide', 'tumor.PD1_blockade',
        'tumor.local_CTL', 'tumor.distant_CTL',
        'tumor.local_Suppressive', 'tumor.distant_Suppressive',
    ]

    # Parameter order defines the column index used in _Compute.
    parameter_names = [
        'systemic.Androgen_scale',
        'tumor.K_signal',
        'tumor.IC50_enzalutamide',
        'tumor.EC50_engagement',
        'tumor.availability_ratio',
        'tumor.IC50_PD1',
        'tumor.recognition',
        'tumor.checkpoint_brake',
        'tumor.AR_gain',
        'tumor.AR_constitutive',
    ]

    def __init__(self):
        super().__init__(self.names, [Species(name) for name in self.input_state_names])
        self._parameters = None

    def __getstate__(self):
        # The cached parameters are computed tensors after a forward pass and cannot be
        # deep-copied (universe checkpoints), so copy a detached clone. A copy must keep
        # them: the kernel's collapsed model evaluates its RHS through a separately copied
        # structure whose calculator Update never refreshes.
        state = self.__dict__.copy()
        if self._parameters is not None:
            state['_parameters'] = self._parameters.detach().clone()
        return state

    def Update(self, t, namespace):
        # Clone cached views because boundary events can mutate their sources.
        self._parameters = namespace.Lookup(self.parameter_names).clone()

    def ComputeFromStateTensor(self, Y):
        # Patient is the first axis; intervening axes are reporting times.
        shape = (self._parameters.shape[0],) + (1,) * (Y.ndim - 2) + (-1,)
        return self._Compute(Y, self._parameters.reshape(shape))

    def Evaluate(self, t, Y, patient_selector=None):
        if patient_selector is None:
            return self.ComputeFromStateTensor(Y)
        # Stiff single-patient Jacobians select the matching patient cache.
        parameters = torch.einsum("p,pj->j", patient_selector, self._parameters)
        return self._Compute(Y, parameters)

    def _Compute(self, X, parameters):
        # Parameters broadcast against the state-derived quantities, so every output
        # has X's leading shape. X holds input_state_names in order.
        (Androgen_scale, K_signal, IC50_enzalutamide, EC50_engagement,
         availability_ratio, IC50_PD1, recognition, checkpoint_brake,
         AR_gain, AR_constitutive) = parameters.split(1, dim=-1)

        Androgen, Local_androgen, JNJ_6143, Enzalutamide, PD1_blockade = X[..., 12:17].split(1, dim=-1)
        CTL = X[..., 17:19]           # local, distant
        Suppressive = X[..., 19:21]   # local, distant

        systemic_Androgen_input = Androgen / Androgen_scale
        Local_burden = X[..., 0:6].sum(-1, keepdim=True)
        Distant_burden = X[..., 6:12].sum(-1, keepdim=True)
        Total_burden = Local_burden + Distant_burden
        Effective_androgen = systemic_Androgen_input + Local_androgen
        Enzalutamide_unblocked = IC50_enzalutamide / (IC50_enzalutamide + Enzalutamide)
        AR_sensitive_drive = Effective_androgen * Enzalutamide_unblocked
        AR_signal = AR_sensitive_drive / (K_signal + AR_sensitive_drive)
        AR_drive_ArReact = AR_gain * AR_sensitive_drive + AR_constitutive
        AR_signal_ArReact = AR_drive_ArReact / (K_signal + AR_drive_ArReact)
        Engagement_BindHi = JNJ_6143 / (EC50_engagement + JNJ_6143)
        Engagement_BindLo = availability_ratio * JNJ_6143 / (EC50_engagement + availability_ratio * JNJ_6143)
        Checkpoint_unblocked = IC50_PD1 / (IC50_PD1 + PD1_blockade)
        Checkpoint_permissive = 1 - checkpoint_brake * Checkpoint_unblocked
        # local_Immune_stimulus, distant_Immune_stimulus
        Immune_stimulus = CTL * recognition * Checkpoint_permissive / (1 + Suppressive)

        return torch.cat(
            [
                systemic_Androgen_input,
                Local_burden,
                Distant_burden,
                Total_burden,
                Effective_androgen,
                Enzalutamide_unblocked,
                AR_sensitive_drive,
                AR_signal,
                AR_drive_ArReact,
                AR_signal_ArReact,
                Engagement_BindHi,
                Engagement_BindLo,
                Checkpoint_unblocked,
                Checkpoint_permissive,
                Immune_stimulus,
            ],
            dim=-1,
        )


class AtVisits(PostSimulationTransform):
    """Run a stock observation calculator on the visit grid and carry visit values forward.

    The stock calculators mark non-visit times invalid, which would invalidate every
    channel there. This keeps the incoming validity and fills each non-visit time
    with the latest visit's value.
    """

    def __init__(self, calculator, visit_days):
        super().__init__()
        self.calculator = calculator
        self.visit_days = float(visit_days)

    def GetOutputNames(self):
        return self.calculator.GetOutputNames()

    def forward(self, stage, universe, traj, prior_traj_set):
        result = self.calculator(stage, universe, traj, prior_traj_set)
        n_old = len(traj.names)
        is_visit = _IsVisit(traj.times, self.visit_days)
        i_visits = torch.where(is_visit)[0]
        added = result.Y[:, i_visits, n_old:][:, _LastVisitIndex(is_visit)]
        filled = Trajectory(
            names=result.names,
            times=traj.times,
            Y=torch.cat([traj.Y, added], -1),
            Y_valid=traj.Y_valid,
            Y_final=result.Y_final,
            final_valid=traj.final_valid,
            sim_status=traj.sim_status,
            halt_times=traj.halt_times,
            sim_time=traj.sim_time,
            solve_cost=traj.solve_cost,
        )
        return filled


class ClinicalReadouts(PostSimulationTransform):
    """Explicit readouts and the learned cancer hazard, appended in dependency order."""

    # Channels appended by forward, in order, so constraints and heuristics can reference them.
    output_names = [
        "Net_regrowth_rate",
        "Cancer_hazard_score",
        "Death_hazard",
        "Arm_cum_hazard",
        "OS_survival",
        "Distant_detected",
        "DM_free",
        "MFS_survival",
        "Target_diameter",
        "AdDep_fraction",
        "ArReact_fraction",
        "ArIndiff_fraction",
        "ArReact_positive",
        "ArReact_positive_log",
        "PSA_response_eligible",
        "PSA50_response",
        "PSA90_response",
        "PSA_below_0_2",
        "PSA_progressed",
        "Castration_resistant",
        "Radiographic_progressed",
        "PSA_or_radiographic_progressed",
        "CR_free",
        "CRFS_survival",
        "PSA_PFS_survival",
        "PSA_PF",
    ]

    def __init__(self, D_detection, T_c, confirm_days, visit_days):
        super().__init__()
        self.D_detection = float(D_detection)
        self.T_c = float(T_c)
        self.confirm_days = float(confirm_days)
        self.visit_days = float(visit_days)
        # Learned Readout Mapping: Cancer_hazard_score in [0, y_max], 1/day.
        self._AddEndpoint(
            "cancer_hazard",
            [("tumor.Total_burden", 1), ("tumor.Distant_burden", 1), ("Net_regrowth_rate", 1)],
            ["Cancer_hazard_score"],
            0.0,
            CANCER_HAZARD_MAX,
        )
        # Start the score low (design exception to Requirement 24a, 2026-12-03): with the
        # default bias near 0 the score starts mid-range, about 4e-3/day, and the fit lowered
        # it by shrinking tumors faster than the readout could move. Fitted values from a
        # checkpoint replace this.
        with torch.no_grad():
            self.map_endpoints["cancer_hazard"]["endpoint"].nn.linear.bias.fill_(
                math.log(CANCER_HAZARD_START / (CANCER_HAZARD_MAX - CANCER_HAZARD_START)))

    def GetOutputNames(self):
        return list(self.output_names)

    def forward(self, stage, universe, traj, prior_traj_set):
        prior = prior_traj_set.GetLastTrajectory()
        carry = stage.name in CONTINUATION_STAGES
        i_final = self._FinalIndex(traj)

        # Net regrowth feeds the learned score, so it is appended first.
        out = self._AppendChannels(
            traj, {"Net_regrowth_rate": self._NetRegrowth(traj, prior)}, i_final
        )
        score = self.map_endpoints["cancer_hazard"]["endpoint"](stage, universe, out, prior_traj_set)
        out = out.Append(score)

        total, distant, local = (
            out.Lookup([name]) for name in
            ("tumor.Total_burden", "tumor.Distant_burden", "tumor.Local_burden")
        )

        # Death hazard: h_bg + [Total / (Total + D_detection)] x score.
        hazard = BACKGROUND_HAZARD + total / (total + self.D_detection) * out.Lookup(["Cancer_hazard_score"])
        # Arm cumulative hazard by the trapezoid rule, continued from the arm's first stage.
        dt = (out.times[1:] - out.times[:-1])[None, :, None]
        increments = 0.5 * (hazard[:, 1:] + hazard[:, :-1]) * dt
        cum_hazard = torch.cat([torch.zeros_like(hazard[:, :1]), increments.cumsum(1)], 1)
        cum_hazard = cum_hazard + self._Carried(prior, "Arm_cum_hazard", carry, hazard)
        os_survival = torch.exp(-cum_hazard)

        # Distant detection since arm start; MFS = alive and not detected.
        detected = (distant >= self.D_detection).to(distant.dtype).cummax(1).values
        detected = torch.maximum(detected, self._Carried(prior, "Distant_detected", carry, detected))
        dm_free = 1.0 - detected

        # Target-lesion diameter: d_ref x (max(Local, Distant) / D_detection)^(1/3).
        diameter = D_REF_MM * (torch.maximum(local, distant) / self.D_detection).clamp_min(1e-12).pow(1 / 3)

        # Composition: phenotype shares of total burden and the ArReact-positive indicator.
        # The indicator is also kept as a log-probability, which binomial scoring reads.
        fractions = {
            f"{growth}_fraction": out.Lookup(states).sum(-1, keepdim=True) / total.clamp_min(BURDEN_FLOOR)
            for growth, states in COMPOSITION_STATES.items()
        }
        positive_logit = (fractions["ArReact_fraction"] - ARREACT_POSITIVE_THRESHOLD) / ARREACT_POSITIVE_WIDTH

        channels = {
            "Death_hazard": hazard,
            "Arm_cum_hazard": cum_hazard,
            "OS_survival": os_survival,
            "Distant_detected": detected,
            "DM_free": dm_free,
            "MFS_survival": os_survival * dm_free,
            "Target_diameter": diameter,
            **fractions,
            "ArReact_positive": torch.sigmoid(positive_logit),
            "ArReact_positive_log": torch.nn.functional.logsigmoid(positive_logit),
        }
        psa = self._PSAReadouts(out, prior, carry)
        channels.update(psa)
        # Event-free survival forms: CR_free and PSA_PF censor death; the *_survival forms count
        # death. Trial time-to-PSA-progression targets censor deaths, so they use PSA_PF.
        cr_free = 1.0 - psa["Castration_resistant"]
        psa_pf = 1.0 - psa["PSA_progressed"]
        channels.update({
            "CR_free": cr_free,
            "CRFS_survival": os_survival * cr_free,
            "PSA_PF": psa_pf,
            "PSA_PFS_survival": os_survival * psa_pf,
        })
        result = self._AppendChannels(out, channels, i_final)
        result.sim_time = traj.sim_time
        return result

    def _NetRegrowth(self, traj, prior):
        """Trailing difference of log Total_burden over w_g, divided by w_g.

        Before w_g of in-stage history exists, the missing part of the window uses
        the previous stage's final regrowth rate (0 when there is none).
        """
        w = NET_REGROWTH_WINDOW_DAYS
        log_burden = traj.Lookup(["tumor.Total_burden"]).clamp_min(BURDEN_FLOOR).log()
        times = traj.times.to(log_burden.dtype)
        # Log burden at t - w by linear interpolation on the stage grid (where t >= w).
        lag = (times - w).clamp_min(0.0)
        i_hi = torch.searchsorted(times, lag).clamp(1, len(times) - 1) if len(times) > 1 else torch.zeros_like(times, dtype=torch.long)
        i_lo = (i_hi - 1).clamp_min(0)
        span = (times[i_hi] - times[i_lo]).clamp_min(1e-12)
        frac = ((lag - times[i_lo]) / span).clamp(0.0, 1.0)[None, :, None]
        log_lag = log_burden[:, i_lo] + frac * (log_burden[:, i_hi] - log_burden[:, i_lo])
        full_window = (log_burden - log_lag) / w
        # Short history: (log B(t) - log B(0) + (w - t) x prior rate) / w.
        prior_rate = self._Carried(prior, "Net_regrowth_rate", True, log_burden)
        short = (log_burden - log_burden[:, :1] + (w - times)[None, :, None] * prior_rate) / w
        return torch.where((times >= w)[None, :, None], full_window, short)

    def _PSAReadouts(self, traj, prior, carry):
        """PSA response, nadir, PCWG3-as-applied progression, castration resistance, and the
        burden-proxy radiographic progression and PSA-or-radiographic progression.

        Evaluated on the arm's PSA visits: for a continuation stage, the previous
        stage's visits come first, so baseline and nadir are measured from arm start.
        Each reported time takes the result of the latest visit at or before it.
        """
        names = ["systemic.PSA_tumor", "systemic.Androgen", "tumor.Distant_burden"]
        times, values = traj.times, traj.Lookup(names)
        is_visit = _IsVisit(traj.times, self.visit_days)
        n_prior = 0
        if carry:
            n_prior = len(prior.times)
            times = torch.cat([prior.times, traj.times + prior.times[-1]])
            values = torch.cat([prior.Lookup(names), values], 1)
            is_visit = torch.cat([_IsVisit(prior.times, self.visit_days), is_visit])
        i_visits = torch.where(is_visit)[0]
        times = times[i_visits]
        psa, androgen = values[:, i_visits, 0].detach(), values[:, i_visits, 1].detach()
        distant = values[:, i_visits, 2].detach()

        baseline = psa[:, :1]
        eligible = (baseline >= PSA_RESPONSE_ELIGIBILITY).expand_as(psa)
        below_nadir_threshold = (psa < PSA_NADIR_THRESHOLD).cummax(1).values

        # PSA response at decline p: first meeting time, confirmed by a meeting value
        # at least confirm_days later.
        def Response(p):
            meets = psa <= (1.0 - p) * baseline
            first = torch.where(meets, times, torch.inf).min(1, keepdim=True).values
            confirmed = meets & (times - first >= self.confirm_days)
            return confirmed.cummax(1).values

        # PCWG3 as applied: at least 25% and 2 ug/L above the nadir of earlier values,
        # confirmed by a qualifying value at least confirm_days after the rise began.
        nadir_before = torch.cat(
            [torch.full_like(psa[:, :1], torch.inf), psa.cummin(1).values[:, :-1]], 1
        )
        qualifies = (psa >= 1.25 * nadir_before) & (psa >= nadir_before + 2.0)
        rise_start = torch.full_like(psa, torch.nan)
        for i in range(psa.shape[1]):
            continuing = rise_start[:, i - 1] if i > 0 else torch.full_like(psa[:, 0], torch.nan)
            started = torch.where(continuing.isnan(), times[i].expand_as(continuing), continuing)
            rise_start[:, i] = torch.where(qualifies[:, i], started, torch.nan)
        confirmed = qualifies & (times - rise_start >= self.confirm_days)
        progressed = confirmed.cummax(1).values
        castration_resistant = (confirmed & (androgen <= self.T_c)).cummax(1).values

        # Radiographic progression (burden proxy): RECIST 1.1 soft-tissue progression on the
        # lumped distant diameter, at least max(1.2 x nadir, nadir + 5 mm) over earlier
        # visits, while distant burden is detectable. No bone-scan rule, no confirmation.
        diameter = D_REF_MM * (distant / self.D_detection).clamp_min(1e-12).pow(1 / 3)
        diameter_nadir = torch.cat(
            [torch.full_like(diameter[:, :1], torch.inf), diameter.cummin(1).values[:, :-1]], 1
        )
        radiographic = (
            (distant >= self.D_detection)
            & (diameter >= torch.maximum(1.2 * diameter_nadir, diameter_nadir + 5.0))
        ).cummax(1).values

        indicators = {
            "PSA_response_eligible": eligible,
            "PSA50_response": Response(0.5),
            "PSA90_response": Response(0.9),
            "PSA_below_0_2": below_nadir_threshold,
            "PSA_progressed": progressed,
            "Castration_resistant": castration_resistant,
            "Radiographic_progressed": radiographic,
            "PSA_or_radiographic_progressed": progressed | radiographic,
        }
        # Spread visit results to every reported time, then keep the current stage's
        # part of the arm history, as (patients, times, 1).
        i_last = _LastVisitIndex(is_visit)
        return {
            name: value[:, i_last][:, n_prior:, None].to(traj.Y.dtype)
            for name, value in indicators.items()
        }

    @staticmethod
    def _FinalIndex(traj):
        """Reported-time index of each patient's final state: halt time, else stage end."""
        index = torch.full(traj.halt_times.shape, len(traj.times) - 1, dtype=torch.long)
        halted = ~traj.halt_times.isnan()
        if halted.any():
            index[halted] = torch.searchsorted(
                traj.times.to(traj.halt_times.dtype), traj.halt_times[halted]
            ).clamp_max(len(traj.times) - 1)
        return index

    @staticmethod
    def _Carried(prior, name, carry, like):
        """Previous stage's final value of a channel, (patients, 1, 1); zero if not carried."""
        if not carry or prior is None or name not in prior.map_names:
            return torch.zeros_like(like[:, :1])
        value = prior.LookupFinal([name])[:, None, :]
        return torch.where(value.isfinite(), value, 0.0).to(like.dtype)

    @staticmethod
    def _AppendChannels(traj, channels, i_final):
        """Append (patients, times, 1) channels; final values taken at the final index."""
        names = list(channels)
        Y = torch.cat([channels[name] for name in names], -1)
        Y = torch.where(traj.Y_valid[..., None] & Y.isfinite(), Y, 0.0)
        Y_final = Y[torch.arange(Y.shape[0]), i_final]
        added = Trajectory(
            names=names,
            times=traj.times,
            Y=Y,
            Y_valid=traj.Y_valid,
            Y_final=Y_final,
            final_valid=traj.final_valid,
            sim_status=traj.sim_status,
            halt_times=traj.halt_times,
            sim_time=traj.sim_time,
            solve_cost=traj.solve_cost,
        )
        result = traj.Append(added)
        result.sim_time = traj.sim_time
        return result


def DefineNoiseModel():
    noise_model = NoiseModel()
    for name in BIOMARKERS:
        noise_model[name] = GaussianNoise(DEFAULT_NOISE)
    for name in CLINICAL_ENDPOINTS:
        noise_model[name] = RelativeGaussianNoise(DEFAULT_NOISE)
    return noise_model


def SamplePostSimulationTransforms(noise_model):
    s = PIPELINE_INPUTS
    return {
        "clinical_readouts": ClinicalReadouts(
            s["D_detection_gigacell"], s["T_c_nmol_per_L"], s["psa_confirm_days"], s["visit_days"]
        ),
        # RECIST 1.1 at visits: CR below d_ref, PR below 0.7 x baseline, PD at or above
        # max(1.2 x nadir, nadir + 5 mm). Diameter reading noise comes from the noise model.
        "recist": AtVisits(
            RECISTEndpointCalculator(
                "Target_diameter", noise_model, D_REF_MM, RECIST_CATEGORIES,
                0.7, 1.2, 5.0, obs_rate=s["visit_days"],
            ),
            s["visit_days"],
        ),
        "best_overall_response": AtVisits(
            BORCalculator(RECIST_CATEGORIES, obs_rate=s["visit_days"]), s["visit_days"]
        ),
        "objective_response": AtVisits(
            ORRCalculator(["PR", "CR"], obs_rate=s["visit_days"]), s["visit_days"]
        ),
    }
