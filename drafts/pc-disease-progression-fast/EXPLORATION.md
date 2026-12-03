# Barebones prostate progression exploration

The current design is implemented in `design_impl.py`. `explore_dynamics.py`
evaluates its native Turin `StructuredRHS` through SciPy DOP853 to support an
accurate threshold crossing. It does not hand-code a second set of ODEs.
This is a runnable exploration harness, not a complete optimizer `Problem`.
No fitting, cohort calibration, or clinical validation has been performed.

From `kernel/agentic`, run:

```powershell
../../.venv/Scripts/python.exe drafts/current/explore_dynamics.py
```

Each run creates a new timestamped directory under this draft's `exploration/`:

- `dynamics.png`: burden, testosterone, PSA, and phenotype trajectories.
- `trajectories.csv`: all 13 states, eight algebraics, and composition readouts.
- `settings.json`: the full illustrative numerical specification.
- `summary.json`: numerical checks, scenario endpoints, source hashes and versions.

To change a subset of settings, create a JSON file such as:

```json
{
  "initial_D_fraction": 0.6,
  "initial_H_fraction": 0.5,
  "delayed_JNJ_days": 300,
  "rates": {"dissemination": 0.00005},
  "explicit": {"tumor.availability_ratio": 0.2}
}
```

Then pass `--settings path/to/settings.json`. A saved run's complete settings
file can also be supplied to reproduce it. Optional `--outdir` must name a new
directory; existing output directories are never overwritten.

## Scope and interpretation

Every numerical default is a toy exploration choice, including testosterone,
growth, death, drug response, metastatic detection, and treatment delay. None is
an extracted quantitative estimate from the curated KB. The structural evidence
remains documented in `design.approved.md`; no external biological source was
added for this implementation. Outputs cannot establish JNJ-6143 efficacy or
benefit from earlier treatment.

The baseline has local disease, exactly zero distant cells, and independent
AR-dependence and bindable-AR availability fractions. Dissemination conserves
cell number while transferring cells between locations. The pre-ADT stage ends
at the first upward crossing of a configurable distant-burden threshold. If no
crossing occurs, only pre-ADT results are returned. At the crossing all biological
states carry forward, while exposures are assigned for three comparisons: ADT
alone, ADT plus JNJ at entry, and ADT plus JNJ after a delay. The delayed branch
is a timing comparison; it does not diagnose CRPC. The current runner explores
this one progression sequence, not all four disease settings as calibrated
patient populations. Comparing at a common end date also means the early arm
has longer cumulative drug exposure.

## Numerical conventions and limitations

- Time is in days, tumor burden in gigacell (one billion cells), circulating
  testosterone in nanomole/liter, and tumor-derived PSA in microgram/liter.
  Local androgen support and both maintained drug inputs are dimensionless.
  PSA excludes the nonmalignant prostate contribution.
- Native `Grows` uses Gompertz growth. Capacity is fixed at the same illustrative
  absolute value for each tumor population. A positive reference state defines
  this capacity; actual distant initial conditions remain zero. The capacity
  reference is never reset at treatment boundaries. Equal capacities per
  population can themselves change phenotype fractions as differently sized
  populations approach capacity, even without treatment.
- Native additive modulation is a sigmoid of a bias plus signed weighted
  `log1p` inputs. All normalization scales are one in the stated units. The
  supplied zero-drug death rate is converted to a maximal native rate by
  dividing by the sigmoid of the death bias. JNJ promotes this existing death
  rule; no separate killing reaction is introduced. The same death mapping is
  assigned across all eight populations, with availability entering through
  `Engagement_H` or `Engagement_L`. Sharing is enforced by initialization in
  this fixed-parameter runner; future fitting must explicitly tie those
  modulation parameters if sharing is to persist.
- Modulator sign/activity priors and fixed reaction inputs are preserved.
  No optimizer settings are introduced and `relax_D_input` remains false.
- Unit metadata is retained, but runtime unit enforcement is disabled because
  custom algebraic input units are not registered with the native checker.
  The runner explicitly checks positive parameters and the availability bound;
  dimensional consistency has not been certified by the kernel unit checker.
- The runner checks finite nonnegative trajectories, exact biological-state
  carryover, threshold accuracy, equal drug response at equal availability,
  no distant disease without dissemination, and endpoint convergence for the
  ADT-alone branch under tighter solver tolerances. These are numerical and
  structural checks, not biological validation.

The next useful step is to explore sensitivity to the illustrative assumptions
before calibrating them against quantitative KB observations.
