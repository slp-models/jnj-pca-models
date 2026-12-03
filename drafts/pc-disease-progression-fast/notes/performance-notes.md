# Simulation performance notes: pc-disease-progression-fast

Record of the profiling, measurements and decisions about simulation speed for this
draft's training pipeline, collected 2026-11-18 to 2026-11-19. Target set by the user:
roughly 5 s or less per optimization iteration (forward plus backward) at 100 patients.

## Environment

- Windows 11, 20 CPU cores, no CUDA. PyTorch 2.13.0+cpu.
- No MSVC compiler (`cl.exe`) on PATH, so the Inductor backend cannot build. The
  kernel's `torch.compile` calls (`compile_solver` for `tsit5`, and the RHS and step
  compilation used by other solvers) silently run eagerly. Dynamo reported no compiled
  frames and no graph breaks. All timings here are therefore effectively uncompiled.
- PyTorch defaulted to 14 intra-op and 14 interop threads.

## Pipeline shape (at the time of profiling)

20 stages: `entry`; 3 EMBARK arms; `untreated_to_metastatic` (halting); 3 mHSPC
arms; 4 PEACE-1 stages; `ADT_to_mCRPC` (halting); 2 PREVAIL arms;
`prior_ARPI_to_progression` (halting); 4 KEYNOTE-921 stages. Integrator `tsit5`,
`log_solve`. Every stage sets its regimen with an event at stage time 0.

## Measurements

Times are per full training iteration: one `SimulatePipeline('training')` plus
`backward()` on the summed `OS_survival`.

| Configuration | Patients | Forward | Backward | Total |
|---|---:|---:|---:|---:|
| Smoke run, untrained, units disabled, `rtol` 1e-4, no gradients | 8 | about 20 s | — | about 20 s |
| Same, with gradients | 8 | about 30 s | about 34 s | about 64 s |
| Profiled (cProfile), sharing the CPU with another run | 16 | 48.6 s | 39.6 s | 88.1 s |
| Clean baseline, 14 threads | 16 | 33.9 s | 40.3 s | 74.1 s |
| Clean baseline, 14 threads | 100 | 68.5 s | 84.5 s | **153.0 s** |
| Profiled (cProfile overhead included) | 100 | 80.0 s | 99.8 s | 179.8 s |
| One thread only | 100 | 39.5 s | 59.7 s | 99.1 s |
| All applied levers (below) | 100 | 21.9–22.4 s | 21.5–22.7 s | **about 44 s** |

Going from 16 to 100 patients barely changed the solver work (3,115 to 3,388 `tsit5`
steps), and the cost per RHS evaluation stayed about the same. The workload is
**overhead-bound**: many small tensor operations, each paying Python and dispatch
cost, replayed again by autograd in the backward pass.

## Profile breakdown (100 patients, baseline)

| Where | Time | Share |
|---|---:|---:|
| Backward pass (autograd over every forward operation) | 100 s | 55% |
| Forward: RHS evaluations (20,842 calls, about 3 ms each) | 62 s | 34% |
| ↳ draft's explicit `AlgebraicCalculator` (`_Compute` and 367,000 calls to its per-state lookup helper) | 18 s | 10% |
| ↳ kernel modulation (neural-network calls), basis building, rate assembly | about 30 s | 17% |
| Forward: solver bookkeeping (step control, interpolation, 257 interval restarts) | about 13 s | 7% |
| Forward: transforms (mostly RECIST, about 2.6 s), events, stage overhead | about 5 s | 3% |

At 16 patients the picture was the same: 19,204 RHS calls at about 1.6–2.5 ms each,
with the algebraic calculator about 45% of RHS time.

## RHS evaluations per stage (100 patients, one thread)

Before the levers (`rtol` 1e-4, PSA checks every 28 d, scans every 84 d):

| Stage | Active patients | Intervals | RHS evaluations |
|---|---:|---:|---:|
| `ADT_to_mCRPC` | 100 | 132 | 7,264 |
| `prior_ARPI_to_progression` | 0 (all skipped) | 67 | 3,690 |
| `untreated_to_metastatic` | 100 | 45 | 2,482 |
| EMBARK arms (3) | 100 | 2 each | about 1,005 each |
| mHSPC arms (3) | 100 | 2 each | 674–710 |
| PEACE-1 continuation stages (2) | 100 | 2 each | about 660 |
| PREVAIL arms (2) | 0 | 2 | about 300 each |
| PEACE-1 docetaxel and KEYNOTE-921 stages (6) | 0–100 | 2 | 62–74 each |
| **Total** | | | **20,844** |

After the levers (`rtol` 1e-2, PSA checks every 84 d, scans every 182 d):

| Stage | Active patients | Intervals | RHS evaluations | Share |
|---|---:|---:|---:|---:|
| `ADT_to_mCRPC` | 100 | 45 | 2,104 | 16.7% |
| `untreated_to_metastatic` | 100 | 22 | 1,314 | 10.4% |
| `prior_ARPI_to_progression` | 0 | 23 | 1,232 | 9.8% |
| EMBARK arms (3) | 100 | 2 each | 1,136–1,154 each | about 27% |
| mHSPC arms (3) | 100 | 2 each | 776–890 | about 19% |
| PEACE-1 continuation stages (2) | 100 | 2 each | 716–842 | about 12% |
| PREVAIL and KEYNOTE-921 stages | 0 | 2 each | 62 each | about 3% |
| **Total** | | | **12,586** | |

Observations:

- Each solver restart (one per event check time) costs about 55 RHS evaluations, so
  check density in the halting stages drove most of the original cost.
- The kernel keeps integrating a stage after every patient is skipped or halted
  (`prior_ARPI_to_progression` used 1,232–3,690 evaluations with no active patients).
- Halted patients save nothing: the batch is overhead-bound, so only shortening or
  stopping a whole stage saves work.

## Constraint data versus cost

| Arm group | Rows (of 1,430) | Share of data | Share of RHS evaluations (after levers) |
|---|---:|---:|---:|
| EMBARK | 1,011 | 70.7% | about 27% |
| PEACE-1 | 316 | 22.1% | about 13% |
| mHSPC (LATITUDE, ARCHES) | 48 | 3.4% | about 19% |
| PREVAIL | 49 | 3.4% | about 1% |
| KEYNOTE-921 | 6 | 0.4% | about 2% |
| Halting stages (no data) | 0 | 0% | about 37% |

The long follow-up arms hold 96.2% of the data, so shortening them is costly in
information; the halting stages hold none but take about 37% of the work.

## Levers

### Applied

| Lever | Change | Effect |
|---|---|---|
| One intra-op thread | `torch.set_num_threads(1)` in `_DefineSimulatorOptions` (`run_batch` also sets `OMP_NUM_THREADS=1`) | 153 s to 99 s (×1.55), measured alone |
| Sparser halting checks | `psa_check_days` 28 to 84 (PCWG-style 12 weeks); `untreated_scan_days` every 84 to every 182 d | intervals 132/67/45 to 45/23/22 |
| Looser tolerance | `rtol` 1e-4 to 1e-2 (log space) | fewer steps per interval |
| Vectorized `AlgebraicCalculator` | one `index_select` of 17 state columns, one parameter split, no per-call `broadcast_to`; outputs bit-identical | about 10% of forward time targeted |
| **Combined** | | **153 s to about 44 s (×3.5)**; RHS evaluations 20,844 to 12,586 |

Accepted trade-offs: castration-resistance and progression times resolve only to the
nearest 84-day check; distant detection to the nearest 182-day scan; about 1%
relative error per step in log space.

### Applied later (not yet timed)

| Lever | Change | Expected effect |
|---|---|---|
| Aggressive halting caps | `crpc_max_days` 3,650 to 588; `arpi_max_days` 1,826 to 504 (median time to progression plus one 84-day confirmation check: PEACE-1 control CRFS median 487 d; PREVAIL enzalutamide PSA PFS median 341 d). Keeps about half of progressors. | about 85% of `ADT_to_mCRPC` and about 70% of `prior_ARPI_to_progression` evaluations; about 20% of an iteration |
| 4-year follow-up | `embark_followup_days` 3,744 to 1,461; `mhspc_followup_days` 2,557 to 1,461 (PEACE-1 continuation 1,335 d) | shortens the arms holding most of the work |

Consequences:

- The constraint table drops from 1,430 to **794 rows (44.5% dropped)**: EMBARK
  1,011 to 496, PEACE-1 316 to 196, mHSPC 48 to 47. The dropped rows are the 4–8-year
  survival tails, where arms separate most.
- The caps favor fast progressors in the PREVAIL and KEYNOTE-921 arms.
- With the current starting values, castration resistance occurs at about 2,500–3,500
  days on ADT, so the 588-day cap leaves the mCRPC and KEYNOTE-921 arms empty at the
  start of fitting unless the starting dynamics are sped up (or the direct-entry
  design revision below is adopted).

### Not applied

| Lever | Expected effect | Status |
|---|---|---|
| Compilation (`compile_solver` and RHS compilation) | estimated ×4–10 on overhead-bound work; unmeasured | unavailable on this machine. User reports that `compile_solver=True` is **slower** on a remote machine with a compiler (see below). Set aside for this machine by user decision. |
| Skip stage intervals with no active patients | up to ×1.2 here; more once patients halt early | kernel change |
| Batch sibling branch stages into one solve | about ×3–4 on the arms (cost about the same as one arm in the overhead-bound regime) | kernel change |
| Leaner kernel RHS overhead (modulation network calls, basis building) | unquantified | kernel change |
| Starting step size `dt` for `tsit5` | fewer warm-up steps after each of about 90 halting-stage restarts | options-only change; proposed, not measured |
| Per-stage solver tolerance (looser in halting stages) | fewer steps where no data are scored | kernel change |

Projection: without compilation, draft-side levers reach roughly 30–45 s per
100-patient iteration (now about 44 s before caps and truncation); kernel changes to
skip idle stages and batch sibling arms could plausibly reach roughly 10–15 s; below
that likely needs compilation.

## Halting stages: approaches considered

- **Set the post-halting state with an event instead of simulating:** not possible as
  such. The state at the halt time is the output of the nonlinear dynamics up to it;
  only a closed-form solution (not available) or a learned surrogate could replace it.
- **Rescale time** (multiply all rates by k, divide the duration by k): no gain.
  Adaptive `tsit5` chooses steps from the change in state relative to tolerance, so
  the step count, RHS evaluations and restarts are unchanged; only a fixed-step solver
  would gain, identically to a larger step.
- **Duration caps:** applied (above).
- **Directly initialized mCRPC entry states** instead of simulating `ADT_to_mCRPC` and
  `prior_ARPI_to_progression`: supported by the design's agreed principle on
  initializing without assuming a route. Removes about 3,300 of 12,586 RHS
  evaluations (about 26%) and the empty-branch and ungradientable-gate problems; the
  cost is decoupling those settings from each patient's CSPC course and 12 new
  weakly identified entry parameters. Drafted as a design revision
  (`design.proposed.md`, diff in `design.mcrpc-entry.diff`; Requirement 23
  unreviewed), awaiting review.

## Related correctness issues found while profiling

| Issue | Effect | Resolution |
|---|---|---|
| Kernel in-place write-back after an event at a reported time (`core.py` 5688–5693) | backpropagation fails for every stage (each has a regimen event at t = 0) | bug report written; draft workaround: `QuasiSteadyODEModel._ComputeAlgebraics` evaluates algebraics on a copy of `Y` (one extra copy of `Y` per interval, negligible) |
| Draft `AlgebraicCalculator` cached computed tensors | checkpoint `deepcopy` of the universe failed (first short run crashed) | `__getstate__` copies a detached clone of the cache |
| Kernel `Model.CollapseProbabilisticStructure` gives the RHS a separate design copy whose calculator is never refreshed | collapsed checkpoint evaluation failed when the cache was dropped (second short run crashed) | same `__getstate__` keeps a detached cache; latent kernel issue for any design-held cache |
| Unit inference cannot read algebraic units | `unit_mode="disabled"`, which also drops declared parameter bounds | feature request written; bounds unenforced |
| Inductor needs MSVC on Windows | compile options silently ineffective locally | noted above |

## Short optimization run

`python problem.py optimize 16 --max_iters 10 --seed 0` (after the levers and fixes)
completed: training loss 7.13e8 to 2.97e8 over 10 iterations; best collapsed loss
7.52e8 to 3.65e8. The large magnitude likely comes from the fixed empty-population
penalty for constraints in stages with no eligible patients (mCRPC, KEYNOTE-921) and
from heuristic or regularization terms; not yet broken down.

## Suggested run command

From `drafts/current`:

```bash
../../../../.venv/Scripts/python.exe -m turin_kernel.run_batch problem.py constraints batch_out 8 100 --hyperpar_grid "{'max_iters': [300]}" --timeout 300
```

8 single-threaded replicas of 100 patients; about 3.7 hours per replica at the
44 s/iteration measured before the caps and truncation, plus checkpoints.
