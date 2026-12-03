### Pipeline Summary

Minimal training pipeline for the approved `pc-disease-progression-fast` design. It runs the regimens of EMBARK, LATITUDE, ARCHES, PEACE-1, PREVAIL and KEYNOTE-921 as one fixed tree built from the kernel's `Sequence`, `Branch`, `Stage` and `Event`. This document covers pipeline construction only. Data targets, constraints and scoring are out of scope.

Every trial population is reached by simulating untreated disease forward from the design's nonmetastatic baseline. No disease setting has its own initialization.

### Conventions

- **Drug inputs** (CavgPK, dimensionless): `systemic.ADT`, `systemic.Abiraterone` with `tumor.Abiraterone` (always set together), `tumor.Enzalutamide`, `tumor.Docetaxel`, `tumor.PD1_blockade`, `tumor.JNJ_6143`.
- **Exposures:** every drug that is on is set to 1.0, the reference regimen (design Requirement 7). Every drug that is off is set to 0.0. `tumor.JNJ_6143` is 0.0 in every stage. Prednisone is not modeled.
- **One regimen per stage:** each stage holds one constant regimen, set by a single event at stage time 0 that assigns every drug input explicitly, including zeros. A stage boundary is placed wherever any drug starts, stops or changes. A drug that continues across a boundary is assigned again in the next stage.
- **No resets:** every dynamic state carries across boundaries. There is no growth-reference reset, no immune re-initialization and no phenotype resampling (design SE-069). Growth-capacity references are set once, at `entry`.
- **Times:** days. Event schedules are stage-relative.
- **Survival draw:** one per-patient uniform draw is sampled once and shared by every branch (design Requirement 17a). It is drawn by the sampler, not by a stage.
- **Simplifications:** treatment runs for the stage's whole duration. There are no protocol stops, crossover, post-progression therapy, EMBARK week-37 suspension or trial-specific eligibility. Each taxane course is one averaged-exposure block. PD-1 blockade continues for the rest of follow-up, with no cycle cap.

### Pipeline Tree

```
Sequence
├─ entry
└─ Branch
   ├─ embark_leuprolide
   ├─ embark_enza_leuprolide
   ├─ embark_enza_mono
   └─ Sequence
      ├─ untreated_to_metastatic                    [halt: distant detection]
      └─ Branch
         ├─ mhspc_ADT                               LATITUDE / ARCHES control
         ├─ mhspc_ADT_abi                           LATITUDE
         ├─ mhspc_ADT_enza                          ARCHES
         ├─ Sequence                                PEACE-1 control
         │  ├─ peace1_ADT_doc
         │  └─ peace1_ADT
         ├─ Sequence                                PEACE-1 abiraterone arm
         │  ├─ peace1_ADT_doc_abi
         │  └─ peace1_ADT_abi
         └─ Sequence
            ├─ ADT_to_mCRPC                         [halt: castration resistance]
            └─ Branch
               ├─ mcrpc_ADT                         PREVAIL placebo
               ├─ mcrpc_ADT_enza                    PREVAIL
               └─ Sequence
                  ├─ prior_ARPI_to_progression      [halt: PSA or radiographic progression]
                  └─ Branch
                     ├─ Sequence                    KEYNOTE-921 control
                     │  ├─ k921_ADT_doc
                     │  └─ k921_ADT
                     └─ Sequence                    KEYNOTE-921 pembrolizumab arm
                        ├─ k921_ADT_doc_PD1
                        └─ k921_ADT_PD1
```

20 stages. Every leaf is a reported arm; the stages `entry`, `untreated_to_metastatic`, `ADT_to_mCRPC` and `prior_ARPI_to_progression` are shared histories.

### Stages

| Stage | ADT | Abi | Enza | Doc | PD1 | Duration | Halt event | Inclusion |
|---|:-:|:-:|:-:|:-:|:-:|---|---|---|
| entry | 0 | 0 | 0 | 0 | 0 | 0 | none | all |
| embark_leuprolide | 1 | 0 | 0 | 0 | 0 | `embark_followup_days` | none | all |
| embark_enza_leuprolide | 1 | 0 | 1 | 0 | 0 | `embark_followup_days` | none | all |
| embark_enza_mono | 0 | 0 | 1 | 0 | 0 | `embark_followup_days` | none | all |
| untreated_to_metastatic | 0 | 0 | 0 | 0 | 0 | `untreated_max_days` | distant detection | all |
| mhspc_ADT | 1 | 0 | 0 | 0 | 0 | `mhspc_followup_days` | none | detected |
| mhspc_ADT_abi | 1 | 1 | 0 | 0 | 0 | `mhspc_followup_days` | none | detected |
| mhspc_ADT_enza | 1 | 0 | 1 | 0 | 0 | `mhspc_followup_days` | none | detected |
| peace1_ADT_doc | 1 | 0 | 0 | 1 | 0 | `peace1_docetaxel_days` | none | detected |
| peace1_ADT | 1 | 0 | 0 | 0 | 0 | `mhspc_followup_days` − `peace1_docetaxel_days` | none | detected |
| peace1_ADT_doc_abi | 1 | 1 | 0 | 1 | 0 | `peace1_docetaxel_days` | none | detected |
| peace1_ADT_abi | 1 | 1 | 0 | 0 | 0 | `mhspc_followup_days` − `peace1_docetaxel_days` | none | detected |
| ADT_to_mCRPC | 1 | 0 | 0 | 0 | 0 | `crpc_max_days` | castration resistance | detected |
| mcrpc_ADT | 1 | 0 | 0 | 0 | 0 | `mcrpc_followup_days` | none | castration-resistant |
| mcrpc_ADT_enza | 1 | 0 | 1 | 0 | 0 | `mcrpc_followup_days` | none | castration-resistant |
| prior_ARPI_to_progression | 1 | 0 | 1 | 0 | 0 | `arpi_max_days` | PSA or radiographic progression | castration-resistant |
| k921_ADT_doc | 1 | 0 | 0 | 1 | 0 | `k921_docetaxel_days` | none | ARPI-progressed |
| k921_ADT | 1 | 0 | 0 | 0 | 0 | `k921_followup_days` − `k921_docetaxel_days` | none | ARPI-progressed |
| k921_ADT_doc_PD1 | 1 | 0 | 0 | 1 | 1 | `k921_docetaxel_days` | none | ARPI-progressed |
| k921_ADT_PD1 | 1 | 0 | 0 | 0 | 1 | `k921_followup_days` − `k921_docetaxel_days` | none | ARPI-progressed |

The Abi column sets both `systemic.Abiraterone` and `tumor.Abiraterone`. The prior AR-pathway inhibitor before KEYNOTE-921 is enzalutamide; it stops at the boundary into the KEYNOTE-921 stages.

### Events and Triggers

- **Regimen assignment:** each stage has one untriggered `EventAction` at time 0 that sets the stage's six drug inputs.
- **Patient setup at `entry`:** `entry` sets every drug input to 0. As the first stage, it takes the population's initial conditions; the design's baseline initialization (tumor populations, quasi-steady immune pools, Androgen near equilibrium, growth-capacity references) belongs to the population initialization component, not to a pipeline event.
- **Distant detection** (`untreated_to_metastatic`):
  - **Trigger:** `tumor.Distant_burden ≥ D_detection`.
  - **Schedule:** checked at `untreated_scan_days`.
  - **Effect:** halts the stage for patients where it fires.
- **Castration resistance** (`ADT_to_mCRPC`): the design's modeled biochemical castration-resistance time with the PCWG3-as-applied rule.
  - **Trigger:** PSA_tumor at least 25% and at least 2 ug/L above the running nadir, confirmed by a second qualifying value at least 21 d later, while `systemic.Androgen ≤ T_c`. T_c defaults to 1.73 nmol/L.
  - **Schedule:** checked every `psa_check_days` (28 d).
  - **Effect:** halts on confirmation.
- **PSA or radiographic progression** (`prior_ARPI_to_progression`): the design's modeled PSA-or-radiographic progression time, approximating PCWG3 progression on the preceding therapy.
  - **Trigger:** either the same PCWG3-as-applied PSA rule, without the Androgen condition, which ADT already holds; or the burden-proxy radiographic progression: distant diameter `d_ref` x (`tumor.Distant_burden` / `D_detection`)^(1/3) at least max(1.2 x nadir, nadir + 5 mm) over earlier checks, while `tumor.Distant_burden` ≥ `D_detection`. The radiographic rule is unconfirmed and has no bone-scan criterion (design open question 20).
  - **Schedule:** both rules are checked every `psa_check_days`.
  - **Effect:** halts on the first of the two.
- **PSA progression state:** both PSA progression triggers need history. A non-halting bookkeeping event on the same schedule stores the running nadir, a pending-rise flag and the pending-rise time in namespace fields, and the trigger reads them. The bookkeeping resets at the start of each stage that uses it, so the baseline and nadir are measured from that stage's start.

### Inclusion Criteria

The kernel runs every branch on every patient, so the stages downstream of each halting stage carry an `inclusion_criterion(universe, prior_traj_set)`:

- **detected:** the distant-detection event fired in `untreated_to_metastatic`.
- **castration-resistant:** detected, and the castration-resistance event fired in `ADT_to_mCRPC`.
- **ARPI-progressed:** castration-resistant, and the PSA-or-radiographic progression event fired in `prior_ARPI_to_progression`.

Patients for whom an event never fires before the stage's maximum duration are excluded from everything downstream of it.

### Pipeline Inputs

| Input | Meaning |
|---|---|
| `embark_followup_days` | EMBARK arm duration |
| `untreated_max_days` | Maximum untreated time before distant detection |
| `untreated_scan_days` | Distant-detection check times |
| `mhspc_followup_days` | mHSPC arm duration, including PEACE-1 |
| `peace1_docetaxel_days` | PEACE-1 docetaxel block (126 d: 6 × 21-d cycles) |
| `crpc_max_days` | Maximum ADT time before castration resistance |
| `mcrpc_followup_days` | PREVAIL arm duration |
| `arpi_max_days` | Maximum prior enzalutamide time before PSA or radiographic progression |
| `k921_docetaxel_days` | KEYNOTE-921 docetaxel block (210 d: 10 × 21-d cycles) |
| `k921_followup_days` | KEYNOTE-921 arm duration |
| `psa_check_days` | PSA check interval (28 d) |
| `psa_confirm_days` | PSA confirmation interval (21 d) |
| `d_ref_mm` | Diameter of a `D_detection` burden for the radiographic proxy (design `d_ref`, 10 mm) |
| `T_c_nmol_per_L` | Castrate threshold (1.73 nmol/L) |
| `D_detection_gigacell` | Distant-detection threshold (1 gigacell by design convention) |
| `visit_days` | Clinical visit interval (60.875 d, every other month) |

Output times for each stage are its visit grid (every `visit_days` from stage start), its event check times, its endpoints and the times its constraint rows use. Visit-based readouts (PSA response and progression, RECIST, BOR, ORR) are evaluated on the visit grid only.

### Proposed Status

Pipeline: proposed.
