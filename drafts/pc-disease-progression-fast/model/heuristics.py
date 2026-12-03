"""Pipeline heuristics for pc-disease-progression-fast (design Requirement 24, with 9, 12a,
13d and 23b).

Soft constraints scored as heuristic penalties outside the likelihood, one global weight
(HEURISTIC_WEIGHT) on values in share, log, ratio or parameter units. The fit starts from the
kernel's default sampler; these terms guide it toward the states and parameters a calibrated
start used to impose, and toward stage admittance.

_Rows lists every heuristic as one table row (name, low, value, high), grouped by
Requirement 24 section. The building blocks used in the table follow it:

  _Measure(stage, channel, measure, ...)  a channel's value over a stage, per patient:
        "at" (a reported time), "first", "last", "max", "min", "mean" (over a window
        after..until), "change" (last - first), "log_change" (log(last / first), channel may
        be a list of states that are summed), "nadir_log10" (log10(min until / start)),
        "ratio_log" (log(first value after / start)); optional log of the result.
  _Pooled(value)                         weighted mean of a per-patient value over the
        patients that have one (an in-band fallback when none do).
  _Param, _LogSpread, _Correlation       parameter values, within-patient spread of logs,
        pooled correlation across patients.
  _Gate(kind, stage, ...)                a gate margin and its smooth admission indicator.
  _Shortfall(gate, fraction)             mean margin shortfall of the top `fraction` of
        included patients (linear, so its gradient does not vanish far from the gate).
  _Ceiling, _Independence, _GrowthFeasibility   Requirement 24e(6), 24e(7), 24f(6).

Per-patient values are bounded patient by patient (the kernel weight-averages violations);
pooled values give every patient the same population value. Patients with nothing to score
(skipped at a stage, or no valid time in a window) receive an in-band fallback, so they add
no penalty. Building blocks are module-level classes holding plain configuration, so the
heuristics pickle. Heuristic evaluation costs milliseconds against seconds of simulation.

The same rows are declared for the `training` and `reachable` pipelines; `reachable_data`
omits METASTASIS_HEURISTICS (formerly problem_reachable_data.py).
"""

import math

import torch

from turin import Heuristic, SimulationStatus
from turin.core import QualifyName

from extensions.inputs import PIPELINE_INPUTS
from reactions import COMPARTMENTS

# One weight for every heuristic (decision 2b, 2026-11-20): penalty per unit of violation in
# the value's own scale. Matches the kernel's own bound-heuristic scale.
HEURISTIC_WEIGHT = 1.0e6


LOCATIONS = ("local", "distant")
GROWTH_PHENOTYPES = ("AdDep", "ArReact", "ArIndiff")
AVAILABILITIES = ("BindHi", "BindLo")
PHENOTYPES = tuple(f"{g}_{a}" for g in GROWTH_PHENOTYPES for a in AVAILABILITIES)


DETECTION_TAU = 0.25                          # gate indicator scale, log units (detection)


PROGRESSION_TAU = 0.1                         # gate indicator scale (PSA and radiographic)


RADIOGRAPHIC_RISE = 1.728                     # 1.2^3: a RECIST 20% diameter rise


MARGIN_FLOOR = -10.0                          # margins below this add no further shortfall


INF = math.inf


# Heuristics dropped from the data-only pipeline: it has no metastasis to score.
METASTASIS_HEURISTICS = frozenset({
    # Stage-free distant-disease terms
    "C7_ceiling_log_margin",
    "C2_distant_seed_log",
    # On untreated_to_metastatic (inert once it is pruned)
    "C1_net_regrowth_untreated",
    "C3_ArReact_share_untreated_change",
    "C3_ArIndiff_share_untreated_change",
    "D1_detected_fraction",
    "D1_not_detected_before_day_365",
    "M1_detection_shortfall",
    "T1_growth_feasibility",
})


# Taxane depletion rates, one per DepletingDrugClass target (the kernel names them
# drug_class_rate_<qualified target>); formerly filtered from the live design.
TAXANE_RATES = [f"drug_class_rate_tumor.{location}_{phenotype}"
                for location in LOCATIONS for phenotype in PHENOTYPES]


class _LogSpread:
    """Per-patient standard deviation of the log of several parameters."""

    def __init__(self, names):
        self.names = list(names)

    def __call__(self, universe, traj_set, temperature_state, parameter_values=None):
        logs = torch.stack([parameter_values[n][:, 0].clamp_min(1e-300).log() for n in self.names], -1)
        return logs.std(-1, unbiased=False)


class _PatientValue:
    """Per-patient value with a mask of patients that have one.

    Subclasses implement Compute(...) -> (value, has), both shaped (patients,). Used directly
    as a heuristic value, patients without a value receive `fallback`.
    """

    fallback = 0.0

    def Compute(self, universe, traj_set, temperature_state, parameter_values):
        raise NotImplementedError

    def __call__(self, universe, traj_set, temperature_state, parameter_values=None):
        value, has = self.Compute(universe, traj_set, temperature_state, parameter_values)
        return torch.where(has, value, torch.full_like(value, self.fallback))


class _Pooled:
    """Weighted mean of a _PatientValue over the patients that have one, given to every patient."""

    def __init__(self, inner, fallback=0.0):
        self.inner, self.fallback = inner, float(fallback)

    def __call__(self, universe, traj_set, temperature_state, parameter_values=None):
        weights = universe.pop.GetWeights()
        value, has = self.inner.Compute(universe, traj_set, temperature_state, parameter_values)
        w = weights * has.to(weights.dtype)
        total = w.sum()
        mean = (w * torch.where(has, value, torch.zeros_like(value))).sum() / total.clamp_min(1e-300)
        mean = torch.where(total > 0, mean, torch.full_like(mean, self.fallback))
        return mean.expand_as(weights)


def _Series(traj_set, stage, names):
    """(times, Y (patients, times, names), valid (patients, times)) for a stage, or None."""
    if stage not in traj_set:
        return None
    traj = traj_set[stage]
    Y, valid = traj.LookupWithValidity(list(names))
    return traj.times.to(Y.dtype), Y, valid


def _Reduce(X, mask, reduce):
    """Per-patient reduction of X (patients, times) over mask; returns (value, has)."""
    has = mask.any(1)
    if reduce == "max":
        value = torch.where(mask, X, torch.full_like(X, -1e300)).max(1).values
    elif reduce == "min":
        value = torch.where(mask, X, torch.full_like(X, 1e300)).min(1).values
    elif reduce == "mean":
        m = mask.to(X.dtype)
        value = (X * m).sum(1) / m.sum(1).clamp_min(1.0)
    elif reduce in ("first", "last"):
        index = torch.arange(X.shape[1], device=X.device).expand_as(mask)
        if reduce == "first":
            pick = torch.where(mask, index, torch.full_like(index, X.shape[1])).min(1).values
        else:
            pick = torch.where(mask, index, torch.full_like(index, -1)).max(1).values
        value = X.gather(1, pick.clamp(0, X.shape[1] - 1)[:, None])[:, 0]
    else:
        raise ValueError(reduce)
    return torch.where(has, value, torch.zeros_like(value)), has


class _GrowthFeasibility(_PatientValue):
    """24f(6): log(Distant_burden projected to the stage cap / D_detection) from early growth.

    Projects the log-growth rate over the first `window` days of the stage to `cap`; >= 0 means
    that rate reaches D_detection in time.
    """

    def __init__(self, stage, window, cap, D_detection):
        self.stage, self.window, self.cap, self.D_detection = stage, float(window), float(cap), float(D_detection)

    def Compute(self, universe, traj_set, temperature_state, parameter_values):
        series = _Series(traj_set, self.stage, ["tumor.Distant_burden"])
        if series is None:
            return _Nobody(universe)
        times, Y, valid = series
        log_d = Y[..., 0].clamp_min(1e-300).log()
        start, has_start = _Reduce(log_d, valid, "first")
        in_window = valid & (times <= self.window)
        end, _ = _Reduce(log_d, in_window, "last")
        t_end, _ = _Reduce(times.expand_as(log_d), in_window, "last")
        slope = (end - start) / t_end.clamp_min(1e-9)
        return start + slope * self.cap - math.log(self.D_detection), has_start & (t_end > 0)


def _AuthoredBounds(compartments):
    """Rows for the authored finite parameter bounds, which unit_mode="disabled" drops.

    Every bound is scored in log space. The optimizer fits these positive parameters as logs,
    so a linear penalty's slope in the fitted value is proportional to the parameter itself
    and vanishes for small values (AR_gain starts near 0.02 against its bound of 1); in log
    space the slope is 1. Fixed parameters and [0, inf) bounds are skipped. If unit
    enforcement is enabled, the kernel generates these itself; remove them then.

    Names are qualified as the kernel's ModelStructure does: a compartment's explicit
    parameter names pass through, every other declaration takes the compartment prefix.
    """
    rows = []
    for compartment in compartments:
        explicit = set(compartment.explicit_par_names)
        for declaration in compartment.local_user_par_decls:
            if declaration.fixed_value is not None or not declaration.IsBounded():
                continue
            low, high = float(declaration.low_bound), float(declaration.high_bound)
            if low <= 0.0 and math.isinf(high):
                continue
            name = declaration.name
            if name not in explicit:
                name = QualifyName(compartment.name, name)
            low = math.log(low) if low > 0 else -INF
            high = math.log(high) if math.isfinite(high) else INF
            rows.append((f"AuthoredBounds({name}) [log]", low, _Param(name, log=True), high))
    return rows


def _Nobody(universe):
    n = len(universe.pop)
    return torch.zeros(n), torch.zeros(n, dtype=torch.bool)


class _Measure(_PatientValue):
    """A channel's value over a stage, per patient (see the module docstring for measures)."""

    def __init__(self, stage, channel, measure, at=None, after=0.0, until=INF, log=False, fallback=0.0):
        self.stage, self.measure, self.log, self.fallback = stage, measure, log, float(fallback)
        self.channels = [channel] if isinstance(channel, str) else list(channel)
        self.at, self.after, self.until = at, float(after), float(until)

    def Compute(self, universe, traj_set, temperature_state, parameter_values):
        series = _Series(traj_set, self.stage, self.channels)
        if series is None:
            return _Nobody(universe)
        times, Y, valid = series
        X = Y.sum(-1)
        m = self.measure
        if m == "at":
            value, has = _Reduce(X, valid & torch.isclose(times, torch.tensor(float(self.at), dtype=times.dtype)), "first")
        elif m in ("first", "last", "max", "min", "mean"):
            value, has = _Reduce(X, valid & (times >= self.after) & (times <= self.until), m)
        elif m in ("change", "log_change"):
            first, has_first = _Reduce(X, valid, "first")
            last, has_last = _Reduce(X, valid, "last")
            has = has_first & has_last
            value = last - first if m == "change" else (last.clamp_min(1e-300) / first.clamp_min(1e-300)).log()
        elif m == "nadir_log10":
            start, has = _Reduce(X, valid, "first")
            nadir, _ = _Reduce(X, valid & (times <= self.until), "min")
            value = (nadir.clamp_min(1e-300) / start.clamp_min(1e-300)).log10()
        elif m == "ratio_log":
            start, has_start = _Reduce(X, valid, "first")
            later, has_later = _Reduce(X, valid & (times >= self.after), "first")
            has = has_start & has_later
            value = (later.clamp_min(1e-300) / start.clamp_min(1e-300)).log()
        else:
            raise ValueError(m)
        if self.log:
            value = value.clamp_min(1e-300).log()
        return value, has


class _Param:
    """One parameter per patient, optionally its natural log."""

    def __init__(self, name, log=False):
        self.name, self.log = name, log

    def __call__(self, universe, traj_set, temperature_state, parameter_values=None):
        value = parameter_values[self.name][:, 0]
        return value.clamp_min(1e-300).log() if self.log else value


class _Correlation:
    """Weighted Pearson correlation of two parameters across patients, given to every patient."""

    def __init__(self, name_a, name_b):
        self.name_a, self.name_b = name_a, name_b

    def __call__(self, universe, traj_set, temperature_state, parameter_values=None):
        w = universe.pop.GetWeights()
        a, b = parameter_values[self.name_a][:, 0], parameter_values[self.name_b][:, 0]
        da, db = a - (w * a).sum(), b - (w * b).sum()
        corr = (w * da * db).sum() / ((w * da * da).sum() * (w * db * db).sum()).clamp_min(1e-300).sqrt()
        return corr.expand_as(w)


class _Gate(_PatientValue):
    """A stage gate's margin (> 0 passes) and smooth admission indicator sigmoid(margin / tau).

    kind: "detection" log(max Distant_burden / D_detection); "not_before" log(D_detection /
    Distant_burden at the last valid time <= day); "castration" PCWG3-as-applied PSA margin
    over checks with Androgen at or below T_c; "progression" the larger of that PSA margin
    (without the androgen condition) and the radiographic margin. Checks are the PSA check
    times, or every reported time with use_all_times (proxy arms on the visit grid); t_max
    limits the window. Patients included at the stage start count. A patient that halted at
    an admission gate passed it: its margin is floored at 0 and its indicator is 1.
    """

    def __init__(self, kind, stage, D_detection=1.0, T_c=1.73, check_days=84.0, day=None,
                 use_all_times=False, t_max=INF, tau=None):
        self.kind, self.stage, self.day = kind, stage, day
        self.tau = float(tau if tau is not None else
                         DETECTION_TAU if kind in ("detection", "not_before") else PROGRESSION_TAU)
        self.D_detection, self.T_c, self.check_days = float(D_detection), float(T_c), float(check_days)
        self.use_all_times, self.t_max = use_all_times, float(t_max)

    def Compute(self, universe, traj_set, temperature_state, parameter_values):
        margin, included = self.Margin(universe, traj_set)
        indicator = torch.where(self._Halted(traj_set, len(margin)), torch.ones_like(margin),
                                torch.sigmoid(margin / self.tau))
        return indicator, included

    def Margin(self, universe, traj_set):
        margin, included = self._RawMargin(universe, traj_set)
        return torch.where(self._Halted(traj_set, len(margin)), margin.clamp_min(0.0), margin), included

    def _Halted(self, traj_set, n):
        # Only admission gates: for "not_before", halting early is the failure being scored.
        if self.kind == "not_before" or self.stage not in traj_set:
            return torch.zeros(n, dtype=torch.bool)
        return traj_set[self.stage].sim_status == SimulationStatus.HALTED

    def _RawMargin(self, universe, traj_set):
        series = _Series(traj_set, self.stage, ["tumor.Distant_burden", "systemic.PSA_tumor", "systemic.Androgen"])
        if series is None:
            return _Nobody(universe)
        times, Y, valid = series
        included = valid[:, 0]
        valid = valid & (times <= self.t_max)
        distant, psa, androgen = Y.unbind(-1)
        if self.kind == "detection":
            peak, _ = _Reduce(distant, valid, "max")
            return (peak.clamp_min(1e-300) / self.D_detection).log(), included
        if self.kind == "not_before":
            value, _ = _Reduce(distant, valid & (times <= self.day), "last")
            return (self.D_detection / value.clamp_min(1e-300)).log(), included
        if self.use_all_times:
            checks = valid
        else:
            checks = valid & torch.isclose(times / self.check_days, torch.round(times / self.check_days))
        first_check = checks & (checks.long().cumsum(1) == 1)
        later_checks = checks & ~first_check
        psa_nadir = self._RunningNadir(psa, checks)
        margin = torch.minimum(psa / psa_nadir - 1.25, (psa - psa_nadir - 2.0) / 2.0)
        if self.kind == "castration":
            margin = torch.minimum(margin, (self.T_c - androgen) / self.T_c)
        margin = torch.where(later_checks, margin, torch.full_like(margin, -1e3))
        if self.kind == "progression":
            distant_nadir = self._RunningNadir(distant, checks)
            radio = torch.minimum(distant / distant_nadir - RADIOGRAPHIC_RISE,
                                  (distant.clamp_min(1e-300) / self.D_detection).log())
            margin = torch.maximum(margin, torch.where(later_checks, radio, torch.full_like(radio, -1e3)))
        return margin.max(1).values, included

    @staticmethod
    def _RunningNadir(X, checks):
        """Minimum of X over the earlier checks (a large placeholder before the first)."""
        masked = torch.where(checks, X, torch.full_like(X, 1e300))
        nadir = torch.cat([torch.full_like(X[:, :1], 1e300), masked.cummin(1).values[:, :-1]], 1)
        return nadir.clamp_max(1e299)


class _Shortfall:
    """Mean min(margin, 0) over the top `fraction` (by patient weight) of included patients.

    Patients are ranked by a gate margin; the share that should pass contributes its weighted
    mean shortfall, floored at MARGIN_FLOOR, given to every patient (0 when nobody is included).
    """

    def __init__(self, gate, fraction):
        self.gate, self.fraction = gate, float(fraction)

    def __call__(self, universe, traj_set, temperature_state, parameter_values=None):
        weights = universe.pop.GetWeights()
        margin, included = self.gate.Margin(universe, traj_set)
        w = weights * included.to(weights.dtype)
        total = w.sum()
        if not bool(total > 0):
            return torch.zeros_like(weights)
        shortfall = margin.clamp_min(MARGIN_FLOOR).clamp_max(0.0)
        order = torch.argsort(torch.where(included, margin, torch.full_like(margin, -INF)), descending=True)
        w_sorted = w[order] / total
        selected = ((w_sorted.cumsum(0) - w_sorted) < self.fraction) & (w_sorted > 0)
        ws = w_sorted * selected.to(w_sorted.dtype)
        return ((ws * shortfall[order]).sum() / ws.sum().clamp_min(1e-300)).expand_as(weights)


class _Ceiling(_PatientValue):
    """24e(6): min over distant populations of log(growth_capacity / required growth_capacity).

    (1 + gc) x seed >= headroom x D_detection, scored as log(gc) - log(headroom x D / seed - 1)
    >= 0 so its slope in the fitted log(gc) is 1. Scored as log((1 + gc) x seed), the slope
    would be gc / (1 + gc), about 0.05 at the kernel's initialization, because the kernel
    ceiling is K = (1 + gc) x Y0. A seed that already meets the condition passes with margin.
    """

    def __init__(self, D_detection, headroom):
        self.D_detection, self.headroom = float(D_detection), float(headroom)

    def Compute(self, universe, traj_set, temperature_state, parameter_values):
        Y0, names = universe.pop.GetY0(), universe.pop.ic_decoder.state_names
        margins = []
        for phenotype in PHENOTYPES:
            state = f"tumor.distant_{phenotype}"
            capacity = parameter_values[f"growth_capacity_{state}"][:, 0]
            required = self.headroom * self.D_detection / Y0[:, names.index(state)].clamp_min(1e-300) - 1.0
            margin = capacity.clamp_min(1e-300).log() - required.clamp_min(1e-300).log()
            margins.append(torch.where(required > 0, margin, torch.full_like(margin, 10.0)))
        return torch.stack(margins, -1).min(-1).values, torch.ones(len(Y0), dtype=torch.bool)


class _Independence(_PatientValue):
    """24e(7): max over locations and phenotypes of |phenotype BindHi share - location BindHi share|."""

    def Compute(self, universe, traj_set, temperature_state, parameter_values):
        Y0, names = universe.pop.GetY0(), universe.pop.ic_decoder.state_names
        gaps = []
        for location in LOCATIONS:
            hi = torch.stack([Y0[:, names.index(f"tumor.{location}_{g}_BindHi")] for g in GROWTH_PHENOTYPES], -1)
            lo = torch.stack([Y0[:, names.index(f"tumor.{location}_{g}_BindLo")] for g in GROWTH_PHENOTYPES], -1)
            by_phenotype = hi / (hi + lo).clamp_min(1e-300)
            overall = hi.sum(-1, keepdim=True) / (hi + lo).sum(-1, keepdim=True).clamp_min(1e-300)
            gaps.append((by_phenotype - overall).abs())
        return torch.cat(gaps, -1).max(-1).values, torch.ones(len(Y0), dtype=torch.bool)


def _Rows():
    """Every heuristic as (name, low, value, high); fresh objects on each call."""
    s = PIPELINE_INPUTS
    D, Tc, checks = s["D_detection_gigacell"], s["T_c_nmol_per_L"], s["psa_check_days"]
    untreated, adt, arpi = "untreated_to_metastatic", "ADT_to_mCRPC", "prior_ARPI_to_progression"
    AdDep = [f"tumor.{l}_AdDep_{a}" for l in LOCATIONS for a in AVAILABILITIES]

    def Gate(kind, stage, **options):
        return _Gate(kind, stage, D_detection=D, T_c=Tc, check_days=checks, **options)

    return [
        # name                                     low            value                                                              high
        # 24c Endocrine and PSA
        ("A1_untreated_androgen_log",              math.log(5.20), _Measure("entry", "systemic.Androgen", "first", log=True,
                                                                           fallback=math.log(10.0)),                                 math.log(20.8)),
        ("A2_castration_ratio_log",                math.log(0.023),
                                                                  _Measure("mhspc_ADT", "systemic.Androgen", "ratio_log", after=84.0,
                                                                           fallback=(math.log(0.023) + math.log(0.050)) / 2),
                                                                                                                                     math.log(0.050)),
        ("A3_castrate_on_ADT",                     0.0,           _Measure(adt, "systemic.Androgen", "max", after=84.0),             Tc),
        ("A6_psa_nadir_log10_ratio",               -2.7,          _Pooled(_Measure("mhspc_ADT", "systemic.PSA_tumor", "nadir_log10",  # END_EV059
                                                                                   until=365.0, fallback=-2.2), fallback=-2.2),      -1.7),
        ("A7_ar_signal_on_ADT",                    0.0,           _Pooled(_Measure("mhspc_ADT", "tumor.AR_signal", "mean", after=84.0)), 0.35),
        # 24e Tumor
        ("C1_net_regrowth_untreated",              6.76e-4,       _Pooled(_Measure(untreated, "Net_regrowth_rate", "mean"),
                                                                          fallback=(6.76e-4 + 8.32e-3) / 2),                         8.32e-3),
        ("C2_distant_seed_log",                    math.log(1e-4), _Measure("entry", "tumor.Distant_burden", "first", log=True,
                                                                           fallback=math.log(1e-2)),                                 math.log(0.1 * D)),
        ("C3_ArReact_share_untreated_change",      -1.0,          _Measure(untreated, "ArReact_fraction", "change"),                 0.0),
        ("C3_ArIndiff_share_untreated_change",     -1.0,          _Measure(untreated, "ArIndiff_fraction", "change"),                0.0),
        ("C4_AdDep_shrinks_on_ADT",                -INF,          _Pooled(_Measure(adt, AdDep, "log_change")),                       0.0),
        ("C4_ArReact_share_rises_on_ADT",          0.0,           _Pooled(_Measure(adt, "ArReact_fraction", "log_change")),          INF),
        ("C4_ArReact_share_rises_on_enzalutamide", 0.0,           _Pooled(_Measure(arpi, "ArReact_fraction", "log_change")),         INF),
        ("C7_ceiling_log_margin",                  0.0,           _Ceiling(D, headroom=10.0),                                        INF),
        ("C8_baseline_independence",               0.0,           _Independence(),                                                   0.02),
        # 24e(5) Composition (Requirements 23b and 13d)
        ("ArReact_share_mean_mhspc_entry",         0.0,           _Pooled(_Measure("mhspc_ADT", "ArReact_fraction", "at", at=0.0)),  0.10),
        ("ArIndiff_share_mean_mcrpc_entry",        0.03,          _Pooled(_Measure("mcrpc_ADT", "ArIndiff_fraction", "at", at=0.0),
                                                                          fallback=0.03),                                            0.37),
        # 24f Stage admittance: smooth admitted fractions (D), linear shortfalls (M1, M2),
        # early-growth feasibility (T1). M2 scores the same margins on the same-regimen arms
        # patients reach one gate earlier, within the gate stage's cap.
        ("D1_detected_fraction",                   0.9,           _Pooled(Gate("detection", untreated), fallback=1.0),               1.0),
        ("D1_not_detected_before_day_365",         0.9,           _Pooled(Gate("not_before", untreated, day=365.25), fallback=1.0),  1.0),
        ("D2_castration_resistant_fraction",       0.4,           _Pooled(Gate("castration", adt), fallback=0.5),                    1.0),
        ("D3_arpi_progressed_fraction",            0.4,           _Pooled(Gate("progression", arpi), fallback=0.5),                  1.0),
        ("M1_detection_shortfall",                 0.0,           _Shortfall(Gate("detection", untreated), 0.9),                     0.0),
        ("M1_castration_shortfall",                0.0,           _Shortfall(Gate("castration", adt), 0.5),                          0.0),
        ("M1_progression_shortfall",               0.0,           _Shortfall(Gate("progression", arpi), 0.5),                        0.0),
        ("M2_castration_proxy_mhspc_ADT",          0.0,           _Shortfall(Gate("castration", "mhspc_ADT", use_all_times=True,
                                                                                  t_max=s["crpc_max_days"]), 0.5),                   0.0),
        ("M2_progression_proxy_mcrpc_ADT_enza",    0.0,           _Shortfall(Gate("progression", "mcrpc_ADT_enza", use_all_times=True,
                                                                                  t_max=s["arpi_max_days"]), 0.5),                   0.0),
        ("T1_growth_feasibility",                  0.0,           _GrowthFeasibility(untreated, 365.25, s["untreated_max_days"], D), INF),
        # 24g Hazard start
        ("G_cancer_hazard_start",                  0.0,           _Measure("entry", "Cancer_hazard_score", "first"),                 1e-4),
        # 24h Parameters (Requirements 9 and 12a; authored bounds follow)
        ("Taxane_rate_log_spread",                 0.0,           _LogSpread(TAXANE_RATES),                                          0.1),
        ("Recognition_checkpoint_correlation",     0.0,           _Correlation("tumor.recognition", "tumor.checkpoint_brake"),       1.0),
        *_AuthoredBounds(COMPARTMENTS),
    ]


def _Declare(pipeline, skip=frozenset()):
    for name, low, value, high in _Rows():
        if name in skip:
            continue
        Heuristic(name, low, value, high, penalty_scale=HEURISTIC_WEIGHT, pipeline=pipeline)


_Declare("training")
_Declare("reachable")
_Declare("reachable_data", METASTASIS_HEURISTICS)
