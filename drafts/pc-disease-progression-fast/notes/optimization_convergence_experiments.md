# Optimization convergence experiments (2026-11-20 to 2026-11-21)

## Goal and protocol

Find optimizer or objective changes that speed convergence of the `pc-disease-progression-fast` draft from the kernel's default-sampler start (Requirement 24: default sampler plus soft heuristics, steady-state heuristics A4/B1 dropped).

- At most 10 attempts, each 100 iterations, 20 patients, seed 0, with progressive improvement sought over the full 100 iterations.
- Stop early if the score drops by more than 95%.
- E01–E07 ran on `FastProblem` (`diagnostics/fast_optimize.py`, 10 of the 20 training stages).
- E08–E10 ran on `ReachableProblem` (`problem_reachable.py` with `constraints_reachable/`, 5 stages reachable without detection; runner `diagnostics/reachable_optimize.py`).
- Every attempt's starting and best universes are also rescored under one **common objective**: `FastProblem` at default weights (`diagnostics/score_attempt.py`). This makes attempts with different problems or weights comparable.
- Results, logs and summaries are in `diagnostics/results/exp/`. Runs stopped by the host for low memory are in `exp/killed/`.

**Outcome: the 95% target was not reached.** The best attempt, E10, dropped its own score by 53.8% and the common score by 16.7%. No patient passed distant detection in any attempt, so no gated stage was reached.

## Results

Common starting score is 1.416e8 for every attempt. "Native" is the score the run optimized.

| # | Problem | Change from kernel defaults (lr 0.01, clip 10) | Native best (iteration) | Native drop | Common best | Common drop | Improving at end? | Notes |
|---|---|---|---|---|---|---|---|---|
| E01 | Fast | lr 0.03, clip 1e6 | 1.293e8 (95) | 8.7% | 1.292e8 | 8.7% | yes | baseline |
| E02 | Fast | E01 + Adam β2 0.99 | 1.310e8 (54) | 7.4% | 1.310e8 | 7.4% | no | worse |
| E03 | Fast | lr 0.03, clip 10 | 1.277e8 (100) | 9.8% | 1.277e8 | 9.8% | yes | steady |
| E04 | Fast | lr 0.1 | 1.273e8 (26) | 10.0% | 1.273e8 | 10.0% | no | early stall |
| E05 | Fast | lr 0.03, clip 10, heuristic weight 1e8 | 3.18e9 (94) | 28.0%* | 1.293e8 | 8.7% | yes | *native drop inflated by weight |
| E06 | Fast | lr 0.03, clip 10, population lr ×3 | 1.322e8 (18) | 6.6% | 1.322e8 | 6.6% | no | diverged after 18 |
| E07 | Fast | lr 0.1, clip 10 | 1.254e8 (45) | 11.4% | 1.254e8 | 11.4% | no | best on Fast |
| E08 | Reachable | lr 0.1, clip 10 | 2.84e7 (32) | 35.8% | 1.262e8 | 10.8% | flat after 30 | crashed at 79 (nonfinite gradients, then a NaN state marked OK) |
| E09 | Reachable | E08 + Adam β1 0.5 | 3.02e7 (≤85) | ~32% | — | — | no | stopped (memory) at 85; unstable, back to 4.17e7 |
| E10 | Reachable | lr 0.1, **elementwise gradient cap ±1e5** instead of global-norm clip | 2.047e7 (37) | **53.8%** | **1.179e8** | **16.7%** | flat after 37 | stopped (memory) at 85; no nonfinite gradients |

Key heuristic values at each attempt's best (per-patient min to max; 0 is in-band for margins):

| | Start (all) | E07 | E08 | E10 |
|---|---|---|---|---|
| C7 ceiling log margin | about −10 to −8.5 | −10.4 to −6.5 | −10.6 to −8.5 | −11.2 to −7.6 |
| T1 growth feasibility | — | −21 to 1.5 | −13.9 to −1.1 | −11.7 to 1.0 |
| M1 detection shortfall | about −2.0 | −1.81 | −1.85 | **−1.16** |
| D1 detected fraction | 0.0005 | 0.0125 | 0.002 | 0.010 |
| AR_gain bound (log) | about −4.5 to −2.9 | −4.5 to −2.5 | −4.6 to −2.9 | −4.5 to −1.6 |

## What we learned

1. **On `FastProblem`, about 70% of the score cannot move.** About 9.84e7 of the 1.416e8 is the trial-data (likelihood) penalty for constraint rows on stages with no admitted patients. It stays fixed until patients pass detection, so the achievable drop is at most about 30%. `ReachableProblem` removes those rows: its starting score is 4.43e7, 97% heuristics. The 95% target is attainable there in principle.
2. **Optimizer tuning alone gives about 10%** (E01–E07). Higher lr helps early and then stalls. Lower β1 or β2, a larger population lr and a larger heuristic weight do not help.
3. **The plateau is caused by global-norm gradient clipping** (`diagnostics/c7_gradient.py`, at E08's best). C7's own gradient on the distant `growth_capacity` values is correct (about −7e4 per patient, toward a larger ceiling). But a few patients have exploding gradients, up to about 8e24, from untreated-stage terms: C3_ArIndiff, C1 and solver efficiency on `untreated_to_metastatic`, integrated over 15 years. The kernel clips the global gradient norm (`GradientOptimizer._Step`, `clip_grad_norm_`) before Adam. With a norm of about 1e25, that scales every other gradient by about 1e-24, below Adam's eps (1e-8), so those parameters effectively freeze. After 32 iterations at lr 0.1, log `growth_capacity` was still about −2.5, against −3 at the start. A clip of 1e6 is no better.
4. **An elementwise cap confirms it** (E10). Capping each gradient entry at ±1e5, with non-finite entries set to 0, gave the largest drop. Detection shortfall M1 improved from −1.85 to −1.16, the detected fraction rose to 1%, and there were no non-finite gradients or crashes. The score still flattens after about 37 iterations. The exploding patients' gradients are now saturated at the cap with the opposite sign, so they still pin their own ceilings: C7's per-patient minimum did not improve.

## Recommendations

1. **Fix the gradient explosion at its source.** The C1/C3 heuristics and solver efficiency on `untreated_to_metastatic` produce gradients of 1e14 to 1e24 for some patients over the 15-year horizon. Candidate fixes:
   - score them on bounded transforms, for example log shares or a capped horizon;
   - or stop gradients through patients whose trajectories hit the ceiling or bounds.
   This is the main remaining blocker.
2. **Kernel feature (proposed Linear ticket):** `GradientOptimizer` should offer elementwise or per-patient clipping, and optionally drop non-finite per-patient gradients, instead of only a global-norm clip. The fix in E10 is the experiment knob `FAST_GRAD_VALUE_CLIP` in `diagnostics/fast_optimize.py`.
3. **Kernel robustness (proposed ticket):** in E08 the solver returned non-finite states with status OK, which tripped the `Trajectory` assertion (`core.py:1409`). It should mark those patients FAILED.
4. **Pretrain on `ReachableProblem`** with the elementwise cap until patients pass detection, then continue on the full `Problem`. Universes are interchangeable via `--universe_pik`.
5. **Memory:** three parallel runs, or even one long run, were stopped by the host under memory pressure (E08 first try, E09, E10). Run attempts singly, or start Claude Code with `CLAUDE_CODE_DISABLE_BG_SHELL_PRESSURE_REAP=1`.

## Files

- `problem_reachable.py`, `constraints_reachable/constraints.csv` (written by `build_constraints.py`).
- `diagnostics/fast_optimize.py`: FastProblem plus experiment knobs (`FAST_ADAM_*`, `FAST_HEURISTIC_WEIGHT`, `FAST_POP_LR_MULT`, `FAST_MODEL_LR_MULT`, `FAST_GRAD_VALUE_CLIP`).
- `diagnostics/reachable_optimize.py`, `diagnostics/score_attempt.py`, `diagnostics/c7_gradient.py`, `diagnostics/check_reachable.py`.
- `diagnostics/results/exp/E*.log`, `*.summary.json`, `*.score.txt`; stopped runs in `exp/killed/`.
