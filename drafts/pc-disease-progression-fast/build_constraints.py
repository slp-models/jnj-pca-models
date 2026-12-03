"""Build constraints/training/constraints.csv from data/targets.csv for the pipeline arms.

Run from the workspace root:  uv run --frozen python drafts/current/build_constraints.py

Keeps active and validation rows of the six pipeline trials whose endpoint has a
design readout, maps each to a pipeline stage and transform channel, adds the KB
composition prevalence targets (KB_BINOMIAL_TARGETS), and writes one training table, plus
constraints/reachable/constraints.csv with only the rows on REACHABLE_STAGES (pipeline
`reachable`), and constraints/reachable_data/constraints.csv for pipeline `reachable_data`
(metastasis endpoints dropped). Arm times are randomization-relative; for two-stage arms a
time after the docetaxel block moves to the continuation stage.
"""

import json
import os
import sys

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "model"))

from extensions.inputs import DATA_STAGES, EXCLUDED_ANALYTES, PIPELINE_INPUTS, REACHABLE_STAGES  # noqa: E402

SOURCE = os.path.join(HERE, "..", "..", "data", "targets.csv")
OUTPUT = os.path.join(HERE, "constraints", "training", "constraints.csv")
REACHABLE_OUTPUT = os.path.join(HERE, "constraints", "reachable", "constraints.csv")
DATA_OUTPUT = os.path.join(HERE, "constraints", "reachable_data", "constraints.csv")

PEACE1_DOC = PIPELINE_INPUTS["peace1_docetaxel_days"]
K921_DOC = PIPELINE_INPUTS["k921_docetaxel_days"]

# First-stage prefix -> arm follow-up (days from randomization). Rows after it are dropped,
# because the stage does not report those times.
FOLLOWUP = {
    "embark": PIPELINE_INPUTS["embark_followup_days"],
    "mhspc": PIPELINE_INPUTS["mhspc_followup_days"],
    "peace1": PIPELINE_INPUTS["mhspc_followup_days"],
    "mcrpc": PIPELINE_INPUTS["mcrpc_followup_days"],
    "k921": PIPELINE_INPUTS["k921_followup_days"],
}

# Source arm -> (first stage, continuation stage, continuation offset in days).
ARMS = {
    "embark_ADAPTED_no_RP_leuprolide_control": ("embark_leuprolide", None, None),
    "embark_ADAPTED_no_RP_enzalutamide_leuprolide": ("embark_enza_leuprolide", None, None),
    "embark_ADAPTED_no_RP_enzalutamide_monotherapy": ("embark_enza_mono", None, None),
    "latitude_ADT_control": ("mhspc_ADT", None, None),
    "latitude_ADT_abiraterone": ("mhspc_ADT_abi", None, None),
    "ARCHES:placebo_ADT": ("mhspc_ADT", None, None),
    "ARCHES:enzalutamide_ADT": ("mhspc_ADT_enza", None, None),
    "peace1_ADT_docetaxel": ("peace1_ADT_doc", "peace1_ADT", PEACE1_DOC),
    "peace1_ADT_docetaxel_abiraterone": ("peace1_ADT_doc_abi", "peace1_ADT_abi", PEACE1_DOC),
    "PREVAIL_placebo": ("mcrpc_ADT", None, None),
    "PREVAIL_enzalutamide_160mg_daily": ("mcrpc_ADT_enza", None, None),
    "KEYNOTE921_docetaxel_placebo": ("k921_ADT_doc", "k921_ADT", K921_DOC),
    "KEYNOTE921_docetaxel_pembrolizumab": ("k921_ADT_doc_PD1", "k921_ADT_PD1", K921_DOC),
}

# Endpoint -> transform channel (survival-type channels are event-free probabilities).
CHANNELS = {
    "OS": "OS_survival",
    "MFS": "MFS_survival",
    "distant_metastasis": "DM_free",                 # death censored
    "PSA_progression": "PSA_PF",                     # time to PSA progression: death censored
    "PSA": "systemic.PSA_tumor",
    "PSA_below_0_2": "PSA_below_0_2",
}
# Castration resistance: death censored -> CR_free; death as event -> CRFS_survival.
CR_CHANNELS = {"censor": "CR_free", "event": "CRFS_survival"}

# Source eligibility -> subgroup filter on a stage channel at arm start.
SUBGROUPS = {"Distant_event_eligible": ("Distant_detected", 0.0, 0.0)}

# Median rows are kept only at stages every patient reaches (no inclusion criterion).
# The kernel's median loss puts patients skipped at a stage into its Gaussian mixture,
# which makes every gradient nonfinite (Linear PTO-7638; repro in kernel/issues/PTO-7638).
# This drops the KEYNOTE-921 baseline PSA medians; restore them once that is fixed.
MEDIAN_STAGES = {"embark_leuprolide", "embark_enza_leuprolide", "embark_enza_mono"}

# Composition prevalence targets from the curated KB (design Requirement 23b), scored as
# binomials on the ArReact-positive log-probability channel. Mean is a percentage. These are
# patient-level tissue AR-amplification prevalences, not cell fractions; E015's cohort is
# largely ARPI-pretreated, while mcrpc_ADT entry is ARPI-naive.
KB_BINOMIAL_TARGETS = [
    # (stage, time, prevalence %, N, endpoint, edge, reference)
    ("mhspc_ADT", 0.0, 4.0, 424, "AR_amplification_mHSPC", "E016", "PMID:32220891"),
    ("mcrpc_ADT", 0.0, 48.9, 444, "AR_amplification_mCRPC", "E015", "PMID:31061129"),
]


def KBRows():
    return [
        {
            "Trial": "KB", "Stage": stage, "Analyte": "ArReact_positive_log", "Time": time,
            "N": n, "Type": "Binomial", "Mean": percent, "Median": None,
            "subgroup_name": None, "subgroup_time": None, "subgroup_value": None,
            "Endpoint": endpoint, "TargetKind": "prevalence", "Status": "active",
            "SourceDataset": "prostate_cs_kb", "SourceRecord": f"{edge};{reference}",
        }
        for stage, time, percent, n, endpoint, edge, reference in KB_BINOMIAL_TARGETS
    ]


def Arm(row):
    # ARCHES rows carry their arm only inside the source JSON.
    if row.Stage:
        return row.Stage
    return "ARCHES:" + json.loads(row.SourceRowJSON).get("ARM", "")


def FirstNonEmpty(*values):
    return next((float(v) for v in values if v not in ("", None)), None)


def Convert(row):
    """One source row -> constraint row, or None when it cannot be anchored."""
    kind = row.TargetKind
    if row.Endpoint == "castration_resistance":
        analyte = CR_CHANNELS.get(row.DeathPolicy)
    else:
        analyte = CHANNELS.get(row.Endpoint)
    if analyte is None:
        return None

    if kind in ("survival_curve", "survival_rate", "response_rate"):
        time, value_type, mean, median = FirstNonEmpty(row.Time), "Mean", FirstNonEmpty(row.TargetValue), None
    elif kind == "survival_median":
        # Median event time t: event-free probability 0.5 at t.
        time, value_type, mean, median = FirstNonEmpty(row.TargetValue), "Mean", 0.5, None
    elif kind == "baseline":
        time, value_type, mean, median = 0.0, "Median", None, FirstNonEmpty(row.TargetValue)
    else:
        return None  # hazard ratios, response categories: no anchorable target
    n = FirstNonEmpty(row.N, row.RiskN, row.EnrollmentN)
    # Unanchorable: no time, no value, or nobody at risk (kernel requires N > 0).
    if time is None or n is None or n <= 0 or (mean is None and median is None):
        return None

    first, continuation, offset = ARMS[row.arm_key]
    if time > FOLLOWUP[first.split("_")[0]]:
        return None  # beyond the arm's simulated follow-up
    stage = first
    if continuation is not None and time > offset:
        stage, time = continuation, time - offset
    if value_type == "Median" and stage not in MEDIAN_STAGES:
        return None  # PTO-7638: median loss at a stage with skipped patients

    sub_name, sub_time, sub_value = SUBGROUPS.get(row.Eligibility, (None, None, None))
    return {
        "Trial": row.Trial, "Stage": stage, "Analyte": analyte, "Time": round(time, 6),
        "N": int(round(n)), "Type": value_type, "Mean": mean, "Median": median,
        "subgroup_name": sub_name, "subgroup_time": sub_time, "subgroup_value": sub_value,
        "Endpoint": row.Endpoint, "TargetKind": kind, "Status": row.Status,
        "SourceDataset": row.SourceDataset, "SourceRecord": row.SourceRecord,
    }


def main():
    source = pd.read_csv(SOURCE, dtype=str, keep_default_na=False)
    rows = source[source.Status.isin(["active", "validation"])].copy()
    rows = rows[rows.Trial.isin(["EMBARK", "LATITUDE", "ARCHES", "PEACE-1", "PREVAIL", "KEYNOTE-921"])]
    rows["arm_key"] = rows.apply(Arm, axis=1)
    rows = rows[rows.arm_key.isin(ARMS)]
    converted = [Convert(row) for row in rows.itertuples(index=False)]
    table = pd.DataFrame([c for c in converted if c is not None] + KBRows())
    table = table.sort_values(["Trial", "Stage", "Analyte", "Time"], kind="stable")
    os.makedirs(os.path.dirname(OUTPUT), exist_ok=True)
    table.to_csv(OUTPUT, index=False)
    print(f"{len(table)} constraints from {len(rows)} source rows -> {OUTPUT}")
    print(table.groupby(["Stage", "Analyte"]).size().to_string())

    reachable = table[table.Stage.isin(REACHABLE_STAGES)]
    os.makedirs(os.path.dirname(REACHABLE_OUTPUT), exist_ok=True)
    reachable.to_csv(REACHABLE_OUTPUT, index=False)
    print(f"{len(reachable)} constraints on reachable stages -> {REACHABLE_OUTPUT}")

    data = table[table.Stage.isin(DATA_STAGES) & ~table.Analyte.isin(EXCLUDED_ANALYTES)]
    os.makedirs(os.path.dirname(DATA_OUTPUT), exist_ok=True)
    data.to_csv(DATA_OUTPUT, index=False)
    print(f"{len(data)} constraints for the data-only reachable problem -> {DATA_OUTPUT}")


if __name__ == "__main__":
    main()
