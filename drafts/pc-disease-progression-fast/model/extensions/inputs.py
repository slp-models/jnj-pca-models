"""Pipeline inputs and stage lists for pc-disease-progression-fast.

Shared by the transforms (custom.py), the pipelines, the heuristics and
build_constraints.py. Values are unchanged from the former problem.py.
"""

PIPELINE_INPUTS = {
    # Design conventions
    "D_detection_gigacell": 1.0,           # design convention (D_detection)
    "T_c_nmol_per_L": 1.73,                # design default; 0.69 is the sensitivity value
    "psa_confirm_days": 21.0,              # design Requirement 18c
    "d_ref_mm": 10.0,                      # design d_ref (RECIST minimum measurable size)
    # Regimen-fixed
    "peace1_docetaxel_days": 126.0,        # 6 x 21-d cycles
    "k921_docetaxel_days": 210.0,          # up to 10 x 21-d cycles
    # Schedules (placeholder)
    # Halting-stage check schedules. Each check splits the solve into a new interval,
    # so sparser checks are faster; detection and progression times are resolved to them.
    "psa_check_days": 84.0,                # PCWG-style 12-week PSA checks
    "visit_days": 60.875,                  # every other month (2 x 30.4375 d)
    "untreated_scan_days": tuple(float(t) for t in range(0, 5476, 182)),  # 6-monthly scans
    # Maximum waits before a halting event; non-firing patients leave downstream branches.
    # Originally 3650, 588 and 504 d: the crpc and arpi caps kept about half of progressors
    # (median time to progression plus one 84-d confirmation check, rounded up to a check
    # multiple; PEACE-1 control CRFS median 487 d; PREVAIL enzalutamide PSA PFS median 341 d).
    # Raised by 50% (user decision, 2026-11-20) so that more patients reach the later lines
    # while fitting from the default sampler; faster progressors are still favored.
    "untreated_max_days": 5475.0,
    "crpc_max_days": 882.0,
    "arpi_max_days": 756.0,
    # Arm follow-up, truncated to 4 years (1461 d) for speed; constraint rows beyond a
    # stage's duration are dropped by build_constraints.py. mCRPC and KEYNOTE-921 are shorter.
    "embark_followup_days": 1461.0,
    "mhspc_followup_days": 1461.0,
    "mcrpc_followup_days": 1095.0,
    "k921_followup_days": 1095.0,
}


# Stages a patient can reach without distant detection (pipeline `reachable`; formerly
# problem_reachable.ReachableProblem). From the kernel's default-sampler start no patient
# passes distant detection, so every stage behind that gate is unreachable: its constraint
# rows score only the kernel's fixed empty-population penalty, and its heuristics sit at
# their fallbacks.
REACHABLE_STAGES = (
    "entry",
    "untreated_to_metastatic",
    "embark_leuprolide",
    "embark_enza_leuprolide",
    "embark_enza_mono",
)


# The EMBARK arms without metastasis (pipeline `reachable_data`; formerly
# problem_reachable_data.DataOnlyProblem).
DATA_STAGES = (
    "entry",
    "embark_leuprolide",
    "embark_enza_leuprolide",
    "embark_enza_mono",
)


# Analytes dropped from constraints/reachable_data/constraints.csv: their detection
# indicator has no gradient, and with metastasis unmodelled MFS would be matched only by
# inflating the death hazard.
EXCLUDED_ANALYTES = ("DM_free", "MFS_survival")
