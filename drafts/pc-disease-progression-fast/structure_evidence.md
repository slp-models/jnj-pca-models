# Evidence supporting model structure

Draft: `pc-disease-progression-fast`  
Started: 2026-11-16  
Biological evidence source: `research_review/prostate_cs_kb` only.

## Relationship to the design

The existing [design](design.proposed.md#design-summary) already records evidence
for the implemented tumor, RIPTAC, ADT, androgen, dissemination, and PSA structure
under **Evidence supporting the initial structure**. Its compartment assumptions
and evidence limitations are also part of the rationale. Those records are
retained there rather than duplicated here. The current implementation baseline
is [design.approved.md](design.approved.md#design-summary).

This companion records additional supporting evidence and decision boundaries
as components are discussed. Recording evidence here does not adopt a mechanism,
approve a design change, or change the implementation. The design specifies
what is included; this file explains additional evidence bearing on that choice.

For each new component, record the proposed structural implication, KB edge and
evidence IDs, reference keys, confidence, causal status, context, limitations,
conflicts, and adoption status. Separate empirical support from the mathematical
representation chosen to approximate it. Preserve previous decisions when
revising an entry, and identify what supersedes them.

## Additional evidence reviewed

### SE-001 — Testosterone and the castration-resistance readout

- **Status:** Reviewed; detailed stage classifier deferred. The circulating
  testosterone state is already implemented and supported in the design.
  Update (SE-041): a modeled biochemical castration-resistance time is now defined
  as an explicit readout with a configurable castrate threshold; CSPC and CRPC
  labels remain supplied descriptors.
- **Finding:** The KB records clinical castration-resistance definitions using
  progression despite castrate testosterone. Its PCWG4 extraction retains a
  testosterone-suppression threshold of <=50 ng/dL, with `value_si=1.73` and
  `unit_si=nmol/L`. This is the KB's supplied conversion, not a new calculation.
- **Provenance:** `E003`, reference `PMID:26244877`; `END_E082` and
  `endpoints:END_EV012`, reference [PMID:41744290](https://pubmed.ncbi.nlm.nih.gov/41744290/).
- **Strength:** Moderate; `causal_status=associative` for both edges. The PCWG4
  evidence row is `full_text_OA`; this is a clinical convention, not a causal
  mechanism or an estimated tumor-growth threshold.
- **Structural implication:** A future CRPC readout should combine testosterone
  with an explicitly chosen progression definition and observation history.
  Neither AR-bypass fraction nor elapsed time on ADT alone defines that readout.
- **Conflict/limit:** `kb_open_questions.csv` records disagreement over the
  castrate threshold and assay dependence. Keep the convention explicit and
  configurable; the entry does not resolve that disagreement.

### SE-002 — PSA progression requires history and can diverge from imaging

- **Status:** Reviewed; a formal progression readout is deferred. The existing
  separate PSA production and clearance structure is retained.
  Update (SE-041): PSA progression is now defined in the design as explicit
  readouts under both the PCWG4 and PCWG3-as-applied rules; their absolute
  thresholds depend on the PSA scale, which is not yet anchored (Requirement 18).
- **Finding:** The extracted PCWG4 PSA-progression rule uses a rise from baseline
  or nadir confirmed by a second rise at least 21 days later, with a minimum
  absolute rise of 0.2 ng/mL (`value_si=0.2`, `unit_si=ug/L`). The extraction
  retains the older criteria and requests reporting both. A separate extraction
  flags PSA/imaging discordance under potent AR inhibition.
- **Provenance:** `endpoints:END_EV001` and `endpoints:END_EV005`, linked to
  `END_E009`; reference [PMID:41744290](https://pubmed.ncbi.nlm.nih.gov/41744290/).
- **Strength:** Moderate evidence rows and edge; `causal_status=associative`.
  Both evidence rows are `full_text_OA`. Numerical definitions above are copied
  from the KB, including its supplied unit conversion.
- **Structural implication:** Preserve a distinct PSA readout and, when needed,
  use observation history for confirmation and nadir calculations. Do not make
  PSA progression identical to tumor-burden growth or radiographic progression.
- **Limit:** These criteria are not yet implemented. Tumor-derived PSA in the
  current model does not include a nonmalignant prostate contribution. A direct
  drug effect on secretion would require its own evidence review and decision.

### SE-003 — Detectable metastatic disease is an observation convention

- **Status:** A coarse distant-burden threshold is implemented as an explicit
  modeling approximation; clinical imaging mapping remains deferred.
- **Finding:** The KB endpoint catalogue defines MFS using new distant metastasis
  on conventional imaging or death. Its nmCRPC trial evidence links the clinical
  setting to this endpoint.
- **Provenance:** `endpoints_pathophysiology_table.csv`, row `MFS`; `END_E037`,
  reference [PMID:29949494](https://pubmed.ncbi.nlm.nih.gov/29949494/).
- **Strength:** Moderate; `causal_status=associative` for the cited edge. This
  observation/endpoint relationship is not evidence for a dissemination rate.
- **Structural implication:** Distinguish underlying distant cells from detected
  metastatic status. Changing the observation label need not alter intrinsic
  tumor biology. MFS also includes death; the current detection crossing alone
  is not a complete MFS endpoint.
- **Limit:** These cited records do not calibrate the runner's burden-to-detection
  threshold. Imaging modality, assessment schedule, and progression conventions
  must be specified before claiming a clinical imaging endpoint. The KB records
  cross-trial imaging-definition differences as a conflict.
- **Update (SE-040):** Death is now represented. The modeled
  metastasis-free survival time is the earlier of the detection crossing and
  modeled death. Imaging modality and assessment schedule remain unspecified, so
  it is still not a clinical MFS classifier.

### SE-004 — PSA change does not establish survival benefit

- **Status:** Interpretation constraint; no survival mapping added when recorded.
  Update (SE-040): a burden-based hazard mapping was later added. Its inputs are
  burden and a burden-derived net regrowth rate, not the PSA trajectory, so this
  constraint still holds.
- **Finding:** The PCWG4 extraction states that post-treatment PSA change lacks
  surrogate properties. The broader KB records differing treatment-specific
  surrogacy results rather than a universal PSA-to-survival relationship.
- **Provenance:** `endpoints:END_EV003`, reference
  [PMID:41744290](https://pubmed.ncbi.nlm.nih.gov/41744290/); linked edge `END_E016`.
- **Strength:** The individual consensus evidence row is Moderate and
  `full_text_OA`; the broader surrogacy edge is Low and
  `causal_status=associative`. These grades describe different evidence scopes.
- **Structural implication:** Do not derive overall survival directly from the
  current PSA trajectory without a separately justified mapping.
- **Conflict:** The Endpoints conflict record reports treatment-specific
  differences in surrogacy analyses. It is retained as uncertainty, not resolved
  by selecting one favorable study.

## Modeling decisions that are not empirical findings

These decisions already appear in the design or exploration notes. They are
indexed here to prevent them from being mistaken for evidence-backed estimates:

- Independent AR-dependence and bindable-AR availability at initial baseline:
  user-selected assumption; independence is not established by the cited work.
- Binary D/B and H/L phenotypes, lumped local/distant locations and local androgen
  support: tractability choices, not measured biological categories or counts.
- RIPTAC promotion of existing intrinsic death rules: the requested mathematical
  representation. Evidence for cell killing does not establish that particular
  rate law. Identical death mappings at equal availability remain an assumption.
- Toy rate constants, capacities, exposures, initial fractions, detection burden,
  and treatment delays: exploratory settings, not KB-derived calibration values.
- A delayed RIPTAC branch is a timing comparison; its start is not an implemented
  diagnosis of CRPC. Equal population capacities can change phenotype fractions
  without treatment; that behavior follows the growth representation.
- Survival hazard chain (SE-040): the learned mapping form, the burden gate, the
  net-regrowth window, the background hazard and the hazard cap are modeling
  conventions. The KB gives prognostic associations for the direction of the
  dependence and no hazard magnitude or background mortality.
- PSA and castration-resistance classifiers (SE-041): the PSA-response
  confirmation interval, the PCWG3 confirmation rule, the date assigned to a PCWG4
  progression, the baseline reference for a patient with no decline, and the
  default castrate threshold are choices set at review, not KB findings.
- Nonmalignant PSA (SE-042): reading `PSA_tumor` as total serum PSA is a
  simplification, not a finding. The KB has no benign-gland PSA value, so the size
  of the resulting optimism in the deep-response criteria is unknown.

See [EXPLORATION.md](EXPLORATION.md) for numerical conventions and checks.
Numerical verification is separate from biological support and validation.

## Verification record

2026-11-16: Checked all newly cited edge IDs, evidence UIDs and reference keys
against the curated CSV tables. Checked quoted testosterone and PSA thresholds,
their original and SI units, and the confirmation interval against the evidence
rows. Reviewed cited edges' audit notes and the relevant threshold, imaging,
and PSA-surrogacy conflicts. No cited edge in these additional entries has a
nonempty audit note. No external biological evidence was used.

## Therapeutic extension: enzalutamide and abiraterone

Reviewed 2026-11-16. **Current status (SE-013): the proposal retains distinct
enzalutamide and abiraterone actions and fixed D/B clones. V-specific components
have been removed at the user's request. SE-012 records the superseded V-inclusive
proposal. GR adaptation and therapy-induced changes in clone identity remain
excluded. These proposal changes have not been implemented.** These entries support
choosing mechanisms, not numerical drug-response parameters. No potency,
induction rate, or resistant-cell prevalence is inferred from qualitative data.

### SE-005 — Enzalutamide acts at AR rather than androgen production

- **Support:** `MOD-E112` assigns AR as the enzalutamide target; Moderate,
  `causal_status=associative`, reference
  `WEB:xtandienzalutamidefdaprescribinginformationsp`. This regulatory-label
  reference is **not independently re-verified**, per the KB reference record.
  `E069` and `ar_dependence:EV086`, reference `PMID:24882673`, record an
  enzalutamide-associated shift in AR localization; Low,
  `causal_status=causal-supported` for the edge; evidence access `full_text_OA`.
- **Implication:** Represent inhibition of susceptible AR signaling separately
  from androgen depletion. Reuse downstream growth and PSA processes. Explicit
  receptor trafficking is optional; the evidence does not demand those states
  for this minimal extension or calibrate an occupancy law.
- **Boundary:** AR signaling inhibition does not itself demonstrate removal of
  drug-bindable AR protein or loss of RIPTAC susceptibility.

### SE-006 — Abiraterone-sensitive steroidogenesis under castration

- **Support:** `E012` records suppression of intratumoral androgen synthesis;
  Moderate, `causal_status=causal-supported`. `E079` records the CYP17A1 target;
  Moderate, `causal_status=associative`. References `PMID:21807635` and
  `PMID:21612468`. The direct tissue-androgen perturbation extraction,
  `ar_dependence:EV101`, is Low, `abstract_only`, and from xenografts; it does not
  establish a human tumor androgen-response constant.
- **Implication:** Make the modeled tumor androgen-production process sensitive
  to abiraterone. Review how the lumped systemic production represents residual
  supply during ADT before assigning abiraterone's systemic action; suppressing
  only the already ADT-suppressed source could miss the distinct local mechanism.
  Separate production processes or fractions need not imply new endocrine organs.
- **Boundary:** The current Local_androgen state is effective support, not a
  measured steroid pool. Its abiraterone-sensitive fraction remains a modeling
  choice; do not assume every local support mechanism is CYP17A1-dependent.

### SE-007 — Ligand-independent AR activity differs from AR-bypass growth

- **Support:** `E030` and `E031`, references `PMID:23117885`, `PMID:19117982`,
  and `PMID:25184630`; Moderate edges, `causal_status=causal-supported`.
  AR-V7 lacks the ligand-binding domain, supports constitutive output, and
  contributes to enzalutamide resistance in models. The knockdown extraction
  `ar_dependence:EV054` is Low and `abstract_only`.
- **Implication:** Distinguish androgen-dependent, drug-susceptible AR output
  from variant-like output escaping ligand depletion and conventional AR
  antagonism. Keep both distinct from growth that does not require AR signaling.
  This distinction can initially be made in the signal representation; an
  additional cell population is needed only if its separate selection dynamics
  are to be modeled explicitly. The existing ligand_independent_drive is too
  broad to assign universal enzalutamide sensitivity without clarification.
- **Boundary:** `E035`, reference `PMID:25184630`, is Moderate and associative
  evidence for variant/full-length AR co-occurrence. Variant-positive cells are
  not necessarily devoid of full-length AR. The KB records assay-dependent
  variant prevalence and conflicting CTC-versus-tissue outcome associations;
  neither a universal prevalence nor guaranteed RIPTAC resistance is justified.

### SE-008 — Adaptive glucocorticoid-receptor bypass

- **Support:** `E038` and `E039`, references `PMID:24315100` and
  `PMID:28891793`; Moderate, `causal_status=causal-supported`. The direct
  preclinical resistance evidence `ar_dependence:EV057` is Moderate and
  `full_text_OA`. Adaptive GR regulation is supported, but clinical validation
  is limited. `E040`, reference `PMID:38226958`, is Low and associative; the
  GR-antagonist combination study did not meet its disease-control target.
- **Implication:** A reversible bypass-support process is a candidate for
  acquired escape beyond selection of pre-existing B populations. It is
  optional for an initial fixed-phenotype comparison and more consequential
  for a treatment-history model. A tumor-wide scalar would be a lumped
  approximation, not a measured patient-wide GR fraction.
- **Relationship to existing phenotypes (discussion, not adopted):** B is the
  current broad AR-bypass phenotype; GR is a specific candidate bypass mechanism.
  Fixed D/B populations capture differential selection but do not represent
  reversible acquisition of GR support within an initially AR-responsive cell.
  `ar_dependence:EV056`, `PMID:24315100`, Low, `full_text_OA`, links the observed
  increase to loss of AR feedback rather than clonal expansion. That attribution
  is context-specific, not proof that selection never contributes elsewhere.
  A minimal extension could let a dynamic effective GR-activity state rescue
  growth of the existing D populations under AR suppression. D would then mean
  baseline AR-responsive rather than strictly AR-dependent at all times. H/L
  availability labels need not change. Such rescue must remain separate from
  ligand-independent AR signaling, and its overlap with the existing B growth
  contribution must be made explicit to avoid counting the same support twice.
  The common GR state, response law, reversibility kinetics, and fixed implicit
  glucocorticoid background would all be modeling assumptions. Explicit
  corticosteroid treatment comparisons require revisiting that background.
- **Boundary:** Do not infer JNJ-6143 synergy from BET inhibition at the GR
  enhancer. That specific bridge is `E041`, Low, `causal_status=hypothesis`,
  reference `PMID:28891793`.

### SE-009 — AR amplification and binding-domain alterations

- **Support:** `E019`, reference `PMID:29909987`, and `E024`, reference
  `PMID:23842682`; Low, `causal_status=causal-supported`. The first supports
  altered sensitivity under increased AR/enhancer dosage in models; the second
  supports mutation-specific conversion of enzalutamide antagonism to agonism.
- **Implication:** Consider altered sensitivity or variant-specific response
  only when the relevant resistance population is represented. Initially treat
  these as scenario uncertainties rather than adding every molecular species.
- **Boundary:** Do not assign the same effect to every AR alteration. The KB
  flags conflicting clinical associations for AR alterations and ARPI outcomes.
  AR amplification is not interchangeable with the H/L RIPTAC-availability axis.

### SE-010 — ARPI exposure may change the subsequent RIPTAC target context

- **Support:** Enzalutamide-associated localization: `E069` and
  `ar_dependence:EV086`, `PMID:24882673`, Low, causal-supported edge.
  Abiraterone-associated AR expression: `E037` and `ar_dependence:EV102`,
  `PMID:21807635`, Low, causal-supported edge; xenograft evidence is
  `abstract_only`. The edge also cites `PMID:39352383`; the KB explicitly notes
  lack of consistent induction in paired human RNA-seq.
- **Implication:** Retain AR availability as distinct from functional AR
  dependence. Consider therapy-associated changes in availability/localization
  as sensitivity scenarios before adding adaptive H/L transitions.
- **Boundary:** The impact on JNJ-6143 engagement is a modeling hypothesis,
  not a measured consequence. The cited records do not establish competitive
  co-binding effects between enzalutamide and JNJ-6143 or quantitative synergy.

### SE-011 — Treatment history, PSA, and concomitant corticosteroid context

- **Support:** `E062` and `E063`, reference `PMID:31727538`, Moderate,
  `causal_status=associative`, record asymmetric second-line ARPI activity.
  They constrain expectations for sequencing but do not establish its unique
  cellular mechanism. PSA/imaging distinctions are recorded in SE-002.
- **Implication:** Avoid treating the drugs as interchangeable independent
  kill terms; carry tumor composition and any adopted adaptive states through
  switches. Route changes in AR output into the existing PSA production
  process so PSA can change without proportional cell loss.
- **Corticosteroid context:** `modalities:MOD-V157`, reference
  `WEB:zytigaabirateroneacetatefdaprescribinginforma`, records abiraterone with
  prednisone; Moderate, `regulatory_label`, not independently re-verified.
  This regimen record is not causal evidence for a tumor-growth effect of
  prednisone. An explicit glucocorticoid/ACTH/mineralocorticoid module would
  need a separate mechanistic review, especially if GR bypass is included.

**Verification:** All cited IDs and reference keys in SE-005 through SE-011 were
checked against the KB. Cited edges' audit notes were reviewed, as were the
AR-dependence conflict records and ARPI/RIPTAC availability notes. None of these
cited edges has a nonempty audit note. No new numerical parameter was adopted.

### SE-012 — Fixed clonal competition adopted for the proposed ARPI extension

Historical decision: the V-specific portions of this entry are superseded by
SE-013. The fixed-clone competition principle and distinct drug actions remain.

- **Decision:** User-directed simplification: exclude behavioral transitions
  within a clonal population. Resistance emerges through competition and
  differential net growth of populations already present at baseline. This is
  a scope decision, not evidence that adaptive mechanisms do not occur.
- **Proposed representation:** Retain D (androgen-dependent AR growth) and B
  (AR-bypass growth); add V with fixed constitutive variant-like AR support.
  Cross each with the existing H/L target-availability identities in both
  locations. Four additional tumor states allow V and D to compete independently;
  putting the same constitutive drive in every D cell would not represent that
  distinction. V may retain full-length AR and H or L availability.
- **Signal distinction:** Enzalutamide attenuates susceptible androgen-driven
  input shared by D and V; only V additionally receives the existing fixed
  ligand_independent_drive. V retains a partially drug-sensitive component, so
  it is not assumed uniformly unresponsive. B growth remains AR-independent.
  D/B PSA uses susceptible AR output, while V PSA uses combined V output.
- **Abiraterone action:** Add inhibitory modulation to the existing systemic
  and tumor androgen-production rules. Keeping one systemic source with both
  ADT and abiraterone modulators is a minimal effective approximation; it does
  not identify testicular and adrenal source fractions. No new endocrine organs
  or steroid precursor pools are claimed. Treating all modeled local support
  as abiraterone-sensitive is likewise an explicit simplification.
- **Evidence:** SE-005 through SE-007 provide the empirical mechanism support.
  Signal saturation equations, fixed clonal categories, shared PSA mapping,
  and the systemic production lump are modeling choices. GR evidence in
  SE-008 remains relevant context, but its proposed dynamic rescue is superseded
  by the user's exclusion of within-clone adaptation. SE-009 and SE-010 do not
  introduce mutation acquisition, AR induction, or H/L transitions.
- **Status:** Recorded in design.proposed.md; design.approved.md and Python
  implementation retain the earlier exploratory baseline. Treatment-comparison
  schedules and numerical parameters remain downstream work.

### SE-013 — V module omitted for simplicity

- **Decision:** The user requested omission of all V-related components. The
  current proposal contains only D/B growth phenotypes crossed with H/L target
  availability in the local and distant locations: eight tumor populations.
- **Removed:** Four V populations; their growth, death, PSA and dissemination
  rules; variant-specific signaling and constitutive-drive parameter; V-related
  burden contributions, initialization fractions, and readouts. No constitutive
  drive is reassigned to D or B.
- **Retained:** Enzalutamide attenuation of susceptible AR drive; abiraterone
  inhibition of the existing systemic and tumor androgen-production rules;
  shared RIPTAC death modulation; fixed clonal response functions; competition
  and phenotype-preserving dissemination. Baseline D/B fractions remain
  independent of H/L availability.
- **Interpretation:** This is a tractability choice, not evidence against
  variant-mediated resistance. The variant evidence in SE-007 remains historical
  context and does not support an active variant module. B denotes AR-bypass
  growth, not a surrogate label for variant-dependent growth. No within-clone
  adaptation, mutation acquisition, or H/L interconversion is introduced.
- **Status:** Saved in design.proposed.md. The complete revision diff is
  design.omit-v.diff. No Python source was modified by this revision.

## Taxane extension evidence and recommendation

Reviewed 2026-11-16. **Status: adopted into the proposal after user acceptance
(SE-017); not yet implemented. Each drug has a distinct pharmacological response
mapping shared across all eight tumor populations.**

### SE-014 — Effective taxane action on existing cell-death processes

- **Clinical support:** Docetaxel activity in the ADT combination context:
  `MOD-E001`, references `PMID:26244877` and `PMID:29384722`; docetaxel in
  mCRPC: `MOD-E014`, `PMID:15470213`; cabazitaxel: `MOD-E015`,
  `PMID:20888992`. All cited edges are Moderate and
  `causal_status=causal-supported`. Representative numerical extractions
  `modalities:MOD-V001`, `modalities:MOD-V033`, and `modalities:MOD-V034`
  are Low and `abstract_only`; edge-level confidence must not be mistaken for
  direct quantitative tumor-killing evidence.
- **Target context:** The KB node `TARGET:TUBB` describes microtubules as the
  taxane target. `MOD-E117` assigns the target to cabazitaxel: Moderate,
  `causal_status=associative`, reference
  `WEB:jevtanacabazitaxelfdaprescribinginformationsp`, not independently
  re-verified per the KB reference record. The evidence table does not provide
  an extracted microtubule/cell-cycle kinetic mechanism.
- **Recommended abstraction:** Add distinct drug-specific promotory inputs to
  each existing intrinsic tumor death rule; preserve its JNJ engagement input.
  Introduce neither extra killing reactions nor tubulin/cell-cycle species.
  Initially share each taxane's response mapping across D/B, H/L and locations;
  this equality is a simplification, not a measured biological equivalence.
  AR bypass and low RIPTAC target availability do not define taxane resistance.
- **Limit:** Clinical endpoint effects support treatment activity, not a unique
  cellular death law, per-cell killing constant, or cross-drug potency ratio.
  Native additive death modulation combines inputs within one bounded sigmoid;
  that response surface and shared ceiling are assumptions, not demonstrated
  taxane/RIPTAC synergy. No duplicate drug-class action should be layered onto
  the same declared drug modulators.

### SE-015 — Cabazitaxel treatment history does not imply a universal potency order

- **Support:** `MOD-E015`, `PMID:20888992`, supports cabazitaxel activity in the
  post-docetaxel setting. `MOD-E016` and `E064`, `PMID:31566937`, support its
  comparison with another ARPI in the CARD treatment-history setting. All are
  Moderate and `causal_status=causal-supported`; representative CARD evidence
  rows `modalities:MOD-V036` and `modalities:MOD-V037` are Low, `abstract_only`.
- **Implication:** Keep two exposures and drug-specific response parameters.
  Do not infer that cabazitaxel is universally more potent, that every
  docetaxel-resistant cell remains cabazitaxel-sensitive, or that ARPI resistance
  is equivalent to taxane resistance. Do not use trial hazard ratios directly
  as relative PD potencies.
- **Fixed-clone scope:** Uniform taxane sensitivity across all existing clones
  cannot generate selection for taxane resistance. If that becomes necessary,
  represent pre-existing fixed drug-sensitivity differences independently of
  the AR-dependence and H/L identities; do not introduce within-clone adaptation.
  A new taxane-sensitivity axis is deferred to avoid unnecessary populations.

### SE-016 — Exposure and optional biology boundaries

- **Exposure context:** `modalities:MOD-V160` and `modalities:MOD-V161` record
  intermittent IV taxane regimens with prednisone; Moderate, `regulatory_label`.
  References `WEB:docetaxelinjectionhospirafdaprescribinginform` and
  `WEB:jevtanacabazitaxelfdaprescribinginformationsp` are not independently
  re-verified. Average normalized exposures are suitable only as an initial
  modeling approximation; cycle-level questions require time-varying exposure.
  No dose-to-exposure mapping, PK parameters, or clinical dose is adopted here.
- **Other candidate mechanisms:** `ME031`, `PMID:40860778`, Low,
  `causal_status=causal-supported`, links ECM mechanics to docetaxel resistance
  in a preclinical model. It does not justify an immediate full stromal module.
  Drug-efflux, taxane cross-resistance, and cell-cycle kinetics were not assessed
  at sufficient depth in the curated extractions to parameterize those modules.
  This is a KB coverage limitation, not evidence that these mechanisms are absent.
- **Readout caution:** Docetaxel-associated PSA flare is recorded by `END_E077`,
  Moderate, `causal_status=associative`, references `PMID:19676083`,
  `PMID:24725337`, and `PMID:26991851`. The current secretion/clearance model
  does not explicitly reproduce that observation; it matters if early PSA
  behavior becomes a calibration target. Do not introduce an uncalibrated flare
  mechanism solely to fit an assumed shape.
- **Verification:** Checked cited edge, evidence, node and reference IDs and
  reviewed their audit notes plus taxane-related open questions. The cited edges
  have no nonempty audit notes. Endpoint-surrogacy uncertainty remains; clinical
  survival effects do not establish a mechanistic tumor-kill parameter.

### SE-017 — Uniform population susceptibility adopted for both taxanes

- **Decision:** The user accepted separate pharmacological strengths for
  Docetaxel and Cabazitaxel, with each drug's response shared across D/B, H/L,
  and local/distant populations. No stronger-drug ordering is imposed. This
  equality is an accepted modeling assumption, not an empirical finding.
- **Proposed structure:** Add each taxane as a declared Promotes modulator on
  all eight existing tumor death rules and give each a normalized CavgPK input
  in tumor. Retain the existing RIPTAC engagement input on those rules. No
  biological species, killing reaction, or resistance axis is added.
- **Sharing requirement:** A common basal_loss coefficient does not share
  modulation parameters. Future implementation must enforce a single response
  mapping per taxane across all eight death rules, including modulation
  magnitude, activity/sign selection, exposure normalization, and the common
  death baseline/response ceiling. Copying initial values is insufficient if
  parameters can subsequently fit independently. No unsupported shared-gate
  or shared-modulator syntax is introduced into the design.
- **Scope:** Taxane sequencing, differential taxane susceptibility, resistance
  acquisition, cell-cycle dynamics, and explicit infusion kinetics are excluded.
  All populations retain fixed response functions. The native combined death
  response is bounded and is not presented as independently additive killing
  or a prediction of combination synergy.
- **Evidence:** SE-014 through SE-016 retain clinical support, its confidence
  grades, provenance and limits. No numerical efficacy parameter was adopted.
- **Status:** Saved in design.proposed.md with design.taxanes.diff against the
  preceding proposal. This is adoption of the taxane design component, not
  approval of the entire proposal or an implementation update.

## Immune involvement and checkpoint blockade

Reviewed 2026-11-16. **Status: SE-018 through SE-022 were exploratory discussion. Location-specific
immune pools and a representative PD-1/PD-L1 blockade were then adopted into the
proposal (SE-023); not yet implemented. Statements in SE-018 through SE-022 that
nothing has been adopted are superseded by SE-023.**

### SE-018 — Effector availability, recognition, and suppression are distinct

- **Context:** `IMM_E001`, references `PMID:35013615`, `PMID:35491356`, and
  `PMID:30321406`, is High and `causal_status=associative` for an immune-cold
  context in mCRPC. `immunology:IMM_V002` is High, `full_text_OA`. This is a
  population-level context, not evidence that every tumor lacks immune cells
  or that any one cold-state mechanism explains treatment failure.
- **Recognition:** `IMM_E049`, `PMID:41139148`, Moderate,
  `causal_status=associative`, links HLA class I expression and T-cell abundance.
  `IMM_E040`, `PMID:39652470`, Moderate, `causal_status=causal-supported`,
  supports AR/antigen-presentation coupling preclinically. The KB records
  conflicting human AR/HLA associations; it does not establish a universal
  AR-to-recognition mapping in patients.
- **Suppression:** `IMM_E069`, `PMID:39633050`, and `IMM_E071`,
  `PMID:34719426`, Moderate and `causal_status=causal-supported`, support
  macrophage-associated CD8 suppression. `IMM_E052`, `PMID:34255349`, is
  Moderate and associative for Treg/outcome relationships, not a fitted
  Treg-mediated killing-inhibition constant.
- **Minimal candidate representation:** One dynamic effective tumor-infiltrating
  cytotoxic effector pool and one dynamic lumped suppressive microenvironment
  state, plus fixed patient-level recognition competence and checkpoint-brake
  parameters. Lump recruitment, activation, and turnover without explicit DC,
  NK, B-cell, cytokine, or lymph-node compartments initially. Treat checkpoint
  inhibition as relief of a defined checkpoint-sensitive brake on immune
  activity; retain checkpoint-independent suppression. These are proposed
  abstractions, not empirically calibrated state definitions.
- **Boundary:** With absent effectors or absent recognition, checkpoint blockade
  should not create a direct tumor-killing effect. If immune activity promotes
  existing intrinsic tumor death, myeloid suppression and checkpoint relief
  must act on the immune stimulus upstream; they must not inadvertently suppress
  basal death, RIPTAC action, or taxane action. A common death-rule sigmoid would
  still impose a shared combined-response ceiling, which must be acknowledged.

### SE-019 — Clinical heterogeneity must remain possible

- **Unselected combinations:** `IMM_E018`, `PMID:35013615`, and `IMM_E020`,
  `PMID:40043230`, are High and `causal_status=causal-supported`, with sign zero
  denoting no detected OS benefit for the studied atezolizumab/enzalutamide and
  pembrolizumab/docetaxel combinations. Supporting full-text records
  `immunology:IMM_V004` and `immunology:IMM_V007` are High. These constrain
  combination expectations in their studied mCRPC contexts; they do not show
  that every individual lacks response or identify its unique mechanism.
- **Selected settings:** `IMM_E013`, references `PMID:40651931` and
  `PMID:38949888`, is High and `causal_status=associative` for dMMR/MSI-H and
  checkpoint response. The representative extraction
  `immunology:IMM_V048` is Moderate, `abstract_only`, and non-randomized.
  A fixed patient-level dMMR/MSI-H descriptor may support stratified scenarios;
  it must not guarantee response or be converted directly into a known
  quantitative antigen-recognition parameter. No mutation-acquisition mechanism
  is proposed.
- **Conflicts:** PD-L1 positivity is assay/compartment dependent; it is not
  a universal response switch. The KB separately records discordant evidence
  for TMB-high/MSS disease, limited checkpoint activity despite the immunogenic
  CDK12-loss tissue phenotype, and conflicting prognostic directions for CD8
  abundance. Retain these conflicts rather than interpreting all immune-rich
  tumors as treatment-sensitive.

### SE-020 — Existing therapies and anatomic context

- **ADT:** `IMM_E035` and `IMM_E036`, references `PMID:32173650`,
  `PMID:39269310`, and `PMID:42805760`, are High and associative for increased
  CD8 and Treg abundance after ADT. These are predominantly non-randomized
  localized/neoadjuvant observations; they do not establish that ADT uniformly
  sensitizes metastatic disease to checkpoint therapy or supply transferable
  immune recruitment kinetics.
- **AR activity in immune cells:** `IMM_E041`, `PMID:35322234`, Moderate,
  `causal_status=causal-supported`, supports AR effects on CD8 dysfunction,
  principally preclinically. Tumor AR_signal must not automatically stand in
  for AR signaling inside immune cells. Such coupling requires explicit review.
- **Myeloid support beyond suppression:** `IMM_E063`, `PMID:29950727`, Moderate,
  `causal_status=causal-supported`, supports MDSC-derived IL-23 activation of
  tumor AR signaling under androgen deprivation. This possible growth-support
  link is distinct from T-cell suppression and is deferred in the minimal
  candidate rather than introduced as unspecified constitutive AR drive.
- **Location:** `IMM_E072`, `PMID:34719426`, Moderate and associative, supports
  an immunosuppressed bone context. A single shared immune environment would
  be an initial simplification and could not explain site-specific immunity.
  Local/distant immune pools may be separated later without immediately splitting
  distant tumor into bone, liver, and nodal compartments. The KB lacks harmonized
  site-specific immune-density calibration.

### SE-021 — Preserve fixed tumor identities and uncertain RIPTAC interactions

- **Fixed-clone compatibility:** Immune recruitment, turnover, and inhibition
  can evolve while tumor D/B and H/L identities remain fixed. Initially use a
  common immune-susceptibility mapping across the eight tumor populations; this
  is a tractability assumption, not evidence that they have identical antigens.
  Do not infer immune recognition from AR dependence or RIPTAC target availability.
  Antigen-loss clones and adaptive changes in tumor checkpoint/recognition
  properties are not proposed at this stage.
- **RIPTAC boundary:** `IMM_E091` and `IMM_E092` are Low,
  `causal_status=hypothesis`, references `PMID:35322234`, `PMID:31653272`,
  `PMID:37014264`, and `PMID:39652470` among their respective source sets.
  No RIPTAC-specific immune-cell data were retrieved. Do not translate BET
  inhibitor immune findings into an established JNJ-6143 immune effect, make
  direct RIPTAC killing require T cells, or assume immunogenic cell death or
  checkpoint synergy from RIPTAC/taxane-associated tumor loss.
- **Therapeutic scope:** Start with a representative PD-1/PD-L1-blockade
  mechanism. CTLA-4-containing therapy would require a separate mechanism review;
  it should not be treated as merely a different potency on the same brake.
- **Verification:** Checked cited edge/evidence/reference IDs, confidence and
  causal-status assignments, and audit notes. Reviewed immunology conflict and
  gap records, including non-randomized ADT data, AR/HLA discordance, site-density
  gaps, and absent RIPTAC immune-cell measurements. No numerical parameter,
  new biological state, or drug action has been adopted into the proposal.
### SE-022 — Shared versus location-specific immune environments

- **Status:** Discussion only; no immune mechanism has been adopted into the
  model proposal. The initially suggested shared effector and suppressive pools
  were a parsimony choice, not an evidence-backed equality of local and distant
  immune activity or susceptibility.
- **Site evidence:** `IMM_E072`, Moderate and associative, references
  `PMID:34719426`, `PMID:42578821`, and `PMID:30999388`, associates bone with
  an immune-cold context. `immunology:IMM_V100`, Moderate, full-text OA,
  `PMID:34719426`, describes human bone-metastasis T-cell exhaustion and
  macrophage states; its intervention evidence includes mouse experiments.
  `IMM_E076`, Low and associative, and `immunology:IMM_V075`, Low,
  abstract-only, `PMID:30999388`, support site-associated immune differences
  in a PTEN-related context (lower CD8 in bone, higher CD8 in nodes, higher
  Tregs in liver). These do not establish a universal organ ranking or a
  quantitative local-versus-distant immune multiplier.
- **Calibration gap:** The KB explicitly lacks harmonized per-site immune-cell
  densities for mCRPC bone, node, and liver lesions. A mixed distant compartment
  cannot be assigned bone-specific immunity as though all metastases were bone.
- **Candidate refinement:** Separate local and distant effector and suppressive
  pools, retaining shared functional forms and initially shared kinetic
  parameters. Allow site-specific initial conditions; additional site-specific
  recruitment or recognition parameters would require explicit selection and
  uncertainty analysis. This adds two dynamic states relative to pooling and
  does not require tumor phenotype transitions. No default direction or size
  of a site difference is established by these records.
- **Interpretation:** Shared mechanisms do not require shared state values.
  Equal per-cell immune death promotion is a further modeling assumption even
  with shared pools. Changes in immune conditions must act upstream of the
  immune contribution to existing death rules, preserving basal and drug
  effects. The original pooled network is a conceptual abstraction, not a new
  reaction specification.
- **Verification:** Cited edge and evidence IDs, reference assignments,
  confidence, causal status, access levels, edge audit notes, and the site-density
  gap were checked against the KB tables; cited edge audit notes were empty.

### SE-023 — Location-specific immune pools adopted into the proposal

- **Decision:** User-directed: adopt the immune structure with location-specific
  pools (SE-022's candidate refinement). The remaining details were inferred from
  existing design conventions; they are modeling choices, not evidence.
- **Adopted structure:** Four dynamic tumor-compartment states (local and distant
  CTL and suppressive pools). Burden-promoted recruitment (Sources) and first-order
  turnover, with kinetic aliases shared across locations. Fixed patient-level
  `recognition` and `checkpoint_brake`. A representative `PD1_blockade` (normalized
  CavgPK) acting through `Checkpoint_unblocked`. Location-specific
  `Immune_stimulus` algebraics promote the eight existing death rules.
- **Upstream action:** Suppression and checkpoint relief act only on the stimulus,
  so basal death, RIPTAC engagement, and taxane action are unaffected. With absent
  effectors or zero recognition, blockade has no effect. No killing reaction,
  tumor identity, or immunogenic cell death is added.
- **Conventions chosen without direct evidence:** Burden-promoted recruitment;
  suppressive pool normalized so 1 halves effector function (no separate
  half-saturation parameter); no saturation in the stimulus itself; immune pools
  held in the tumor compartment; one shared immune-to-death mapping across all
  populations and locations; CavgPK for PD1_blockade; initialization near each
  location's quasi-steady level unless a scenario is supplied.
- **Not adopted:** ADT coupling to immune pools (`IMM_E035`, `IMM_E036`); AR
  signaling in immune cells (`IMM_E041`); AR/HLA coupling (`IMM_E040`, conflicting
  human data); MDSC IL-23 support of tumor AR signaling (`IMM_E063`); any
  RIPTAC- or taxane-specific immune effect (`IMM_E091`, `IMM_E092`); dMMR/MSI-H or
  PD-L1 as numerical parameters; CTLA-4 mechanisms.
- **Unresolved:** Design open questions 12 through 16.
- **Verification:** Edge confidence, causal status, and reference keys for the
  immune edges cited in the design were rechecked against `kb_edges.csv`; audit
  notes are empty. `immunology:IMM_V...` evidence rows were not rechecked in this
  revision.
- **Status:** Saved in design.proposed.md; the complete revision diff against the
  preceding proposal is design.immune.diff. This is adoption of the immune design
  component, not approval of the proposal or an implementation update. No Python
  source was modified.

### SE-024 — Activity priors assigned from KB confidence

Partly superseded by SE-025 (clearance, unsupported primitives, drug structure, and a revised confidence mapping). The table and rule below record the original assignment.

- **Decision:** User-specified mapping from KB confidence to reaction activity
  priors: Low 0.7, Moderate 0.85, High 0.95. The KB supplies no probabilities; the
  mapping is a modeling choice and applies to new primitives from here on.
- **Rule applied:** The prior comes from the confidence of the edge that directly
  supports the reaction's existence. A causal-supported edge is preferred over an
  associative edge for the same process. A reaction with a prior uses
  `use_learned_structure=True`, so its gate starts at the prior and can be learned.
  A reaction without a directly supporting edge keeps `use_learned_structure=False`
  (forced gate, no prior).

| Reaction group | Prior | Edge (confidence, causal_status, context) | References | Notes |
|---|---:|---|---|---|
| D growth (4) | 0.95 | `E007` (High, causal-supported, human clinical) | PMID:24881730; PMID:22894553; PMID:21612468; PMID:23228172; PMID:29909987 | AR-dependent tumor depends on AR signaling output. Supports dependence, not a growth-rate law. |
| PSA production (8) | 0.85 | `END_E003` (Moderate, causal-supported, cell line in vitro) | PMID:12205037; PMID:29934670; PMID:25535892 | AR signaling output drives KLK3 secretion. Applied to B populations by the design's assumption. |
| Systemic androgen production (1) | 0.85 | `E001` (Moderate, causal-supported, human clinical) | PMID:27602344 | ADT suppresses serum testosterone; supports a suppressible production source. |
| Intratumoral androgen support (1) | 0.85 | `E012`, `E013` (Moderate, causal-supported, mouse in vivo) | `E012`: PMID:21807635, PMID:21612468; `E013`: PMID:21795608, PMID:18519708, PMID:21807635 | Abiraterone suppresses intratumoral androgen synthesis; synthesis activates AR signaling. |
| Dissemination (4) | 0.7 | `MET_E019` (Low, causal-supported, mouse in vivo) | PMID:27923835 | EMT plasticity drives hematogenous dissemination; single preclinical study, abstract-only. |

- **Judgment call (dissemination):** `MET_E005` (High, associative; PMID:29949494 and
  others) supports the emergence of radiographic metastasis in nmCRPC. It is not used
  because the design also allows pre-existing occult distant disease, so emergence
  does not isolate the local-to-distant transfer. Using it would give 0.95.
- **No prior (forced gate):** AR-bypass growth (4): no direct edge; the GR and AR-V7
  edges (`E038`, `E039`, `E030`, `E031`) describe specific mechanisms the design
  excludes. Intrinsic death (8) and Local_androgen turnover: structural, no edge.
  Androgen and PSA clearance: structural necessities; `END_E005` (Low, associative)
  is not used so that a learned gate cannot remove PSA clearance. Immune pool
  reactions (8): the KB has no burden-driven recruitment edge and no edge showing
  immune cells killing tumor cells.
- **Limit:** Declared modulators' activity and sign beliefs are set by the optimizer
  (0.975) and supersede design-level beliefs. KB confidence on drug effects (for
  example `MOD-E085`, Low; taxane survival edges, Moderate) therefore cannot be
  expressed through modulators. Expressing it would need additive drug classes,
  which accept an `active_prior`; not adopted.
- **Implementation requirement:** Reactions sharing a `fit_rate_par_name` group must
  share their gate so structure cannot diverge across populations. No shared-gate
  syntax is introduced.
- **Verification:** Edge confidence, causal status, reference keys and audit notes
  for the eight cited edges were checked against `kb_edges.csv`; no audit note is
  present. The design immune and prior reactions were counted in code: 18 reactions
  carry a prior and a learned gate.
- **Status:** Saved in design.proposed.md; diff in design.priors.diff. Not approval
  and not an implementation update.

### SE-025 — Revised activity-prior rules

Partly superseded by SE-026 (sinks now carry 0.95; death reactions are no longer forced). The assignment table below records the state before SE-026.

- **Decision (user), first round:** (1) Dissemination follows its Low edge. (2) All
  clearance reactions carry 0.95. (3) Drugs have assigned structure, with no
  learned structure. (4) Primitives without a strict KB entry get a default prior.
  (5) Unknown implementation requirements are listed in a separate section that
  must be reviewed explicitly before the design is accepted. These were first
  stated with Low 0.7, Moderate 0.85, High 0.95 and a default of 0.6.
- **Decision (user), second round:** The confidence mapping was changed across the
  board to High 0.95, Moderate 0.9, Low 0.85, and the default for primitives with
  no KB entry to 0.8. The 0.95 for clearance was stated separately and is
  unchanged. All values are user-specified, not KB-derived. Open questions were
  deliberately left unchanged.
- **Resulting assignment (41 reactions):**

| Prior | Reactions |
|---:|---|
| 0.95 | D growth (4); androgen clearance, PSA clearance, Local_androgen turnover (3) |
| 0.9 | PSA production (8) |
| 0.85 | Dissemination (4) |
| 0.8 | AR-bypass growth (4); CTL and suppressive recruitment and turnover (8) |
| forced gate, no prior | Systemic androgen production; intratumoral androgen support; eight death reactions (10) |

- **Supersedes SE-024:** The 0.85 priors on systemic androgen production and
  intratumoral androgen support are withdrawn. Both reactions carry drug
  modulators, and `E001` and `E012` describe drug effects; `E013` remains context
  only. The forced gates on clearance and on unsupported primitives are replaced by
  0.95 and 0.8 priors respectively. The SE-024 priors for PSA production (0.85) and
  dissemination (0.7) become 0.9 and 0.85 under the revised confidence mapping.
- **Interpretation calls:** "Clearance" is applied to first-order removal of
  non-cellular quantities (Androgen, PSA, Local_androgen). CTL and suppressive pool
  turnover is treated as cell-pool turnover and carries 0.8. The death reactions
  have no strict KB entry, which would give 0.8, but they carry drug modulators, so
  the drug rule takes precedence and they keep a forced gate. Dissemination follows
  its Low edge rather than a fixed 0.7, so it moves to 0.85 with the new mapping.
- **Limit:** Declared modulators' activity and sign remain learnable under the
  available design options, so "assigned structure" for drug modulators cannot be
  enforced by the design. This is Implementation Requirement 6 in the design, with
  the sharing requirements as items 1 to 5.
- **Verification:** Counted in code on the saved design: 31 reactions carry a prior
  and a learned gate (0.95: 7, 0.9: 8, 0.85: 4, 0.8: 12); the 10 forced-gate
  reactions are exactly those carrying drug modulators; Open Questions text is
  byte-identical to the preceding proposal. KB edge attributes are unchanged from
  SE-024.
- **Status:** Saved in design.proposed.md; diff in design.priors-revision.diff.
  Not approval and not an implementation update.

### SE-026 — Cell death and other sinks share the 0.95 prior

Partly superseded by SE-029 (cell death carries a drug effect and is assigned, not a 0.95 sink). The table below records the state before SE-029.

- **Decision (user):** The clearance category (0.95) is expanded to include cell
  death and every other sink in the ODE system. Otherwise the SE-025 assignment
  stands. Open questions were deliberately left unchanged. 0.95 is user-specified,
  not KB-derived.
- **Rule:** Every `Destroys` reaction is a sink and carries `active_prior=0.95` with
  a learned gate: Androgen and PSA clearance, Local_androgen turnover, the eight
  tumor-cell death reactions, and CTL and suppressive pool turnover (15 reactions).
- **Resulting assignment (41 reactions):**

| Prior | Reactions |
|---:|---|
| 0.95 | D growth (4; `E007`, High); all sinks (15) |
| 0.9 | PSA production (8; `END_E003`, Moderate) |
| 0.85 | Dissemination (4; `MET_E019`, Low) |
| 0.8 | AR-bypass growth (4); CTL and suppressive recruitment (4); no strict KB entry |
| forced gate, no prior | Systemic androgen production; intratumoral androgen support (2) |

- **Supersedes SE-025:** The eight death reactions (forced) and the four pool
  turnover reactions (0.8) move to 0.95. The drug-bearing forced-gate rule now
  covers only the two production reactions.
- **Interpretation calls:** Dissemination removes local cells but conserves cell
  number, so it is a transfer rather than a sink and keeps 0.85. The death reactions
  carry RIPTAC, taxane and immune modulators; with a learned gate, gate learning
  could in principle remove that action. All eight share the `basal_loss` group, so
  their gates must switch together. This is recorded in Implementation Requirement
  6. The two production reactions stay forced because they are sources that carry
  drug modulators, not sinks.
- **Verification:** Counted in code on the saved design: 39 reactions carry a prior
  and a learned gate (0.95: 19, 0.9: 8, 0.85: 4, 0.8: 8); the 2 forced-gate
  reactions are the drug-modulated production reactions; all 15 `Destroys` reactions
  carry 0.95; Open Questions text is byte-identical to the preceding proposal. KB
  edge attributes are unchanged from SE-024.
- **Status:** Saved in design.proposed.md; diff in design.sinks.diff. Not approval
  and not an implementation update.

### SE-027 — KB parameter search by open question

- **Decision (user):** Go through the open questions with subagents, search the KB
  for data that fix or bound parameters (bounds favored), rates and baseline
  values, and update the design accordingly.
- **Method:** Sixteen read-only subagent searches, one per open question, each
  following the KB's `AGENTS.md` rules and running its own ID and number checks.
  Every row cited in the design was then rechecked in code: 51 IDs resolve, 20
  PMIDs exist and attach to the rows cited with them, the stated confidence labels
  match, and the derived numbers recompute.
- **Adopted bounds (systemic Parameter Declarations):** `PSA_clearance_rate` 0.25 to
  0.47 /day, from two post-prostatectomy total-PSA half-lives (`END_EV047` 2.72 d,
  `END_EV048` 1.5 d; Low, abstract-only; k = ln2/t_half, rounded outward).
  `Androgen_clearance_rate` at least 0.07 /day, a derived inequality from
  `ar_dependence:EV121` (423.7 to 10.7 ng/dL by week 6; assumes a step cut in
  production). Both clearance reactions gained `fit_rate_par_name` aliases so the
  bounds can be declared. No parameter was fixed.
- **Recorded as reference ranges, not enforced:** net PSA growth (proxy for
  growth_D and growth_B), time to first metastasis, net PSA decline at full JNJ-6143
  engagement, immune turnover plausibility, regimen schedules, and baseline ranges
  for Androgen, PSA_tumor, the mCRPC B fraction, occult distant disease, immune
  ratios and the dMMR/MSI-H stratum. Each depends on a mapping assumption (net
  versus gross growth, patient-level prevalence versus cell fraction, normalized
  scales) that would make a hard bound over-claim. Any of them can be promoted to a
  bound on request.
- **Not in the KB (unbounded):** burden in cells or gigacell, D_detection,
  dissemination and dormancy-exit rates, per-cell PSA production, any PK, potency,
  Emax or normalization for the drugs, taxane per-cycle effect, immune recruitment
  rates, ADT immune fold-changes, D/B or H fractions for CSPC and nmCRPC,
  Androgen_scale, testosterone production and recovery kinetics, and nonmalignant
  PSA. This is recorded as Implementation Requirement 7 for the normalized scales.
- **Judgment calls:** Only two hard bounds are declared. The PSA clearance bound is
  tight and rests on two Low, abstract-only studies of post-prostatectomy men, so
  its applicability to metastatic disease is an assumption. The growth reference
  range is net PSA growth, which is not gross tumor growth.
- **KB data issues reported by the search subagents (not independently verified):**
  the `END_EV050` finding text (0.004 ng/mL per CTC) differs from its snippet
  (Kin 1.4 ng/mL/day in arbitrary units); the SEER-Medicare site categories in
  `MET_V067` sum to 100%, so 80.2% reads as a single-site category rather than
  any-bone, and the riptac note that calls 65 to 90% "metastatic burden" describes
  patient-level involvement; PMID:26244877 is abstract-only in `MOD-V001` but
  full text in `EV110` and `MET_V086`; `E013` is labelled mouse though its values
  are human tissue; `END_E003`, `END_E096` and `END_E026` are rated Moderate while
  their evidence rows are Low; HLD-0915 PSA50 counts carry inconsistent
  denominators (31 or 38) and a "31%" printed for 13/31 = 42%.
- **Open questions:** Each now carries a KB status line. The KB resolves none of
  them; it bounds or informs parts of questions 1, 2, 5, 6, 8, 9, 13 and 14 only.
- **Later changes:** SE-038 declared four bounds (adding the turnover bounds) and made several ranges soft constraints; SE-045 added convention bounds on `growth_capacity`. The "only two hard bounds" and "reference ranges, not enforced" statements above are superseded.
- **Status:** Saved in design.proposed.md; diff in design.params.diff. Not approval
  and not an implementation update.

### SE-028 — Drug objects: additive classes for ADT and abiraterone, DepletingDrugClass for taxanes

Partly superseded by SE-030 (additive class priors withdrawn, taxane rates untied, taxane KDs distinct and deferred). The table below records the state before SE-030.

- **Decision (user):** Option B for ADT and abiraterone (additive drug classes),
  with the reactions those classes target kept assigned, not learned. Use
  `DepletingDrugClass` for the taxanes.
- **Kernel behavior relied on** (`kernel/src/turin_kernel/core.py`): an additive
  class (`InhibitoryDrugClass`, `PromotoryDrugClass`) adds one modulation input,
  the potency-weighted sum of its drugs' exposures, to named reactions, with a fixed
  sign and a design-set `active_prior` and `sign_confidence`; the weight is learned
  per (reaction, class). `DepletingDrugClass` generates `Destroys(drug, target)`
  per drug, rejects `active_prior`, forces `use_learned_structure=False`, names its
  fitted rate `drug_class_rate_<target>` (one per target species), and is linear in
  exposure.

| Class | Target | Drug | Activity prior | Support |
|---|---|---|---:|---|
| InhibitoryDrugClass | systemic_androgen_production | ADT | 0.9 | `E001` (Moderate, causal-supported) |
| InhibitoryDrugClass | systemic_androgen_production | Abiraterone | 0.8 | none: no KB edge for a serum effect |
| InhibitoryDrugClass | intratumoral_androgen_support | Abiraterone | 0.9 | `E012` (Moderate, causal-supported, mouse) |
| DepletingDrugClass | each of the 8 tumor species | Docetaxel, Cabazitaxel | none (fixed structure) | clinical activity only (`MOD-E001`, `MOD-E014`, `MOD-E015`) |

- **Applied:** The `Promotes`/`Inhibits` drug modulators were removed from the
  systemic production, intratumoral support and eight death macros. The two
  targeted production reactions keep forced gates and no prior. The death
  reactions keep only the RIPTAC engagement and immune modulators.
- **Supersedes:** SE-017 (taxanes as declared `Promotes` modulators) and the
  "drug-modulated production reactions" wording in SE-025 and SE-026; those
  reactions are now "targeted by drug classes".
- **Consequences recorded in the design:** The eight `drug_class_rate_<target>`
  rates must be tied to one value (Implementation Requirement 1). Docetaxel and
  Cabazitaxel potency within a species is an assigned KD ratio, set to an equal
  placeholder because the KB has none (Requirement 8). The taxane effect is linear
  in exposure, with no saturation and no ceiling shared with RIPTAC or the immune
  stimulus. Requirement 6 was rewritten for the new split.
- **Judgment calls:** One single-drug class per drug and target, so magnitudes are
  fitted independently and no potency ordering is imposed between ADT and
  abiraterone. `sign_confidence` is left at its default 1.0 (assigned direction).
  The abiraterone systemic class takes the 0.8 default because no KB edge supports
  a serum androgen effect.
- **Verification:** Counted in code on the saved design: 41 reactions, 39 learned
  gates with priors and 2 forced gates (the two targeted production reactions,
  which carry no declared modulators); the eight death reactions carry only
  Engagement and immune modulators; no `Promotes('Docetaxel')`, `Inhibits('ADT')`
  or `Inhibits('Abiraterone')` remains; Open Questions are unchanged except one
  added sentence in question 11. No new KB numbers were introduced; `E001` and
  `E012` were verified earlier.
- **Status:** Saved in design.proposed.md; diff in design.drugclasses.diff. Not
  approval and not an implementation update.

### SE-029 — Reactions that carry a drug effect are assigned

- **Decision (user):** Drug reactions should not have learned structure; they
  should be assigned.
- **Rule applied:** Any reaction that carries a drug effect keeps
  `use_learned_structure=False` and no prior. That is the two production reactions
  targeted by the ADT and abiraterone classes (already assigned) and the eight
  tumor-cell death reactions, which carry the JNJ-6143 engagement modulator
  (`Engagement_H`, `Engagement_L`). The death reactions had been moved to a learned
  0.95 gate under SE-026; they are sinks but the drug rule takes precedence, as in
  SE-025.
- **Resulting assignment (41 reactions):**

| Prior | Reactions |
|---:|---|
| 0.95 | D growth (4); Androgen clearance, PSA clearance, Local_androgen turnover (3); CTL and suppressive turnover (4) |
| 0.9 | PSA production (8) |
| 0.85 | Dissemination (4) |
| 0.8 | AR-bypass growth (4); CTL and suppressive recruitment (4) |
| forced gate, no prior | Systemic androgen production; intratumoral androgen support; eight death reactions (10) |

- **Still learned, and why:** The additive ADT and abiraterone drug classes keep a
  learned activity with their KB priors (0.9, 0.8, 0.9), because no kernel object
  gives an additive class fixed structure. The `Engagement_H`, `Engagement_L` and
  immune-stimulus modulators on the death reactions keep optimizer-supplied
  priors. Both are recorded in Implementation Requirement 6. A
  `DepletingDrugClass` is the only kernel object with fixed structure.
- **Verification:** Counted in code on the saved design: 31 reactions carry a
  prior and a learned gate (0.95: 11, 0.9: 8, 0.85: 4, 0.8: 8); the 10
  forced-gate reactions are exactly the drug-effect reactions; all 7 remaining
  `Destroys` sinks carry 0.95; Open Questions are unchanged.
- **Later changes:** Partly superseded by SE-030: the additive classes no longer keep a learned activity with KB priors; all drug classes are assigned (active_prior=1.0, sign_confidence=1.0).
- **Status:** Saved in design.proposed.md; diff in design.assigned.diff. Not
  approval and not an implementation update.

### SE-030 — All drug classes assigned; taxane rates untied; JNJ-6143 unchanged

- **Decision (user):** (1) The taxane rates need not be tied, but the two taxanes
  should have distinct KDs; the values are left for later. (2) All drug classes
  should have assigned structure, not learned. (3) Do not modify JNJ-6143.
- **Applied:**

| Class | Target | Drug | active_prior | sign_confidence | Context |
|---|---|---|---:|---:|---|
| InhibitoryDrugClass | systemic_androgen_production | ADT | 1.0 | 1.0 | `E001` (Moderate, causal-supported), context only |
| InhibitoryDrugClass | systemic_androgen_production | Abiraterone | 1.0 | 1.0 | no KB edge for a serum effect |
| InhibitoryDrugClass | intratumoral_androgen_support | Abiraterone | 1.0 | 1.0 | `E012` (Moderate, causal-supported, mouse), context only |
| DepletingDrugClass | each of the 8 tumor species | Docetaxel, Cabazitaxel | fixed structure | n/a | distinct KDs, values deferred |

- **Supersedes SE-028:** The KB-derived class priors (0.9, 0.8, 0.9) are
  withdrawn in favor of assigned structure. SE-028's requirement to tie the eight
  `drug_class_rate_<target>` rates (Implementation Requirement 1) is withdrawn, so
  taxane susceptibility may differ by population as a fitting freedom. The equal-KD
  placeholder is replaced by a requirement for distinct KDs with deferred values
  (Requirement 8, unreviewed; the depleting classes are not executable until
  assigned).
- **Kernel limitation recorded (Requirement 6):** An additive class has no
  fixed-structure option. `active_prior=1.0` and `sign_confidence=1.0` are the
  nearest expression, but the kernel clips probabilities rather than freezing
  them, so the design cannot guarantee assignment. Freezing would need the
  optimizer's `hard_structure`, which the design must not set, or a kernel option.
  `DepletingDrugClass` is the only object with fixed structure, but it destroys a
  species and would change the mechanism for ADT and abiraterone.
- **JNJ-6143:** Unchanged. Checked in code that the engagement algebraics,
  `EC50_engagement`, `availability_ratio`, the JNJ-6143 Drug Classes row and the
  eight death macros are identical before and after.
- **Verification:** 41 reactions, 31 learned gates with priors and 10 forced
  gates, as before; Open Questions are unchanged except the question 11 status
  sentence.
- **Status:** Saved in design.proposed.md; diff in design.assigned-classes.diff.
  Not approval and not an implementation update.

### SE-031 — Regularization intent for the independent taxane rates

- **Decision (user):** Impose a regularization penalty on the independent fitted
  taxane rate parameters so that optimization incentivizes similar values.
- **Scope:** An objective-level component, outside the design. It is recorded as
  Implementation Requirement 9 (unreviewed) and as intent in the Taxane response
  assumption. Requirement 1 (tying the rates) stays withdrawn; the penalty
  replaces tying with a soft preference.
- **Kernel finding** (`kernel/src/turin_kernel/core.py`): regularizers are
  `LossCalculator` subclasses with access to the model, assembled in
  `Problem._DefineRegularizers` for training: `SolutionSmoothnessRegularizer`,
  `SolverEfficiencyRegularizer`, `StructuralDispersionRegularizer` and
  `StructuralPriorRegularizer`. `lambda_dispersion` weights the structural
  dispersion of gates and modulators, not rate values. No regularizer over rate
  parameters exists, so a new `LossCalculator` and its own weight are needed.
- **Not specified:** The form (for example variance or pairwise differences of
  log rates, since free positive parameters are fitted in log space), the weight,
  and where it is set. No such weight is among the externally supplied optimizer
  defaults, and the design must not choose optimizer settings.
- **Behavior to expect:** A zero weight leaves the eight rates independent; a
  very large weight approaches tying them. The KDs stay distinct and fixed either
  way.
- **Verification:** Counted in code on the saved design: 41 reactions, 31 learned
  gates and 10 forced gates, unchanged; Open Questions unchanged; the JNJ-6143
  lines are identical before and after.
- **Status:** Saved in design.proposed.md; diff in design.penalty.diff. Not
  approval and not an implementation update.

### SE-032 — Untreated death baseline: immune term accepted, shared bias

- **Decision (user):** Option A with the shared bias. The untreated death rate
  includes immune-mediated killing, and the eight death reactions share one
  modulation bias.
- **Kernel behavior relied on** (`kernel/src/turin_kernel/core.py`): a reaction's
  rate is its raw rate times a modulation of `sigmoid(bias + sum of weight x
  log1p(input))`, so `basal_loss` is the ceiling. The bias defaults to one per
  reaction (`modulation_bias(<reaction name>)`) and is shared only when the same
  `modulation_bias_name` is given; `Destroys` accepts it as a common
  reaction-rule option. Rates are shared only by `fit_rate_par_name`.
- **Applied:** `modulation_bias_name='death_bias'` on the eight death macros; the
  "intrinsic baseline" wording was corrected in the reaction paragraph and the
  RIPTAC response assumption; a Death baseline assumption and a
  non-identifiability sentence were added.
- **Alternatives not adopted:** (B) a baseline-relative immune term, which would
  make hot and cold tumors identical at baseline and needs a way to reference
  initial values the design lacks; (C) an explicit immune-kill reaction per
  species, which would add eight reactions with no KB support (default prior 0.8)
  and reverse the choice that immune activity promotes the existing death
  reaction.
- **Consequences:** Immune strength is confounded with the death bias in
  untreated data and is separated only by variation in the stimulus. The bias
  sharing is Implementation Requirement 10, which also records that the other
  alias groups that carry modulators (growth 8, PSA production 8, recruitment 4)
  keep per-reaction biases by default.
- **JNJ-6143:** The engagement algebraics, parameters, Drug Classes row and PK row
  are unchanged. The death macros changed only by the added bias name, which was
  requested; their modulator lists are identical.
- **Verification:** Counted in code on the saved design: 41 reactions, 31 learned
  and 10 forced gates, unchanged; all eight death macros carry the shared bias;
  Open Questions unchanged.
- **Correction (SE-044):** The shared bias alone does not make the untreated
  baseline a single quantity; the immune-stimulus weight must also be shared
  (Requirement 3).
- **Later changes:** The other alias groups no longer keep per-reaction biases: recruitment shares one bias per pool type (SE-033), and growth and PSA production share `growth_bias` and `PSA_bias` (SE-044).
- **Status:** Saved in design.proposed.md; diff in design.deathbias.diff. Not
  approval and not an implementation update.

### SE-033 — Immune recruitment driver (Q12): burden-promoted, shared bias

- **Decision (user):** Keep burden-promoted recruitment of the CTL and suppressive
  pools, with the recruitment modulation bias shared between the local and distant
  pools.
- **Kernel behavior relied on:** A recruitment reaction runs at its ceiling rate
  times `sigmoid(bias + weight x log1p(burden))`, so recruitment rises with
  burden but saturates, and a small weight approaches constant background
  recruitment. Biases are shared only through `modulation_bias_name`; weights are
  learned per reaction and the kernel has no way to share them.
- **Applied:** `modulation_bias_name` is `CTL_recruitment_bias` on both CTL
  recruitment macros and `Suppressive_recruitment_bias` on both suppressive
  recruitment macros. The Immune pool dynamics assumption now states the shape,
  and Implementation Requirements 4 and 10 were updated: the burden weight remains
  unshared (item 4), and the bias is now shared for death and recruitment (item
  10).
- **KB support:** None for a burden dependence. No immune edge touches a burden or
  volume node. The KB ties infiltration to antigen features cross-sectionally and
  associatively (`IMM_E049`, `IMM_V058`, `IMM_V043`). The recruitment reactions
  keep the default 0.8 prior (no strict KB entry).
- **Alternatives not adopted:** (B) constant background recruitment, which makes
  no burden claim but cannot capture one (it is the limit of the adopted form as
  the weight goes to zero); (C) recruitment tied to `recognition`, which would
  count `recognition` twice, since it already scales the stimulus, on weak
  evidence.
- **JNJ-6143:** Unchanged; the engagement algebraics, parameters, Drug Classes and
  PK rows and the death macros are identical before and after.
- **Verification:** Counted in code on the saved design: 41 reactions, 31 learned
  and 10 forced gates, unchanged; the four recruitment macros carry their shared
  biases; Open Questions unchanged except the decision sentence on question 12.
- **Status:** Saved in design.proposed.md; diff in design.recruitbias.diff. Not
  approval and not an implementation update.

### SE-034 — Initial immune pool values (Q13): quasi-steady, no free values

- **Decision (user):** Option A. Keep the quasi-steady initialization; the pools
  have no free initial values; the KB ratios stay reference ranges for optional
  scenario multipliers.
- **Reasoning:** The stimulus is `CTL x recognition x brake / (1 + suppressive)`,
  so only the CTL-times-recognition product affects killing. Hot and cold
  variation can already be carried by the patient-level `recognition` and
  `checkpoint_brake`; free initial CTL values would add a dimension largely
  confounded with `recognition`.
- **Applied:** The Immune initialization assumption was rewritten (quasi-steady
  start, no free values, heterogeneity via `recognition` and the brake, the
  zero-distant-burden consequence, and the density caveat for the KB ratios). The
  location-specific pools assumption, the treatment-context row and the KB
  Parameter Support immune row were aligned, and question 13 carries a Decision
  line.
- **Consequence recorded:** At zero distant burden the distant pool starts at the
  basal recruitment level, below the local pool. That direction is opposite to the
  KB's distant-to-local suppressive ratio (3.2 to 18.7, `bone:BE138`,
  `microenvironment:EV029`), which is available only as a scenario multiplier.
  Using the KB ratios assumes the pools scale with density; the KB values are
  densities and the pools are absolute effective quantities.
- **Alternatives not adopted:** (B) free per-patient initial values, which add a
  confounded CTL dimension and start the pools away from equilibrium; (C)
  quasi-steady times a bounded per-pool multiplier, which keeps the confounded
  dimension.
- **JNJ-6143:** Unchanged; the engagement algebraics, parameters, Drug Classes and
  PK rows and the death macros are identical before and after.
- **Verification:** Counted in code on the saved design: 41 reactions, 31 learned
  and 10 forced gates, unchanged; Open Questions unchanged except the decision
  sentence on question 13.
- **Status:** Saved in design.proposed.md; diff in design.q13.diff. Not approval
  and not an implementation update.

### SE-035 — Setting recognition and checkpoint_brake (Q14): independent, calibrated per stratum

- **Decision (user):** Option C. Sample `recognition` and `checkpoint_brake`
  independently per virtual patient, with the per-stratum sampling distributions
  shaped downstream to the KB stratum targets.
- **Scope:** The design assigns no descriptor-to-parameter mapping. The
  calibration itself is an objective-level component outside the design, recorded
  as Implementation Requirement 11 (unreviewed). It needs a supplied dMMR/MSI-H
  stratum descriptor in the virtual population, which the design does not define.
- **Targets recorded** (all from `kb_evidence.csv`; the stratum figures were
  rechecked against their rows): dMMR/MSI-H prevalence 0.028 to 0.032
  (`IMM_V049`, `IMM_V051`, `IMM_V052`); ORR 46%, 95% CI 35 to 58%, n=84 evaluable
  in dMMR mCRPC (`IMM_V048`); ORR 5% (PD-L1-positive) and 3% (PD-L1-negative) for
  pembrolizumab alone, n=258 (`IMM_V016`); overall-survival HR 1.12 (0.91 to 1.37,
  `IMM_V004`, High) and pooled 0.99 (0.87 to 1.12, n=2060, `IMM_V012`) in
  unselected disease.
- **Limits recorded:** The targets constrain only the product of the immune
  factors, so recognition, the brake, the CTL scale and the death-promotion
  strength stay partly confounded. A correlation between the two parameters is
  allowed but unspecified; PD-L1 tracks T-cell inflammation (phi 0.63, `IMM_E003`,
  Moderate, associative), which hints at one but is not a mapping. The KB records
  discordance for PD-L1, TMB-high without MSI, and CDK12 loss.
- **Alternatives not adopted:** (A) independent sampling with the stratum data
  used only as validation, which is the same structure without built-in
  calibration; (B) tying `recognition` to dMMR/MSI-H, whose numeric mapping would
  be assumed, when over half of dMMR patients do not respond.
- **JNJ-6143:** Unchanged; the engagement algebraics, parameters, Drug Classes and
  PK rows and the death macros are identical before and after.
- **Verification:** Counted in code on the saved design: 41 reactions, 31 learned
  and 10 forced gates, unchanged; Open Questions unchanged except the decision
  sentence on question 14.
- **Status:** Saved in design.proposed.md; diff in design.q14.diff. Not approval
  and not an implementation update.

### SE-036 — Checkpoint brake and suppression (Q15): independent factors

- **Decision (user):** Option A. The checkpoint-sensitive brake and the suppressive
  pool stay independent factors.
- **Reasoning:** The KB has no PD-L1 measurement on myeloid cells in prostate
  tumors and nothing that apportions effector restraint between the checkpoint axis
  and other suppression. What exists points to the effector pool: PD-L1 tracks
  T-cell inflammation (phi 0.63, `IMM_E003`, Moderate, associative) and ADT raises
  PD-L1 in localized disease (`IMM_E038`, Moderate, associative). The allowed
  patient-level correlation between `recognition` and `checkpoint_brake`
  (SE-035) carries that hint without added dynamics.
- **Applied:** The Checkpoint blockade assumption states the independence and its
  basis; question 15 carries a Decision line. No equation or parameter changed.
- **Alternatives not adopted:** (B) scaling the brake by the suppressive state,
  which has no KB support and adds a coupling; (C) scaling the brake by effector
  level as adaptive PD-L1 upregulation, which is the data-hinted option but rests
  on associative evidence and makes the blockade effect depend on the CTL pool. C
  is the preferred next step if calibration needs adaptive behavior.
- **JNJ-6143:** Unchanged.
- **Verification:** Counted in code on the saved design: 41 reactions, 31 learned
  and 10 forced gates, unchanged; Open Questions unchanged except the decision
  sentence on question 15.
- **Status:** Saved in design.proposed.md; diff in design.q15.diff. Not approval
  and not an implementation update.

### SE-037 — ADT coupling to the immune pools (Q16): uncoupled, correlational constraints

- **Decision (user):** Option A, with a note to use available correlational data as
  constraints during optimization. ADT stays uncoupled from the immune pools;
  immune-cell AR signaling and MDSC IL-23 support of tumor AR signaling stay
  excluded.
- **Scope:** The constraints are an optimization-level component outside the
  design; they are recorded as Implementation Requirement 12 (unreviewed) and in the
  Excluded immune couplings assumption. The form, weights and scoring are not
  specified.
- **Correlational data named** (all associative; ADT data are non-randomized,
  localized disease): ADT with more CD8 (`IMM_E035`, High) and Treg (`IMM_E036`,
  High), higher PD-L1 (`IMM_E038`, Moderate) and MHC class I (`IMM_E039`,
  Moderate), a time-dependent TAM direction (`IMM_E037`, Moderate, sign NA; the KB
  note says to model it as time-varying); changes within 4 to 14 d (`IMM_V078`) and
  a biphasic course at 3 to 5 and 6 or more months (`IMM_V080`); PD-L1 tracking
  T-cell inflammation (phi 0.63, `IMM_E003`) for the `recognition` and
  `checkpoint_brake` correlation; HLA class I tracking T-cell abundance
  (`IMM_E049`).
- **Behavior to expect:** With no direct coupling, any ADT-associated immune change
  must arise through burden-dependent recruitment as ADT shrinks the tumor. If the
  constraints cannot be satisfied that way, the dynamic option for question 16
  (ADT-driven early CTL and later suppressive recruitment, with a delay state)
  should be revisited. Under the drug-effect rule, that option would force the
  gates of the recruitment reactions it modulates.
- **Alternatives not adopted:** (B) a one-time scenario multiplier at ADT entry,
  which would be unbounded because the KB gives no magnitude and conflicts with the
  quasi-steady initialization (SE-034); (C) dynamic biphasic coupling, which needs a
  delay state and rates the KB does not support.
- **JNJ-6143:** Unchanged.
- **Verification:** Counted in code on the saved design: 41 reactions, 31 learned
  and 10 forced gates, unchanged; Open Questions unchanged except the decision
  sentence on question 16. The cited edge and evidence confidence labels were
  rechecked against the KB.
- **Status:** Saved in design.proposed.md; diff in design.q16.diff. Not approval
  and not an implementation update.

### SE-038 — Reference ranges: declared bounds, soft constraints, reference only

- **Decision (user):** Use the proposed grouping. Declared bounds only for
  quantities where a bound is the only available regularizer; KB data targets
  become soft optimization constraints; the rest stay reference only.
- **Declared (wide):** `CTL_turnover` and `Suppressive_turnover`, 0.005 to 0.25 /day
  (1/182.6 d to 1/4 d, rounded outward from `immunology:IMM_V080` and
  `immunology:IMM_V078`). They are observation times, not time constants, from
  localized neoadjuvant ADT, and are declared because bounding turnover is the only
  available regularizer for the unidentifiable recruitment-turnover pair. Four
  bounds are now declared in total, with `Androgen_clearance_rate` and
  `PSA_clearance_rate` (SE-027).
- **Soft constraints (Implementation Requirement 13, unreviewed):** the
  virtual-population distribution of net PSA growth (not a per-patient bound, since
  fast growers would be excluded and net growth is not gross growth); time to first
  metastasis by setting; net PSA decline of at least 0.0187 /day at full JNJ-6143
  engagement; the mean B fraction in CRPC contexts; and the untreated Androgen
  equilibrium and treated-to-untreated ratio. Form, weights and scoring are not
  specified.
- **Reference only:** PSA readout targets, regimen schedules, occult distant disease,
  and the immune scenario multipliers. The dMMR/MSI-H targets are covered by
  Requirement 11.
- **Applied:** Two rows in the tumor Parameter Declarations; the KB Parameter
  Support intro, table headings and first cells relabeled; the "prefer bounds"
  principle updated; one phrase in the question 12 status updated.
- **JNJ-6143:** Unchanged.
- **Verification:** Counted in code on the saved design: 41 reactions, 31 learned
  and 10 forced gates, unchanged; four declared bound rows; Open Questions
  unchanged except one phrase in question 12's status.
- **Later changes:** The PSA readout targets listed here as reference only became soft constraints on `PSA_tumor` (SE-041 Requirement 18(b), applied in SE-042).
- **Status:** Saved in design.proposed.md; diff in design.softconstraints.diff. Not
  approval and not an implementation update.

### SE-039 — Burden scale: D_detection = 1 gigacell by convention (Gap 1)

- **Decision (user):** Option A with D_detection = 1 gigacell, noting that this
  should be explored further through sensitivity analysis.
- **Reasoning:** The absolute scale of burden is not identifiable from the KB. PSA
  is `PSA_production x burden / clearance`; the KB has no cells-or-volume-to-detection
  mapping, no per-cell PSA production and no detection limit in cells
  (`endpoints:END_EV050` is in arbitrary units). `PSA_production`, growth,
  dissemination, the initial burdens and `D_detection` therefore compensate for one
  another, and the time-to-metastasis targets constrain only their combination.
  Fixing `D_detection` pins the scale and makes the pre-ADT handoff well defined.
- **Applied:** `D_detection = 1 gigacell` in the units paragraph and the Modeled
  distant-detection crossing readout; the KB Parameter Support not-in-the-KB list
  notes the convention; question 9 carries a Decision line; Implementation
  Requirement 14 (unreviewed) records the convention, the sensitivity analysis, and
  that the initial burden distributions are unspecified.
- **Not decided:** The initial local and distant burden distributions, in multiples
  of `D_detection`. The default scenario is a positive local burden with distant
  burden below `D_detection`; the KB offers nothing on its size, and it is
  confounded with dissemination and `PSA_production`.
- **Alternatives not adopted:** (B) fixing `PSA_production` per gigacell and fitting
  `D_detection`, which is mathematically equivalent but pins the scale on the PSA
  side; (C) leaving the scale free, which makes the handoff depend on a fitted
  quantity.
- **JNJ-6143:** Unchanged.
- **Verification:** Counted in code on the saved design: 41 reactions, 31 learned
  and 10 forced gates, unchanged; Open Questions unchanged except the decision
  sentence on question 9.
- **Later changes:** The initial burden distributions listed as not decided were settled structurally by SE-045: every population starts positive, with distant burden a seed below `D_detection`.
- **Status:** Saved in design.proposed.md; diff in design.ddetection.diff. Not
  approval and not an implementation update.

### SE-040 — Survival: learned hazard mapping over burden and net regrowth (HANDOFF gap 1)

- **Decision (user):** Survival is required as a design output. Option C, a learned
  readout mapping, with `Total_burden`, `Distant_burden` and a net-regrowth-rate
  readout as inputs.
- **Evidence (all associative; none maps model burden or PSA to a hazard
  magnitude):**
  - Net regrowth: `END_E022` (Moderate; PMID:18838440, PMID:21106727) gives r = -0.72
    between log g and survival, n=112; `endpoints:END_EV054` (Moderate, full text)
    gives mortality hazard 5.14 (3.10-8.52, interval type not stated) for
    above-median log g. `END_E021` (Moderate) gives HR 19.6 (12.5-30.9) for prostate
    cancer-specific mortality with PSADT under 3 months, n=8,669 after surgery or
    radiation (`endpoints:END_EV136`, PMID:15535442, abstract-only).
  - Conflict, retained: `END_E023` (Low) records that the decline constant d did
    not correlate with survival, while ARASENS and ARANOTE joint models link faster
    PSA decline to lower mortality (HR 0.71 to 0.75 per doubling). The decline-side
    direction is contested.
  - Distant disease: `END_E032` (Moderate; PMID:31980408) gives HR of death 4.12
    (95% CI 2.60-6.54) for metastasis versus none at a 6-month landmark, n=1,207,
    nmCRPC (`endpoints:END_EV044`, Moderate, abstract-only); `MET_E006` (Low) carries
    the same value. Extent and site: `MET_E051` (Moderate; high-volume mHSPC on
    ADT alone, median OS 32.2 months = 980 d), `MET_E045` (High; liver, 10.0 months
    = 304 d), `MET_E044` (High; visceral, 16 months). These are categorical
    stratifiers, not gigacell burdens.
  - Not in the KB: any mapping from burden, regrowth rate or PSA to a death hazard,
    hazard magnitudes at the model's scale, and background (non-cancer) mortality.
    A search of nodes, edges and evidence found no competing or all-cause mortality
    entry.
- **Reasoning:**
  - A learned mapping fits because the KB supports direction but not magnitude. A
    sign-constrained, bounded score takes its magnitude from soft constraints
    (Requirement 16), not from a KB value.
  - The inputs are burden and its growth rate, the quantities the prognostic
    findings track. PSA is not an input (SE-004; surrogacy conflict `END_E016`).
  - The mapping is pointwise in time (checked in the kernel code), so net regrowth
    and the integration into survival are explicit readouts. The kernel passes the
    named trajectory channels to the mapping, including channels appended by an
    earlier transform.
  - An explicit burden gate is required. Checked by running the kernel's
    `TrainedTransform` at zero burden and zero growth: the score was 0.47, 0.51 and
    0.51 of its range for three initializations, and 0.46, 0.49 and 0.50 with a
    net regrowth of -0.05 /day. Without a gate, a patient with a cleared tumor
    would carry about half the maximum hazard. The gate is
    `Total_burden / (Total_burden + D_detection)`, tied to the existing convention
    (SE-039) rather than a new burden scale.
  - The structure matches the sibling draft `pc-disease-progression`: a background
    hazard plus a burden-gated bounded learned score. The gate scale, the cap and
    the background level differ, as stated in Requirement 15.
- **Correction recorded:** An earlier discussion in this review proposed dropping
  the explicit gate because the learned score is already bounded and saturating.
  The zero-input check above shows the gate is needed, so the gate was kept.
- **Applied:** Explicit readouts for net regrowth rate, death hazard, survival
  probability, modeled death time and modeled metastasis-free survival time; one
  learned mapping, `Cancer_hazard_score`; a KB Parameter Support table of survival
  and hazard targets; the modeled-MFS wording in the time-to-metastasis targets and
  Requirement 13(b); an evidence-table row; a principle and a stage-handoff
  bullet; question 17 with a Decision line; Implementation Requirements 15 to 17
  (unreviewed).
- **Not decided:** The values of `y_max`, `h_bg` and `w_g`; which stratum or line
  of therapy the level targets apply to; the observation horizon and censoring
  rules; whether the learned weights get declared bounds; cause-specific survival
  as a reported output.
- **Alternatives not adopted:** (A) no mortality, because survival is required and
  it left the MFS targets applied to the crossing time alone; (B) a fixed explicit
  hazard, because absolute survival and the survival gap between treatment arms
  would be set by constants with no KB basis; PSA-based inputs, for the reasons in
  SE-004; a learned mapping without the gate, for the reason above.
- **JNJ-6143:** Unchanged.
- **Verification:** In code against the KB tables: 21 cited edges and the cited
  evidence rows exist; every cited PMID is in `kb_references.csv`; confidence,
  causal status, quoted values, sample sizes and reference pairings match their
  rows; none of the cited edges has a nonempty audit note; the four derived
  constant-hazard values (ln2 divided by 304, 980, 922 and 344 d) were recomputed.
  A diff of the saved design against its baseline shows no change inside the
  Compartments sections, so reactions, gates and parameter declarations are
  unchanged by construction (not recounted).
- **Status:** Saved in design.proposed.md; diff in design.survival.diff. Not
  approval and not an implementation update.

### SE-041 — Clinical endpoint classifiers: PSA response, PSA progression, biochemical castration resistance (HANDOFF gap 2)

- **Decision (user):** (1) Define PSA response (time to PSA30, PSA50 and PSA90, and
  nadir at landmarks) in addition to the endpoints listed in the handoff. (2) Define
  PSA progression under both the PCWG4 and the PCWG3-as-applied rules, reported
  side by side. (3) Define a modeled biochemical castration-resistance time with a
  configurable castrate threshold; CSPC and CRPC labels stay supplied descriptors.
  (4) Define the rules as published, keeping their absolute thresholds, and record
  that those thresholds need the PSA scale anchored, which depends on the
  nonmalignant PSA decision (Requirement 18; question 6).
- **Evidence:**
  - PSA progression: `endpoints:END_EV001` (Moderate, full text; PMID:41744290) gives
    the PCWG4 rule, any rise from baseline or nadir confirmed by a second rise at
    least 21 d later with a minimum absolute rise of 0.2 ng/mL, with the PCWG2 and
    PCWG3 criteria retained and both reported. The endpoint catalogue row for PSA
    progression (Moderate; `END_E009`, `END_E008`) gives PCWG3 as applied, at least
    25% and at least 2 ng/mL above nadir.
  - PSA response: `END_E013` (Moderate, associative) and the catalogue row give a
    confirmed decline of at least 30, 50 or 90% from a baseline of at least 1.0
    ug/L. PCWG4 landmarks are 3, 6 and 12 months (`endpoints:END_EV003`, Moderate,
    full text); nadir thresholds are below 0.2 and below 0.02 ug/L (catalogue row).
  - Castration resistance: `endpoints:END_EV012` (Moderate, full text) keeps at
    most 50 ng/dL = 1.73 nmol/L; `E003` (Moderate, associative) links castration
    resistance to that threshold. The KB records the conflict with the at most
    about 0.7 nmol/L consensus threshold and assay dependence, and that time to
    castration resistance on ADT alone has one source (CHAARTED).
  - Discordance and flare: `endpoints:END_EV005` and `END_E008` (Moderate,
    associative; 52.2% versus 27.5%) record PSA and imaging discordance under
    potent AR inhibition. PSA flare is 7.6 to 13.6% with docetaxel
    (`endpoints:END_EV093`, Moderate, abstract-only) and 8.3 to 30.6% with
    cabazitaxel (`endpoints:END_EV094`, Low, abstract-only).
  - KB limits: PCWG3 is available only as an abstract and its thresholds come from
    trial papers; the PSA-response confirmation interval is not stated, including
    for JNJ-6143; the extraction gives no relative size for the PCWG4 "any rise" and
    does not say which date is assigned. The Modalities track says PCWG4 was
    retrieved by title only, while the Endpoints rows relied on here are full
    text; the full-text rows are used.
- **Reasoning:**
  - The PSA and castration-resistance rules are published clinical criteria, which
    is the category the design's Explicit Readout Functions section holds. The
    kernel has no PSA, progression or castration-resistance class (only RECIST,
    best-overall-response, ORR and time-to-first-category calculators), so they
    are new transforms, as the sibling draft built them.
  - PSA response is added to the listed endpoints because JNJ-6143's public
    evidence is PSA50 and PSA90 at conference level.
  - The absolute thresholds make the classifiers scale-dependent. PSA_tumor is
    production times burden over clearance, the burden unit is a convention
    (SE-039) and `PSA_production` has no KB value, so the PSA scale is unidentified.
    Illustration, derived: with the KB nadir 0.28 ug/L (`endpoints:END_EV059`, Low,
    full text) and exponential regrowth at k = ln2 / 112.6 d from the nmCRPC median
    PSADT of 3.7 months (`endpoints:END_EV126`, Moderate, abstract-only), a 100-fold
    range in PSA scale moves the time to regrow by the PCWG4 minimum from 341 d to
    11 d (88 d at the KB scale), and by the PCWG3 rise from 696 d to 88 d (341 d).
    The settings are mixed on purpose to show sensitivity; the numbers are not
    predictions.
- **Applied:** Explicit readouts for PSA response time, PSA nadir at landmarks, PSA
  progression time under each rule and biochemical castration-resistance time; the
  paragraph below the readout table now states what stays downstream; an
  evidence-table row; the PSA readout-target row now names its role as the PSA scale
  anchor; question 6 points to the new dependency; question 18 with a Decision line;
  Implementation Requirement 18 (unreviewed).
- **Not decided:** The parameters in Requirement 18(c); the nonmalignant PSA
  convention (question 6, next); the promotion of the PSA targets to soft
  constraints, which waits on that convention; the default castrate threshold,
  set to 1.73 nmol/L with 0.69 nmol/L as the sensitivity.
- **Alternatives not adopted:** Relative-only variants, because the KB gives no
  relative magnitude for PCWG4 and the nadir landmarks have no relative form, and
  because progression endpoints must keep their clinical definitions; thresholds
  fitted in model PSA units, which hides the scale problem and lets the optimizer
  tune the classification; deferring the absolute classifiers, which leaves
  castration resistance and PSA progression undefined.
- **JNJ-6143:** Unchanged.
- **Verification:** In code against the KB tables: every cited edge, evidence row
  and PMID exists; confidence, access level, reference key and quoted values
  match their rows; the catalogue rows and the three open-question texts cited
  here are present; none of the cited edges has a nonempty audit note; the
  illustration was recomputed. A diff of the saved design against its baseline
  shows no change inside the Compartments sections; all tables have uniform
  column counts; requirements 1 to 18 and questions 1 to 18 are each present once.
- **Later changes:** RECIST categories and objective response were later approximated through a modeled target-lesion diameter and Turin's stock RECIST and ORR calculators (SE-055); rPFS, bone-scan and PSMA-PET criteria remain undefined.
- **Status:** Saved in design.proposed.md; diff in design.psa.diff. Not approval
  and not an implementation update. Update (SE-042): the nonmalignant PSA
  convention is decided (not represented), which settles the dependency recorded
  in Requirement 18(b).

### SE-042 — Nonmalignant PSA: not represented, PSA_tumor read as total PSA (HANDOFF gap 3)

- **Decision (user):** Option A. Nonmalignant PSA is not represented. `PSA_tumor` is
  read as total serum PSA in the PSA classifiers and the PSA targets. A readout-level
  offset gated by a supplied prostate-present descriptor is recorded as the
  extension path.
- **Evidence:**
  - Not in the KB: a search of nodes, edges, evidence and open questions for
    benign, BPH, nonmalignant, normal-prostate and gland terms found no benign-gland
    PSA level or production (the hits were serum DKK-1 in BPH controls and tissue
    studies). This is a gap, not evidence of absence.
  - `metastasis:MET_V001` (Moderate, abstract-only; PMID:10235151): PSA elevation of
    at least 0.2 ng/mL after radical prostatectomy in 15% of 1,997 men. It is the
    KB's only post-prostatectomy threshold and is not a measurement of benign PSA.
  - `endpoints:END_EV047` and `endpoints:END_EV048` (Low, abstract-only): the PSA
    clearance bounds come from post-prostatectomy half-lives, so from patients whose
    gland was removed.
  - `endpoints:END_EV063` (Moderate, abstract-only; PMID:38644146): undetectable PSA
    (below 0.2 ng/mL) at any time in 67% (darolutamide) versus 29% (placebo) in
    ARASENS, n=1,305. `endpoints:END_EV064` (Low, abstract-only; PMID:42702516):
    ultra-low PSA (below 0.02) within 3 months in mHSPC, n=323. Total PSA below these
    levels is common on ADT-based therapy in mHSPC, but the rows do not say whether
    the gland was in place, so no bound on benign PSA follows.
  - Sibling draft `pc-disease-progression`: one unconditional learned benign PSA
    source in a single PSA state, with a starting value its own notes call
    diagnostic, not published kinetics.
- **Reasoning:**
  - No option has KB support for a value, and Option A adds no unsupported number.
  - Checked numerically on a synthetic path (tumor PSA from 47 ug/L, decline 0.03
    /day, tumor nadir 0.028 ug/L, regrowth 0.00615 /day; illustrative, not KB
    values): adding a constant offset from 0 to 1.0 ug/L left the PCWG4
    minimum-rise time (461 d) and the PCWG3 time (816 d) unchanged, and the nadir
    below 0.2 ug/L was lost once the offset reached 0.2 ug/L. By algebra, PSA90 needs
    a tumor nadir of at most 0.1 x tumor baseline - 0.9 x offset, so an offset dilutes
    the decline fractions. Castration-resistance time rests on the unchanged
    progression rules; the deep-response criteria are what a benign offset changes.
  - Invariance holds only while the offset is constant. A benign contribution that
    fell under androgen deprivation would break it, and the KB does not address
    that.
  - The high PSA targets (8, 47 and 84 ug/L) are insensitive to a benign
    contribution that is small relative to them; the 0.28 ug/L nadir target is not.
  - A dynamic benign source (the sibling's approach) would change what `PSA_tumor`
    means, reaction gates are population-level while prostate status is per patient,
    and androgen dependence has no KB support.
- **Revision to SE-041:** Requirement 18(b) made the PSA targets wait on this
  decision. With Option A they apply now as soft constraints on `PSA_tumor` read as
  total PSA, with the nadir target flagged.
- **Applied:** The PSA_tumor species note, one systemic assumptions bullet and the
  readout-table note; the PSA readout-target row (soft constraint, nadir caveat,
  benign share absorbed into `PSA_production`); Requirement 18(b); Requirement 19
  (unreviewed); question 6 with a Decision line; the question 18 wording.
- **Not decided:** The value of an offset and the descriptor that would gate it;
  which patients in the intended comparisons have a prostate in place; whether the
  benign contribution falls under ADT.
- **Alternatives not adopted:** (B) an unconditional readout offset, which needs an
  unsupported value and puts a floor under patients with no gland; (C) an offset
  gated by a supplied prostate-present descriptor, kept as the extension path
  because it needs a descriptor and a value the KB does not give; (D) a dynamic
  benign source, for the reasons above.
- **JNJ-6143:** Unchanged.
- **Verification:** In code against the KB tables: the cited evidence rows exist and
  their grades, access levels, reference keys and quoted values match. The numeric
  check above was run. Inside the Compartments sections exactly two descriptive
  lines changed (the PSA_tumor species note and one assumptions bullet); the 44
  reaction, code and comment lines and the 58 other table rows are identical, so no
  reaction, gate or parameter changed. All tables have uniform column counts;
  requirements 1 to 19 and questions 1 to 18 are each present once.
- **Status:** Saved in design.proposed.md; diff in design.nmpsa.diff. Not approval
  and not an implementation update.

### SE-043 — Treatment-exposure timing: CavgPK kept, boundary rule, flare not represented (HANDOFF gap 4)

- **Decision (user):** (1) Keep interval-average `CavgPK` for the taxanes, with
  linearity recorded as the condition and the cycle count as a pipeline input.
  (2) Keep `CavgPK` for PD-1 blockade; every `CavgPK` drug that continues across a
  stage boundary is supplied again at the same exposure, a boundary is never a
  withdrawal, and effects after discontinuation are not represented. (3) Do not
  represent PSA flare; PSA calibration targets come from definitions that
  disregard early rises.
- **Evidence:**
  - Schedules: docetaxel 75 mg/m2 and cabazitaxel 20 mg/m2 every 3 weeks
    (`modalities:MOD-V160`, `MOD-V161`, Moderate, regulatory labels, not
    independently re-verified). No cycle count, taxane PK, per-cycle effect or
    delayed-death data were found in the KB.
  - PD-1: no antibody PK or receptor occupancy in the KB. Durable benefit in 5 of 11
    MSI-H patients treated with anti-PD-1/PD-L1 (`immunology:IMM_V052`, Moderate,
    abstract-only; PMID:30589920).
  - Flare: docetaxel 7.6 to 13.6%, up to 404% above baseline, lasting 2 to 3 weeks
    (up to 6 to 8), with no worse outcome (`endpoints:END_EV093`, Moderate,
    abstract-only); docetaxel 20.5% (`endpoints:END_EV090`, Low); cabazitaxel 8.3 to
    30.6% (`endpoints:END_EV094`, Low). No flare mechanism in the KB. PCWG2 treats
    for at least 12 weeks before acting on early PSA changes
    (`modalities:MOD-V151`, Moderate, abstract-only; PMID:18309951).
- **Reasoning:**
  - Kernel options: `CavgPK` (constant per stage, clears at each boundary),
    `AlgebraicPK` (dosed amounts with fitted transfer and elimination that carry
    across stages), `ODE` PK. The latter two add PK parameters the KB cannot
    constrain.
  - Taxane averaging, illustrative check (not KB values): eight 21-d cycles of a
    decaying pulse versus the same mean exposure, linear kill. One population with
    no competition gave the same end burden (0.032 versus 0.032); two logistically
    competing populations differed by 0.02% and 0.6%. Equivalence follows from the
    depleting reaction being linear in exposure and fails under a saturating
    response.
  - PD-1 boundaries: with `CavgPK`, a boundary inside continued treatment has no
    effect if exposure is supplied again, because the tumor and immune states
    carry across. The proposal made earlier in this review to forbid splitting a
    treatment interval was stronger than needed and was replaced by the
    reapplication rule, which generalizes the existing ADT rule to all `CavgPK`
    drugs.
  - PD-1 discontinuation: exposure falls to zero at once and the model has no
    immune memory, so only tumor already removed carries forward.
  - Flare: because the model cannot produce flare, the risk is fitting to
    flare-driven rises in clinical data, which definitions with an early-rise
    rule avoid.
- **Applied:** Notes on the Docetaxel, Cabazitaxel and PD1_blockade PK rows; the
  PK paragraph rewritten (averaging condition and check, cycle count as a pipeline
  input, discontinuation, the general reapplication rule replacing the ADT-only
  rule); Requirement 18(e) extended; Requirement 20 (unreviewed); question 11 notes
  the timing decision.
- **Not decided:** Cycle counts per comparison; an antibody elimination rate and an
  immune-memory mechanism, if post-discontinuation questions arise.
- **JNJ-6143:** Unchanged.
- **Verification:** In code against the KB tables: the six cited evidence rows
  exist and their grades, access levels, reference keys and quoted values match.
  The Compartments sections are unchanged; tables have uniform column counts;
  requirements 1 to 20 are each present once; the old ADT-only reapplication
  wording is gone.
- **Later changes:** The statement that a boundary inside continued treatment has no effect holds for the dynamics only. Stage-scoped readouts (the RECIST and ORR calculators, PSA baselines) reset at every stage boundary, so treatment intervals are now generally equivalent to stages (SE-064).
- **Status:** Saved in design.proposed.md; diff in design.pk.diff. Not approval and
  not an implementation update.

### SE-044 — Shared modulation biases for growth and PSA production (HANDOFF gap 5)

- **Decision (user):** The eight growth reactions share `growth_bias` and the eight
  PSA-production reactions share `PSA_bias`. Sharing the modulator weights is
  recorded as Requirement 21, a kernel limitation like Requirement 4. Requirement 10
  is marked decided, still to be reviewed.
- **Kernel behavior relied on** (`kernel/src/turin_kernel/core.py`): a reaction's
  rate is its rate parameter times `sigmoid(bias + weighted modulator inputs)`; the
  bias is a population-level fitted parameter, one per reaction unless a
  `modulation_bias_name` is shared.
- **Evidence:**
  - Growth: no KB basis for a growth difference between H and L populations. The
    only site-level signal is Ki-67, a median of 15% in the primary at autopsy versus
    20 to 50% in metastases (`metastasis:MET_V092` to `MET_V096`, Moderate, full
    text; PMID:40493417); it is a cycling fraction, not net growth (question 7).
  - PSA: AR-regulated secretion, `END_E003` (Moderate, causal-supported). A search
    found no per-cell PSA data for AR-low or AR-null cells in the KB.
- **Reasoning:** Separate biases let each population have its own untreated growth
  ceiling and per-cell PSA output, undoing the shared rate aliases. D versus B
  growth is already carried by `growth_D` and `growth_B` and the `AR_signal`
  modulator, location by the burden modulator; per-phenotype biases would be
  redundant with the rates. Total PSA is one observable summed over eight
  populations, so eight per-population output scales are not identifiable from it.
- **Correction to SE-032:** SE-032 said the shared death bias makes the untreated
  death baseline a single quantity across populations. That holds only if the
  immune-stimulus weight is also shared (Requirement 3), because the untreated
  immune input is nonzero and weights are learned per reaction. The reaction
  paragraph and the Death baseline assumption are corrected.
- **Applied:** `modulation_bias_name='growth_bias'` on the eight growth macros and
  `modulation_bias_name='PSA_bias'` on the eight PSA macros; the reaction paragraph
  and the Death baseline assumption; Requirement 10 updated; Requirement 21
  (unreviewed).
- **Alternatives not adopted:** per-reaction biases (the previous default);
  per-phenotype biases, redundant with the rate aliases; per-location growth biases,
  for which Ki-67 is not net growth and the distant compartment is unsplit.
- **JNJ-6143:** Unchanged; the death macros, engagement algebraics and its PK and
  drug-class rows are untouched.
- **Verification:** Counted in code on the saved design: 41 reaction macros, 31
  learned and 10 forced gates, unchanged; exactly 16 macros changed, and only by
  the added bias argument (8 growth with `growth_bias`, 8 PSA with `PSA_bias`); the
  death macros are untouched; requirements 1 to 21 are each present once; tables
  have uniform column counts. The cited Ki-67 rows and `END_E003` match the KB
  tables.
- **Status:** Saved in design.proposed.md; diff in design.bias.diff. Not approval and
  not an implementation update.

### SE-045 — Initial values and Gompertz capacity: keep Grows, every population starts positive (HANDOFF gap 6)

- **Decision (user):** Option A. Keep the kernel's Gompertz `Grows`. Every tumor
  population starts above zero at both locations, with distant burden an occult seed
  below `D_detection`.
- **Kernel behavior relied on** (`kernel/src/turin_kernel/core.py`):
  - `Grows` multiplies the rate by a Gompertz term `ln(K / min(Y, K))`, with
    `K = (1 + growth_capacity) x the population's baseline initial value`, clamped
    to at least 1e-12.
  - The baseline is the population default before any prior-stage results (code
    comment in `CreateNamespace`), so `K` is constant over time and is not reset at
    stage boundaries.
  - `growth_capacity` and the initial values are fitted per patient (registered
    parameters of `Population`); `growth_capacity` is initialized near exp(-3)
    with standard deviation 0.3 in log space, and can be fixed by a declaration.
  - There is no option for a capacity in absolute units.
- **Consequence checked numerically** with the kernel's formula: a zero-start
  population seeded to 0.5 gigacell had a growth term of exactly 0, so a population
  absent at baseline never grows, even after dissemination seeds it.
- **Evidence:** none for initial burden or capacity (question 1). Occult marrow DTC
  positivity 44.6% in localized disease (`metastasis:MET_V020`, Low,
  abstract-only), with a recorded conflict; it is per-patient detectability, not
  size. The KB's growth evidence is an exponential two-phase PSA model (`END_E022`,
  Moderate, associative); it does not decide between growth laws.
- **Reasoning and discussion:**
  - The user asked why distant burden cannot start at zero given dissemination: the
    capacity is a multiple of the starting value, so a zero start gives a zero
    capacity that seeding does not update.
  - The user asked whether `K` is fixed: both factors are fitted per patient, but
    `K` is constant during a simulation and always a multiple of the starting value.
    My earlier wording, "fixed", was imprecise.
  - Gompertz growth itself does not require parameterization by the initial value;
    that is a kernel choice. The confounding of the growth rate with the capacity in
    early growth (rate times ln(K / Y)) is inherent to Gompertz.
  - The two crowding mechanisms have different roles: Gompertz limits each
    population; burden inhibition makes populations at one location compete.
- **Bounds policy:** The option as presented included declared bounds on
  `growth_capacity`. Under the bounds policy (declared bounds only for physical
  constants or a sole regularizer), the required range is recorded as an
  Implementation Requirement instead, with a necessary condition derived from
  `D_detection` and the seed; numeric bounds await the user's review.
  Update (user): declare the bounds. The eight `growth_capacity` parameters are
  declared 0.01 to 1e6 in the tumor Parameter Declarations, as a convention outside
  the usual bounds policy and not from the KB. The low bound lets a population start
  near its ceiling; the high bound lets a 1e-4-gigacell seed reach 100 x
  `D_detection`. The kernel initialization near 0.05 must be raised for distant
  populations at implementation.
- **Applied:** The Pre_ADT_progression interpretation (positive starts everywhere,
  scenarios differ in seed size), the Baseline independence assumption (positive
  fractions), the Crowding assumption (Gompertz form, two roles, confounding), the
  immune initialization sentence (small seed instead of zero), the occult-disease
  reference row, question 1 with a Decision line, Requirement 14 pointing to
  Requirement 22, and Requirement 22 (unreviewed).
- **Alternatives not adopted:** (A′) Gompertz with an absolute capacity, which
  needs a kernel change; (B) exponential growth with burden inhibition only.
- **JNJ-6143:** Unchanged.
- **Verification:** In code on the saved design: reaction macros identical to the
  baseline; the zero-start wording is gone; requirements 1 to 22 are each present
  once; question 1 carries the Decision line; tables have uniform column counts;
  `MET_V020` matches the KB.
- **Status:** Saved in design.proposed.md; diff in design.init.diff. Not approval
  and not an implementation update.
- **Later changes:** SE-072 (2026-12-03) replaced Gompertz `Grows` with first-order
  growth and removed the `growth_capacity` bounds; positive starts are retained.



### SE-046 — Consistency audit (HANDOFF gap 7)

- **Method:** A subagent with no context from the review read the full design against
  SE-001 to SE-045 and reported stale or contradictory statements, broken
  cross-references, mismatched counts and macro-prose disagreements. It edited
  nothing. Ten of its quotes were spot-checked at the cited lines before any change.
- **Findings and fixes (all wording; no decision changed):**
  1. Clonal resistance allowed seeding an empty location; now states every
     population starts positive (SE-045).
  2. Dissemination allowed zero local burden; sentence removed.
  3. The bounds principle and provenance check said every declared bound comes from
     the KB. Per the user, the turnover bounds (sole regularizer, SE-038) and the
     `growth_capacity` bounds (convention, SE-045) are now named as exceptions to
     the rule; soft constraints cite Requirements 13, 16 and 18.
  4. "The same holds" in the reaction paragraph read as if the immune and
     recruitment weights need not be tied; sentence reordered.
  5. Question 14's KB status called the stratum data validation targets only; now
     calibration targets (Requirement 11), matching SE-035.
  6. The taxane evidence pointer cited superseded SE-017; now SE-014 to SE-016 plus
     SE-028, SE-030, SE-031 and SE-043.
  7. The Drug Classes paragraph kept uniform taxane susceptibility wording; now
     states per-species rates are fitted independently.
  8. The JNJ-6143 PSA-decline row was labeled both a soft constraint and a
     prior-predictive check; now a soft constraint.
  9. The requirements header said the proposal resolves none; now says none is
     reviewed, Requirement 1 is withdrawn and Requirement 10 is decided.
  10. KB Parameter Support intro now names calibration and validation targets.
  11. The survival principle cited Requirements 15 to 17 for soft constraints; now
      16, with 15 and 17 as conventions and mechanics.
  12. Question 13 said distant burden is zero; now a small seed.
  13. Requirement 13(d) applied the B envelope to CRPC; now mCRPC.
  14. "No parameter is fixed" now sets aside the readout conventions `D_detection`,
      `h_bg` and `w_g`.
  15. Requirement 10's "Where it arises" now includes the tumor aliases.
  16. IL-23 coupling is "excluded" throughout.
  17. Forward notes added to SE-027, SE-029, SE-032, SE-038 and SE-039.
- **Found consistent by the audit:** reaction counts (41 macros, 31 learned and 10
  forced gates) and their biases and aliases; drug classes; declared bounds;
  derived arithmetic; requirement and question cross-references; the PSA and
  survival chains; Decision lines and Proposed Status.
- **Not changed:** The milder question 1 wording ("a nonzero distant baseline in
  some patients"), labeled ambiguous by the audit, describes the KB and was left.
- **JNJ-6143:** Unchanged.
- **Status:** Saved in design.proposed.md; diff in design.audit.diff. Not approval and
  not an implementation update.


### SE-047 — Remaining open questions decided (HANDOFF gap 8)

- **Decision (user):** Record the recommended decisions on questions 2, 3, 4, 5, 7, 8,
  10 and 11. For questions 10 and 11, the KB's treatment-response outcomes are
  listed as constraints generally, rather than as calibration or validation
  targets.
- **Decisions:**
  - Q2: aggregate testosterone production and first-order clearance kept; the
    declared clearance bound and Requirement 13(e) carry the KB data; ADT
    initiation, recovery and withdrawal kinetics out of scope; `Androgen_scale`
    under Requirement 7.
  - Q3: JNJ-6143 stays potency-only (do-not-modify rule; the KB has no Emax data).
  - Q4: no BRD4 or delayed-death state; the 37-d median time to PSA50
    (`modalities:MOD-V141`, Low, press level) is an upper limit on any
    engagement-to-death lag for the median responder.
  - Q5: no direct JNJ-6143 effect on PSA transcription; a PSA fall under JNJ-6143
    reflects cell loss only. The KB evidence is hypothesis-level (`END_E097`,
    `END_E007`, Low).
  - Q7: distant disease stays unsplit and without dormancy; a split is warranted when
    a question needs a site-specific readout.
  - Q8: D/B fractions fitted per patient and strictly positive (SE-045), with the
    mCRPC envelope as a soft constraint (Requirement 13d).
  - Q10: `IC50_enzalutamide` unbounded, normalization under Requirement 7;
    all-sensitive abiraterone assumption kept (one mouse ratio, `E012`); prednisone
    background and ARPI/RIPTAC interactions not represented.
  - Q11: taxane response strengths not assigned; KDs deferred (Requirement 8);
    timing per SE-043.
- **Constraints change:** Requirement 13 gains item (f): treatment-response outcomes
  for enzalutamide, abiraterone, docetaxel and cabazitaxel (OS hazard ratios, PSA50
  rates, PSA-flare incidence) as constraints, with values to be selected and verified
  against the KB when the constraints are built. The treatment OS hazard-ratio row,
  the survival mapping rule and Requirement 16 now call the hazard ratios
  constraints. This supersedes the "validation targets only" wording in SE-040 and
  the earlier question 11 status.
- **Inconsistency resolved:** Question 10 had called the ARPI PSA50 rates calibration
  targets while no requirement listed them, and question 11 called the taxane
  outcomes validation targets; both are now constraints under Requirement 13(f).
- **JNJ-6143:** Unchanged.
- **Status:** Saved in design.proposed.md; diff in design.oq.diff. Not approval and
  not an implementation update.


### SE-048 — Modulator weights: per-reaction weights accepted (Requirements 2, 3, 4, 21)

- **Decision (user):** Option C. Accept Turin's per-reaction modulator weights;
  do not require sharing. Requirements 2, 3, 4 and 21 are marked reviewed with this
  outcome.
- **Kernel behavior relied on** (`kernel/src/turin_kernel/core.py`,
  `AdditiveModulationCalculator`): modulation is `sigmoid(bias + sum of weight x
  sign x normalized input)`, with the weights held in one matrix of one learned
  weight per reaction and input. Biases are decoded separately so reactions can
  share them by name; weights have no sharing mechanism. Weights, biases, gates and
  normalizer scales are population-level (shared across patients). All non-PK
  fitted rates, initial values, `growth_capacity` and explicit parameters are fitted
  per patient (`Population`).
- **Scale:** The four groups (engagement and immune weight on 8 death reactions
  each, recruitment burden weight on 4, growth `AR_signal` on 4 and burden on 8, PSA
  `AR_signal` on 8) carry 40 free weights where the design's shared-response intent
  needs 7.
- **Consequences accepted:**
  - Simulation: populations in a group can respond differently to the same input,
    so H versus L differs beyond availability, untreated death, growth ceilings and
    per-cell PSA can differ by population, and local and distant recruitment can
    differ at the same burden. The differences are identical in every patient.
  - Optimization: per-population weights are weakly identified from totals; fitted
    values can depend on initialization; the fit can explain resistance through
    weaker per-population responses instead of selection; predictions in new
    treatment contexts (for example JNJ-6143 by AR availability) depend partly on
    these weights.
- **Alternatives not adopted:** (A) a kernel option for name-based weight sharing,
  mirroring `modulation_bias_name`; (B) a soft similarity penalty on each group's
  weights, which would need a new regularizer like Requirement 9.
- **Applied:** The reaction-rule paragraph, the Effector susceptibility, Immune
  susceptibility, Death baseline and Non-identifiability assumptions, and
  Requirements 2, 3, 4 and 21 (rewritten and marked reviewed). The shared biases
  (SE-032, SE-033, SE-044) are unchanged.
- **JNJ-6143:** Unchanged; no macro, algebraic or parameter changed.
- **Status:** Saved in design.proposed.md; diff in design.weights.diff. Not approval
  and not an implementation update.


### SE-049 — Reaction gates: per-reaction gates accepted (Requirement 5)

- **Decision (user):** Option C. Accept Turin's per-reaction gates, with a post-fit
  rule: a rate-alias group's structure is interpreted only if its gates agree, and
  disagreement is flagged for review rather than read as biology.
- **Kernel behavior relied on** (`kernel/src/turin_kernel/core.py`,
  `_InitializeReactionGates`): one gate logit per reaction, initialized from its
  `active_prior`, population-level, with no name-based sharing (unlike rates and
  biases).
- **Consequences accepted:** Within a group such as the four `growth_D` reactions,
  the fit can remove a reaction for one population and keep it for another, a
  qualitative difference with no KB basis; data on totals cannot say which
  population's reaction carries the signal. The ten forced gates cannot diverge.
- **Alternatives not adopted:** (A) a kernel option for name-based gate sharing;
  (B) a soft penalty on each group's gates.
- **Applied:** The Structural control assumption and Requirement 5 (rewritten and
  marked reviewed).
- **JNJ-6143:** Unchanged.
- **Status:** Saved in design.proposed.md; diff in design.gates.diff. Not approval
  and not an implementation update.


### SE-050 — Drug-action structure: near-certain priors accepted (Requirement 6)

- **Decision (user):** Option A. Accept the kernel's near-certain priors as
  assignment in practice, with a post-fit sign check and the optimizer prior
  overrides left unset.
- **Kernel behavior relied on** (`kernel/src/turin_kernel/core.py`):
  - `AdditiveModulatingDrugClass` (base of `InhibitoryDrugClass`) returns no rules
    from `Expand()`; it contributes a sign-prior row to the target reactions'
    additive modulation. Its constructor takes only `active_prior` and
    `sign_confidence`; `Influences` clips both through `_ValidateProbability` to
    1 - 1e-6.
  - Modulator signs are learnable logits (`BaseModulationCalculator.sign_logits`,
    an `nn.Parameter`) initialized from the priors; magnitudes are per-reaction
    weights.
  - `use_learned_structure=False` forces a reaction's gate, not its modulator signs;
    `use_learned_modulation=False` masks only undeclared inputs.
  - `DepletingDrugClass` generates `Destroys(drug, target)` with
    `use_learned_structure=False`; the drug is a reactant, so structure is fixed.
  - `ApplyHyperparameterOverrides`: `active_reaction_prior` replaces every
    reaction's `active_prior`; `active_modulator_prior` and `modulator_sign_prior`
    replace declared modulators' priors.
- **Discussion:** The user asked what prevents fixed structure for ADT and
  abiraterone. Answer: they are modulator inputs, whose signs Turin always learns;
  the target reaction's forced gate does not fix modulator signs. The limitation is
  general to all modulators, including JNJ-6143 engagement, enzalutamide and PD-1
  blockade.
- **Conditions recorded:** (a) post-fit check that each drug class and declared
  modulator is active with its declared sign; (b) the three optimizer overrides stay
  unset in the fitting workflow.
- **Alternatives not adopted:** (B) a kernel option to freeze modulator signs; (C)
  the optimizer's `hard_structure`, which freezes all learned structure; re-expressing
  ADT as a depleting-style reaction, which would change the endocrine structure.
- **Applied:** Requirement 6 rewritten and marked reviewed.
- **JNJ-6143:** Unchanged.
- **Status:** Saved in design.proposed.md; diff in design.req6.diff. Not approval
  and not an implementation update.


### SE-051 — Normalization conventions adopted (Requirement 7)

- **Decision (user):** Record the recommended conventions and mark Requirement 7
  reviewed.
- **Conventions:**
  - Drug exposure 1 is the reference regimen's average or maintained exposure: label
    doses for enzalutamide, abiraterone, docetaxel and cabazitaxel
    (`modalities:MOD-V156`, `MOD-V157`, `MOD-V160`, `MOD-V161`, Moderate, regulatory
    labels, not independently re-verified); maintained castration for ADT; the 50 mg
    once-daily phase 1 RP2D for JNJ-6143 (`TRK59`, Low, conference level); the
    comparison's representative regimen for PD-1 blockade. Other doses scale
    exposure proportionally (an assumption; the KB has no PK).
  - `Androgen_scale` fixed at 1 nmol/L; `K_signal` fitted.
  - A suppressive pool of 1 halves effector function (existing).
  - No fixed CTL scale; absolute CTL values are not interpreted.
- **Kernel behavior relied on:** every modulator input passes through
  `Log1pNormalizer`, which learns a scale per input
  (`kernel/src/turin_kernel/core.py`), so a fixed unit on a quantity that enters
  only as a modulator input is absorbed by the fit.
- **Consequence:** `Androgen_scale` is now a fixed normalization convention, added to
  the design's "No parameter is fixed" exceptions. The potencies remain unbounded.
- **Applied:** `Androgen_scale` declaration (FixedValue 1); the two "No parameter is
  fixed" statements; the exposure convention in the PK paragraph; Requirement 7
  rewritten and marked reviewed.
- **JNJ-6143:** Its structure, algebraics and parameters are unchanged; only the
  meaning of its exposure unit is defined.
- **Later changes:** The RP2D was attributed to `TRK59`, which reports the 50 mg cohort but does not say RP2D; the source is `modalities:MOD-V130` (Low, web page). Corrected in SE-066.
- **Status:** Saved in design.proposed.md; diff in design.req7.diff. Not approval
  and not an implementation update.


### SE-052 — Taxane KDs: distinct, value set later (Requirement 8)

- **Decision (user):** Option B, distinct KDs kept. The value is set at
  implementation, with a sensitivity analysis over a ratio of 0.5 to 2.
- **Kernel behavior relied on** (`DepletingDrugClass`, `kernel/src/turin_kernel/core.py`):
  `Expand()` generates one `Destroys(drug, target)` per drug with the hard-coded
  `fit_rate_par_name` `drug_class_rate_<target>`, scaled by
  `(1/KD) / max(1/KD)`. Only the KD ratio matters, it is a fixed constant, and
  separate classes per drug would share the rate.
- **Meaning:** Under the exposure convention (SE-051), the ratio is the assumed
  docetaxel-to-cabazitaxel kill at label doses, identical in every patient and
  population. The KB has no basis for it; its OS hazard ratios (docetaxel 0.76,
  `MOD-E014`; cabazitaxel 0.70, `MOD-E015`) come from different settings and are not
  used to infer relative potency.
- **Alternatives not adopted:** (A) equal KDs, which would withdraw the user's
  distinct-KD rule; (C) a kernel change giving each drug its own fitted rate.
- **Applied:** Requirement 8 rewritten and marked reviewed.
- **JNJ-6143:** Unchanged.
- **Status:** Saved in design.proposed.md; diff in design.req8.diff. Not approval
  and not an implementation update.


### SE-053 — Taxane rate similarity penalty: problem-level loss calculator (Requirement 9)

- **Decision (user):** Option A. Keep the similarity penalty, implemented as a
  problem-level loss calculator on the spread of the eight log taxane rates within
  each patient; form and weight set at implementation, with a sensitivity analysis
  over the weight.
- **Kernel behavior relied on** (`kernel/src/turin_kernel/core.py`):
  `_DefineRegularizers` builds `SolutionSmoothnessRegularizer`,
  `SolverEfficiencyRegularizer`, `StructuralDispersionRegularizer` and
  `StructuralPriorRegularizer`; none acts on rate values, and the method belongs to
  the problem, so a problem can add a loss calculator. Non-PK fitted rates are per
  patient, so each patient has eight taxane rates. `DepletingDrugClass` hard-codes
  `drug_class_rate_<target>`, so the rates cannot be tied by alias; this matches the
  withdrawal of tying (Requirement 1).
- **Reasoning:** The data mostly constrain totals, so eight free taxane rates per
  patient are weakly identified; the penalty lets population differences in taxane
  response appear only when the data require them.
- **Alternative not adopted:** (B) no penalty, leaving the rates fully independent.
- **Applied:** Requirement 9 rewritten and marked reviewed.
- **JNJ-6143:** Unchanged.
- **Status:** Saved in design.proposed.md; diff in design.req9.diff. Not approval
  and not an implementation update.


### SE-054 — Shared modulation biases confirmed (Requirement 10)

- **Decision (user):** Confirm Requirement 10 as decided in SE-044.
- **Detail:** 28 macros carry a shared bias (8 `death_bias`, 8 `growth_bias`, 8
  `PSA_bias`, 2 `CTL_recruitment_bias`, 2 `Suppressive_recruitment_bias`), counted
  in code on the macro lines. With per-reaction weights (SE-048) the shared bias
  still removes one free baseline per reaction; baselines match exactly only where
  the untreated input is zero. The implementer must carry `modulation_bias_name`
  through, since the skill macro forms do not list it.
- **Applied:** Requirement 10 marked reviewed; the requirements header no longer
  says none has been reviewed.
- **Status:** Saved in design.proposed.md; diff in design.req10.diff.


### SE-055 — ORR through the stock RECIST and ORR calculators (Requirement 11)

- **Decision (user):** Introduce an ORR implementation using Turin's stock RECIST
  calculator. The diameter is taken as the maximum over the local and distant
  locations; `d_ref` = 10 mm; complete response requires both local and distant
  burden below `D_detection`.
- **Readouts added:**
  - Modeled target-lesion diameter:
    `d_ref x (max(Local_burden, Distant_burden) / D_detection)^(1/3)`, in mm.
  - Modeled RECIST category: `RECISTEndpointCalculator` with PR below 0.7 x
    baseline, PD at or above max(1.2 x nadir, nadir + 5 mm), CR below `d_ref`
    (equivalent to both burdens below `D_detection`), relative noise set at
    implementation.
  - Modeled objective response: `ORRCalculator(["PR", "CR"])` within the stage.
- **Kernel behavior relied on** (`kernel/src/turin_kernel/core.py`):
  `RECISTEndpointCalculator` classifies noisy readings of a diameter channel into
  four categories with log probabilities that are smooth in the predicted
  diameters; `ORRCalculator` accumulates PR and CR probabilities over observed
  visits in the current stage, unconfirmed. Targets can be restricted to patient
  subsets through per-target masks (`GetMaskedLogitWeights`).
- **Evidence:** KB endpoint catalogue row "ORR (RECIST)" (Moderate): modified
  RECIST 1.1 CR/PR, nodes measurable at 15 mm or more short axis, only measurable
  disease, about 40% non-measurable in one series, bone excluded. ORR targets: 46%
  in dMMR mCRPC (`immunology:IMM_V048`, Moderate, abstract-only); 3% to 5%
  unselected (`immunology:IMM_V016`, Moderate, abstract-only); confirmed ORR 12.3%
  in a pembrolizumab-plus-enzalutamide cohort shows the KB mixes confirmed values
  (`immunology:IMM_V018`, Moderate, abstract-only). The RECIST 1.1 values 30%, 20%,
  5 mm and 10 mm are the published standard, not KB rows.
- **Limits recorded in Requirement 11:** all distant burden treated as measurable;
  one lumped sphere per location; the larger location sets the diameter, so growth
  at the smaller site is invisible to PD until it becomes the larger, and the
  maximum has a kink where the sites switch; responses unconfirmed; the burden-to-size
  mapping is a convention (the PR threshold, a burden fall to 0.343, does not depend
  on it).
- **Also recorded:** the goal of the two distributions (most patients cold or with
  little checkpoint restraint; about half of dMMR patients high in both), their
  per-patient fitted nature, the stratum as a masked subset, and that the
  distribution form is set at implementation.
- **Applied:** Three explicit readout rows; the paragraph below the readout table;
  the Learned Readout Mappings sentence; the KB Parameter Support not-in-the-KB
  list; question 18's Decision line (revision note); Requirement 11 rewritten and
  marked reviewed; a forward note in SE-041.
- **JNJ-6143:** Unchanged.
- **Status:** Saved in design.proposed.md; diff in design.orr.diff. Not approval and
  not an implementation update.


### SE-056 — Correlational immune constraints narrowed (Requirement 12)

- **Decision (user):** Option A. Keep only what the model can compute and what
  informs the fit.
- **Findings:**
  - KB ADT edges are tissue-infiltration changes in localized disease:
    `IMM_E035` (CD8 up) and `IMM_E036` (Treg up), High, associative; `IMM_E038`
    (PD-L1 up) and `IMM_E039` (MHC class I up), Moderate, associative; `IMM_E037`
    (TAM), sign undetermined; timing `immunology:IMM_V078` (Moderate, full text,
    4 to 14 d) and `immunology:IMM_V080` (Moderate, abstract-only, biphasic). No
    fold changes. No cited edge has an audit note.
  - Illustrative simulation (kernel recruitment form `rate x sigmoid(bias + w x
    log1p(burden))`, first-order turnover, burden falling at 0.05 /day; weights 0.5,
    1 and 2 and turnover 0.01 and 0.2 /day, not KB values): the absolute CTL pool
    fell in every case (for example 68.8 to 57.7 by day 60) and the density rose in
    every case (for example 13.8 to 231.9).
- **Outcome:**
  - Soft constraint: positive across-patient correlation between `recognition` and
    `checkpoint_brake` (`IMM_E003`, phi 0.63, Moderate, associative).
  - Direction check only: CTL and suppressive densities rise after ADT.
  - Not computable: PD-L1, MHC class I, HLA-CD8 tracking (`IMM_E049`), TAM direction.
- **Alternatives not adopted:** (B) an ADT-immune coupling, reversing question 16;
  (C) the requirement as written.
- **Applied:** Requirement 12 rewritten and marked reviewed; the Excluded immune
  couplings assumption and question 16's Decision line updated.
- **JNJ-6143:** Unchanged.
- **Status:** Saved in design.proposed.md; diff in design.req12.diff.


### SE-057 — Soft constraints confirmed with two fixes (Requirement 13)

- **Decision (user):** Confirm Requirement 13 with two fixes.
- **Fixes:** (1) PSA-flare incidence removed from 13(f), because the model has no
  flare mechanism (Requirement 18e, SE-043), so the constraint could never be met;
  it was added in SE-047 without that check. Question 11's status line updated to
  match. (2) Each target needs a context mapping (the scenario or stage it applies
  to), set at implementation; the reference sequence covers only Pre_ADT_progression
  and ADT_reference.
- **Computability checked:** (a) net PSA growth, (b) time to metastasis as modeled
  MFS with death (since SE-040), (c) JNJ-6143 PSA decline, (d) mCRPC B fraction, (e)
  Androgen equilibrium and ratio, and (f) treatment OS hazard ratios and PSA50 rates
  are all computable from the design's readouts and states.
- **Status:** Saved in design.proposed.md; diff in design.req13.diff.


### SE-058 — Burden unit convention confirmed (Requirement 14)

- **Decision (user):** Confirm Requirement 14, revised: `D_detection` is a pure unit
  convention; the sensitivity analysis tests optimizer robustness to the unit.
- **Reasoning:** At a given fit, outputs are invariant when every burden and
  `D_detection` are rescaled together with `PSA_production` inversely: burden
  modulator inputs pass through learned `Log1pNormalizer` scales; Gompertz capacity
  is relative to the starting value; the hazard gate, diameter and net regrowth are
  ratio-based. The optimizer is not invariant: `Log1pNormalizer.log_scale` starts at
  log 1 in input units (`kernel/src/turin_kernel/core.py`), and rate, initial-value
  and capacity initializations are fixed numbers, so the unit sets the starting
  point. Weakly identified directions (per-reaction weights, per-patient rates,
  confounded immune factors) let different starts reach different optima.
- **Discussion:** The user asked for detail on the optimizer aspect; the
  explanation above was given before the decision.
- **Applied:** Requirement 14 rewritten and marked reviewed.
- **Status:** Saved in design.proposed.md; diff in design.req14.diff.


### SE-059 — Survival hazard conventions set (Requirement 15)

- **Decision (user):** Use the proposed values: hazard cap `y_max` = 0.01 /day
  (sensitivity 0.005 to 0.05), background hazard `h_bg` = 0 (sensitivity 1e-4 /day),
  net-regrowth window `w_g` = 84 d (sensitivity 28 to 168 d). The gate scale needs no
  decision, being unit-invariant (SE-058).
- **Derivations (checked in code):** ln2 / 0.01 = 69.3 d median survival at full
  gate; 0.01 / 2.28e-3 = 4.39 times the liver-site constant-hazard equivalent;
  1e-4 /day is a 3.59% annual death probability.
- **Basis:** None of these is a KB value. `y_max` must exceed 2.28e-3 /day with
  margin; the KB has no non-cancer mortality and the evidence rule excludes outside
  life tables; the 84-d window is an analogy with the PCWG2 12-week practice
  (`modalities:MOD-V151`, Moderate, abstract-only).
- **Consequence:** With `h_bg` = 0 the cancer term absorbs other-cause deaths, most
  relevant to the long post-recurrence MFS targets.
- **Applied:** Requirement 15 rewritten and marked reviewed; the `y_max` cell of the
  learned mapping and the `w_g` and `h_bg` notes in the readout rows.
- **Status:** Saved in design.proposed.md; diff in design.req15.diff.


### SE-060 — Survival soft constraints confirmed (Requirement 16)

- **Decision (user):** Apply the recommendations except for (c1). Any virtual patient
  eligible for a therapy is included in that context's OS calculation.
- **Outcome:**
  - (a) Hazard 5.14 above versus below median log g (`endpoints:END_EV054`): a
    constraint, computed across virtual patients split at the median net regrowth
    rate. HR 19.6 for PSADT under 3 months (`endpoints:END_EV136`): reference only
    (comparison group not stated; M0 after local therapy; abstract-only).
  - (b) HR 4.12 at a 6-month landmark (`END_E032`): a constraint in an nmCRPC
    scenario.
  - (c) OS levels: 980 d (`MET_E051`, high-volume subgroup) applied to every
    ADT-eligible virtual patient, with no volume proxy; 922 d and 344 d
    (`END_E038`) applied only when those mCRPC scenarios exist.
  - (d) Modeled MFS targets as in Requirement 13(b).
- **Consequence recorded:** Applying the high-volume median to all eligible patients
  pulls the modeled hazard toward the worse-outcome subgroup (CHAARTED was about 65%
  high-volume, `metastasis:MET_V084`).
- **Alternative not adopted:** a proxy treating the top 65% of virtual patients by
  distant burden at ADT start as high-volume.
- **Applied:** Requirement 16 rewritten and marked reviewed; the hazard-spread and
  ADT-alone OS rows in KB Parameter Support.
- **Status:** Saved in design.proposed.md; diff in design.req16.diff.


### SE-061 — Survival mechanics confirmed (Requirement 17)

- **Decision (user):** Confirm Requirement 17 with item (d) resolved.
- **Kernel behavior relied on** (`TargetMomentCalculator`,
  `kernel/src/turin_kernel/core.py`): composite inputs are looked up by channel
  name; `_ValidateCompositeInputSigmas` raises a `KeyError` unless every input has a
  noise rule or the composite has a direct one. `TrainedTransform.GetCompositeSpecs`
  registers the learned mapping's inputs as the composite inputs.
- **Outcome:** An appended readout channel works as a mapping input; a direct sigma
  for `Cancer_hazard_score`, or sigmas for its three inputs, is needed only if the
  score is scored directly. Survival constraints use the explicit readouts. The death
  draw is a sampler component; cumulative hazard carries across stages through
  `prior_traj_set`; the horizon and censoring are set per comparison.
- **Status:** Saved in design.proposed.md; diff in design.req17.diff.


### SE-062 — PSA rule parameters set (Requirement 18)

- **Decision (user):** Record the proposed values: PSA-response confirmation 21 d;
  PCWG3 as applied confirmed by a second qualifying value at least 21 d later; a
  PCWG4 progression dated to the first value meeting the rule, once confirmed; no
  relative size for PCWG4's "any rise" beyond 0.2 ug/L; nadir as the lowest of
  baseline and later values.
- **Basis:** None is a KB value. The 21-d intervals follow the PCWG4 progression
  confirmation (`endpoints:END_EV001`, Moderate, full text); dating to the first
  documented rise is the usual convention; the "any rise" and nadir rules follow the
  extracted wording.
- **Applied:** Requirement 18(c) and the PSA response and PSA progression readout
  rows; Requirement 18 marked reviewed. Parts (a), (b), (d), (e) and (f) were settled
  by SE-041 to SE-043.
- **Status:** Saved in design.proposed.md; diff in design.req18.diff.


### SE-063 — Nonmalignant PSA confirmed (Requirement 19)

- **Decision (user):** Confirm Requirement 19 as decided in SE-042, adding that the
  PSA50 constraints in Requirement 13(f) are weakly affected at high baselines,
  while PSA90 and the nadir thresholds are affected more. The KB cannot size the
  effect. Which patients have a prostate in place remains open.
- **Status:** Saved in design.proposed.md; diff in design.req19.diff.


### SE-064 — Treatment intervals equivalent to stages (Requirement 20)

- **Decision (user):** Treatment intervals should generally be equivalent to stages,
  to accommodate Turin's calculator objects.
- **Kernel behavior relied on** (`kernel/src/turin_kernel/core.py`):
  `RECISTEndpointCalculator` takes its baseline from the first observed visit;
  `ORRCalculator` accumulates PR and CR probabilities over observed times in the
  current stage.
- **Correction:** SE-043 and the PD-1 boundary discussion said a boundary inside
  continued treatment has no effect if exposure is supplied again. That holds for
  the dynamics but not for stage-scoped readouts, which reset at every stage
  boundary.
- **Outcome:** Stages start and end where any drug starts, stops or changes exposure;
  readout baselines then reset exactly at treatment changes, as trial baselines do.
  The reapplication rule stays for drugs that continue across a boundary (for example
  maintained ADT when another drug is added). A dose reduction is folded into the
  interval's average exposure under the proportional convention (SE-051), permitted by
  linearity, rather than starting a stage that would reset readout baselines.
- **Applied:** Requirement 20 (b) revised and (f) added, marked reviewed; the PD1
  PK row and the PK paragraph; a forward note in SE-043.
- **Status:** Saved in design.proposed.md; diff in design.req20.diff.


### SE-065 — Initial values and capacity confirmed (Requirement 22)

- **Decision (user):** Confirm Requirement 22 as decided in SE-045, with item (d)
  reworded: the shared rate aliases do not equalize growth across the tumor
  populations within a patient (rates are fitted per patient, so differences
  between patients are intended). "Tumor population" means one of the eight tumor
  species. A wider pass replacing bare "population" was declined.
- **Checked:** the capacity bounds and seed condition are unit-invariant (SE-058); a
  distant seed below `D_detection` is below the 10 mm diameter in the RECIST readout.
- **Status:** Saved in design.proposed.md; diff in design.req22.diff.
- **Later changes:** The capacity bounds and seed condition were superseded by SE-072.


### SE-066 — Fixes from the final consistency and citation reviews

- **Method:** Two subagents reviewed the design independently with no context from
  the review: one for internal consistency within `design.proposed.md` only (15
  findings), one for every KB citation checked in code against the tables (305
  citation tokens, 198 unique IDs, all resolved, no wrong confidence or causal-status
  label, 7 problems). Key quotes from both were spot-checked before any change.
- **Decision (user):** Apply all fixes and the recommended change to the JNJ-6143
  PSA-decline constraint. Keep the nmCRPC PSA anchor as is unless PSA doubling time
  is an implementable item in the model. It is not: the design has no PSADT readout
  (Net regrowth rate is burden-based), so the anchor is unchanged.
- **Citation fixes:** time-to-metastasis PMIDs and grades per row (`MET_V016`
  PMID:29420164 and `MET_V017` PMID:30763142, Moderate, abstract-only); the JNJ-6143
  PSA-decline constraint reworded to "across doses (12.5 to 150 mg)" in patients with
  at least 2 cycles, not tied to full engagement (Requirement 13c and its row); the
  B-fraction low end relabeled low-AR/low-NEPC and the AR-low prevalence conflict
  cited (in the row and question 8); the RP2D sourced to `MOD-V130`; `END_EV054`
  described as patients on therapy (KB stage mCRPC/mHSPC); `IMM_E069` and `IMM_E071`
  marked preclinical; the `IMM_V016` sample-size conflict noted.
- **Not changed (user):** the nmCRPC anchor row still reads "at least 8 ug/L",
  although `END_EV124` gives PSA at least 8 ug/L or PSADT at most 10 months.
- **Consistency fixes:** gates per reaction (line on Activity priors); recognition and
  checkpoint_brake fitted per patient with the correlation constraint, in the
  parameter rows, assumptions and question 14; immune pools differ in per-reaction
  weights; drug classes described as near-certain priors (Requirement 6) in the
  principles, systemic assumptions, Activity priors and Drug Classes rows; taxane KD
  value set at implementation with a 0.5 to 2 ratio sensitivity everywhere it said
  deferred; penalty form; JNJ-6143 transcription and BRD4 heterogeneity not
  represented; treated androgen softly constrained; the fixed-convention lists include
  y_max, d_ref and c_r; Androgen_scale fixed noted in the systemic declarations and
  the not-in-the-KB list; Local_androgen dimensionless; bounds counted as two
  KB-quoted plus two regularizer bounds; the time-to-metastasis row label; a typo;
  Proposed Status now says every requirement is reviewed and approval awaits the
  user's sign-off.
- **Checked after editing:** reaction macros unchanged; tables uniform; the new
  citations (`MOD-V130`, the `IMM_E069` notes, the `IMM_V016` conflict, the AR-low
  conflict text, the two PMIDs) match the KB.
- **JNJ-6143:** Structure unchanged; only citation wording and the constraint's scope.
- **Status:** Saved in design.proposed.md; diff in design.final.diff. Not approval.


### SE-067 — Stale "Evidence for this revision" label renamed

- **Change (user, edited directly):** In the design's Evidence supporting the initial
  structure section, the paragraph label "Evidence for this revision" became
  "Enzalutamide and abiraterone evidence". The paragraph text is unchanged.
- **Reason:** The label was written in the first revamp commit (`420c8b9`), when that
  revision added enzalutamide and abiraterone; later revisions kept the paragraph, so
  "this revision" no longer had a referent. The new label names the paragraph's
  subject, matching the "Taxane evidence" and "Immune evidence" paragraphs. Its
  evidence (`E012`, `E079`, `MOD-E112`) and its pointer to SE-005 to SE-013 are
  unchanged.
- **Status:** Saved in design.proposed.md. Not approval.


### SE-068 — Dissemination omitted for parsimony

- **Decision (user):** Omit dissemination. The user prefers a parsimonious
  representation of processes that are not critical for capturing therapeutic
  benefit.
- **Discussion:** The seed and dissemination play different roles. The seed is
  required anyway, because the kernel's Gompertz capacity is a multiple of each
  population's starting value (SE-045), and it represents occult disease at baseline
  (`metastasis:MET_V020`, Low). Dissemination added coupling of distant inflow and
  composition to the local tumor, inflow past the distant Gompertz ceiling, and a
  mechanism with preclinical support (`MET_E019`, Low, causal-supported). It also
  added a parameter confounded with seed size, distant growth, `growth_capacity` and
  `D_detection`, which the time-to-metastasis targets constrain only in combination.
  Its value is in questions where treatment acts differently on the local tumor than
  on distant disease; for systemic comparisons it mainly adds confounded parameters.
- **Consequences:** Distant disease grows only from its baseline seed. Local therapy
  cannot change the rate of new distant seeding; local selection does not carry to
  distant sites, which evolve from their own positive phenotype fractions; distant
  burden cannot exceed (1 + growth_capacity) x seed, so the `growth_capacity` bounds
  (SE-045) are now the only route for distant growth to reach and pass
  `D_detection`. No reaction now carries the 0.85 prior.
- **Applied:** The four `Transforms(local_*, None, distant_*)` macros and the
  `dissemination` alias removed (41 to 37 reactions; 27 learned and 10 forced gates);
  the evidence row (now metastatic emergence from occult disease, with `MET_E019`
  noted as not represented); the Pre_ADT_progression context; the tumor purpose
  statement; the activity-prior comment and assumption; the Clonal resistance and
  Dissemination assumptions; the time-to-metastasis row; the not-in-the-KB list;
  Requirements 16 and 22; questions 7 and 9.
- **Superseded:** the dissemination parts of SE-003 (distinguishing underlying
  distant cells from detection remains), SE-024 to SE-026 (the 0.85 dissemination prior) and
  SE-039 (the compensation list).
- **JNJ-6143:** Unchanged.
- **Verification:** In code: exactly the four dissemination macros removed, all other
  macros identical; priors in use 0.8, 0.9 and 0.95; tables uniform.
- **Status:** Saved in design.proposed.md; diff in design.nodiss.diff. Not approval.
- **Later changes:** With first-order growth (SE-072), distant burden has no ceiling
  and no capacity is needed to reach `D_detection`.


### SE-069 — Treatment contexts and stage handoffs removed from the design

- **Decision (user):** Option B. Remove the "Treatment contexts and stage handoffs"
  section, move its design-level facts into the assumptions, and reword every
  reference to the context names generically.
- **Reason:** The design skill lists pipeline stage definitions as out of scope, and
  its required structure has no treatment-context section.
- **Moved into the tumor assumptions (new "Stage boundaries" bullet):** carry every
  dynamic state across a boundary with no resets, resampling or immune
  reinitialization; quasi-steady immune initialization and baseline independence
  apply at the initial baseline only; survival accumulates across boundaries;
  crossing `D_detection` changes the observation label, not the biology; clinical
  endpoints keep their definitions.
- **Handed off to the pipeline work (no longer in the design):** the reference
  sequence Pre_ADT_progression then ADT_reference; the handoff at the first
  distant-detection crossing; patients who do not reach detection within the
  horizon stay nonmetastatic and are not forced into ADT; the drug-free pre-ADT and
  ADT-only reference arms; optional comparison arms (maintained enzalutamide or
  abiraterone, interval-average docetaxel, cabazitaxel or PD-1 blockade, on an ADT
  background); other clinical settings may be initialized directly; CHAARTED's
  ADT-alone arm as the representative metastatic CSPC context, not reproduced.
- **Reworded:** the two evidence-table rows (now "Nonmetastatic progression before
  ADT" and "Metastatic CSPC on ADT alone"); the systemic ADT-start assumption; the
  PSA-response baseline; the paragraph below the readout table; the ADT PK row and
  PK paragraph; the ADT-alone OS row; Requirement 13's context-mapping example;
  question 9.
- **Earlier entries:** Pre_ADT_progression and ADT_reference in SE-001 to SE-068
  refer to the removed section; read them as the pre-ADT and ADT-alone contexts.
- **Verification:** Reaction macros unchanged; tables uniform; no remaining
  reference to the context names in the design.
- **Status:** Saved in design.proposed.md; diff in design.noctx.diff. Not approval.


### SE-070 — Design approved

- **Decision (user):** Approve the draft, on 2026-11-18, after commit `390cf37`
  (dissemination omitted, treatment contexts removed).
- **Procedure:** Following the design skill's approval policy, the Proposed Status in
  `design.proposed.md` was set to "Design: approved" and the file was copied
  verbatim to `design.approved.md`; the two files are byte-identical. All 22
  Implementation Requirements are reviewed (Requirement 1 withdrawn) and all 18 open
  questions carry decisions.
- **Staleness rule:** Any later change to `design.proposed.md` makes the approved
  design stale until the user re-approves.


### SE-071 — Taxane KDs supplied at implementation

- **Decision (user):** Use KDs Docetaxel 1.0 and Cabazitaxel 0.06354734408250352 in
  the eight `DepletingDrugClass` entries of `design_impl.py`.
- **Meaning:** Lower KD is more potent, so the kernel normalizes Cabazitaxel to a
  potency factor of 1 and scales Docetaxel by 0.0635: Cabazitaxel kills about 15.7
  times more than Docetaxel at their label exposures (exposure convention, SE-051),
  through the shared per-population rate `drug_class_rate_<population>`. Checked on
  the built design: 16 generated depletion reactions, 8 rates, forced gates.
- **Relation to the approved design:** Requirement 8 leaves the value to
  implementation, so the design is not changed. Its planned sensitivity range for the
  ratio (0.5 to 2, SE-052) does not bracket this value and should be revisited.
- **Provenance:** The KD ratio was supplied by the user; it is not a KB value (the KB has no taxane
  potency) and it cannot be derived from the exposure review below, where the cabazitaxel-to-
  docetaxel exposure ratio is 0.380 at 20 mg/m2 (checked in code). Its source is to be recorded.
- **Exposure anchors:** `data/pk_cavg_review.md` (mCRPC v2 drug exposure review, 2026-10-06), a PK
  source outside the prostate KB, gives the physical meaning of normalized exposure 1 under the
  exposure convention (SE-051): docetaxel 75 mg/m2 every 21 d, 3.87 ng/mL as a one-compartment
  21-day cycle average of first-dose mCRPC total-plasma AUC 1,950 ng.h/mL (Vermunt 2022,
  doi:10.1007/s00280-022-04433-3); cabazitaxel 20 mg/m2 every 21 d, 1.47 ng/mL (1.84 ng/mL at
  25 mg/m2) from TROPIC mCRPC population clearance 27.0 L/h/m2 (Ferron 2013, Table 5,
  doi:10.1007/s00280-012-2058-9), the 20 mg/m2 value a dose-proportional extrapolation. These
  describe circulating cycle averages, not infusion peaks or tissue exposure. They are PK
  anchors, not biological evidence, so the KB-only evidence rule is not affected.
- **Status:** Implementation only; design.approved.md unchanged.


### SE-072 — First-order tumor growth replaces Gompertz Grows (Requirement 25)

- **Decision (user, 2026-12-03):** Replace the kernel's Gompertz `Grows` with
  first-order self-renewal, `Creates(X, X, ...)`, for all twelve tumor populations.
  This reverses SE-045's choice of growth law (option A) and adopts its alternative
  (B), exponential growth with burden inhibition only. SE-045's other decision is
  retained: every population starts above zero at both locations, with distant burden
  an occult seed below `D_detection`.
- **Reason (2026-12-02 fit):** The Gompertz ceiling `K = (1 + growth_capacity) x` the
  starting value capped each population near its starting size. The kernel initializes
  `growth_capacity` near exp(-3), about 0.05, so `K` is about 1.05 times the starting
  value. With `unit_mode = "disabled"` the kernel ignores the authored 0.01 to 1e6
  bounds, which return only as soft constraints, and the capacities stayed near their
  initial values. No distant seed reached `D_detection`, so every detection-gated stage
  was empty: in fit member 4's selected checkpoint, 298 of 794 targets had no eligible
  patients. The optimizer also stalled in that fit for a separate numerical reason,
  exploding gradients at `rtol` 1e-2 (fixed in `config.toml`), which this decision
  does not address.
- **Kernel behavior relied on** (`engine-turin/src/turin/core.py`):
  - `Creates(inputs, outputs)` is `Transforms([], inputs, outputs)`. With X as both
    catalyst and product, the rate is the alias x sigmoid(`growth_bias` + weighted
    inputs) x X, with no ceiling.
  - `Grows(X)` is the same rule with an extra catalyst `gompertz(X)`, so the change
    removes only the Gompertz term. Names, rate aliases, the shared `growth_bias`,
    modulators, activity priors and structural flags are unchanged.
  - `Transforms` requires reactants to be disjoint from catalysts and from products,
    but allows a catalyst that is also a product (`Grows` itself relies on this).
  - The kernel still generates a `growth_capacity` parameter for every state. No
    reaction uses it now, so it has no effect on simulation.
- **Evidence:** No new KB evidence. The KB has no carrying-capacity data. Its growth
  evidence is an exponential two-phase PSA model (`END_E022`, Moderate, associative),
  which first-order growth matches at low burden; as SE-045 noted, it does not decide
  between growth laws. Occult positivity (`metastasis:MET_V020`, Low) is unchanged.
- **Consequences:**
  - Location-specific burden inhibition is now the only crowding mechanism. It keeps
    both roles that SE-045 described: it limits growth and makes the six populations
    at a location compete.
  - A distant seed reaches `D_detection` once its net growth per cell, integrated over
    the untreated stage, exceeds ln(`D_detection` / seed), about 4.6 for a 0.01-gigacell
    seed. No capacity has to be fitted as well.
  - Growth rate and capacity are no longer confounded, but the rate aliases,
    `growth_bias`, the modulator weights and the starting values still are
    (Requirement 22d).
  - No hard ceiling remains. Untreated burden is bounded only if a fitted burden weight
    is negative enough for growth per cell to fall below death per cell (Requirement
    25c). Whether an upper-burden soft constraint is needed is to be decided after the
    first fit.
- **Applied (design):** the twelve growth macros and their comment; the twelve
  `growth_capacity` declarations removed; the Crowding assumption; Requirements 14, 22
  and 24 (e(6) removed); new Requirement 25; question 1's Decision line; the revision
  note. Requirement 21's wording changed from "growth ceiling" to "the burden at which
  growth saturates".
- **Applied (implementation, 2026-12-03):** `model/reactions.py` (twelve `Grows` to
  `Creates(X, X, ...)`, twelve `growth_capacity` declarations and the `Grows` import
  removed) and `model/heuristics.py` (`C7_ceiling_log_margin` and `_Ceiling` removed;
  the `growth_capacity` bound terms drop out because `_AuthoredBounds` builds them
  from the declarations). `explore_dynamics.py` and `EXPLORATION.md`, which no longer
  ran, were deleted.
- **Superseded:** SE-045's growth law and its `growth_capacity` bounds update; the
  capacity bounds and seed condition confirmed in SE-065; SE-068's statements that
  distant burden cannot exceed (1 + `growth_capacity`) x seed and that the capacity
  bounds are the only route to `D_detection`; the `growth_capacity` bounds in SE-038's
  later-changes note.
- **JNJ-6143:** Unchanged.
- **Verification:** The model constructs. A one-iteration test fit on the scratch
  copy (4 sampled patients, seed 7) ran: all four patients were detected and only 4 of
  794 targets had no eligible patients, all KEYNOTE-921. At the kernel's starting
  values, growth is too fast: 52% of patients were undetected at day 365 against a
  target of at least 90% (Requirement 25c). This test does not show that the model can
  be fitted.
- **Status:** Design approved by the user on 2026-12-03, after review of Requirements
  10 and 21 to 25. Implementation applied.


### SE-073 — Hazard readout starts low; hazard-start constraint scored in log space (Requirement 24a, 24g)

- **Decision (user, 2026-12-03):** Start the learned `Cancer_hazard_score` readout at
  1e-4 per day at zero inputs, the bound in Requirement 24g, instead of mid-range. This
  is a stated exception to the default-sampler start (Requirement 24a). Score the
  hazard-start soft constraint as log(score) at most log(1e-4) instead of linearly
  (Requirement 24g, following the log-space rule in 24b).
- **Diagnosis (10-patient, 20-iteration test fits after SE-072):**
  - Distant detection fell from 5 of 10 patients at the start to 1 of 10 by iteration
    20, and untreated net growth fell from 1.3e-3 to 2.4e-4 per day, below its target
    band. No patient reached castration resistance, so 54 targets had no eligible
    patients.
  - A per-term gradient attribution (one backward pass per loss group; the groups summed
    to the full gradient within 6e-10) showed the OS targets dominating: gradient norm
    3.3e8 of 3.7e8 at iteration 0, pushing growth rates and `growth_bias` down and
    `basal_loss` up. The detection heuristics pushed the opposite way with about a
    quarter of that force.
  - The hazard was high before any tumor was large: the ungated score was 4.3e-3 per day
    at `entry` with 0.23 gigacell of burden, and predicted OS averaged 0.38 against 0.89
    observed.
  - The linear hazard-start penalty was negligible: a 4.2e-3 violation times the 1e6
    weight is about 4e3, in a loss of about 1.4e8.
- **Why log scoring alone did not help:** With log scoring the term contributed 3.8e6,
  but the fit barely changed (detection again fell to 1 of 10). Adam moves each
  parameter by at most about the learning rate (0.01) per iteration, whatever the size of
  its gradient, so a larger term changes direction, not speed. Moving the readout's bias
  from near 0 to about -4.6 takes roughly 460 iterations, while the growth and death
  parameters move just as fast in the meantime.
- **Ruled out:** gradient clipping. With `grad_clip` raised from 100 to 1e9, the loss
  path, parameter movement and detection were essentially unchanged. Of 14,405 gradient
  entries, 13,542 are exactly zero (structure the design does not let the fit learn); the
  863 nonzero ones moved at the full learning rate in both runs. The default
  `grad_clip` stays.
- **Kernel behavior relied on** (`engine-turin/src/turin/core.py`):
  - The readout is a `TrainedTransform`: score = y_min + (y_max - y_min) x
    sigmoid(b + sum of positive weights x log1p-normalized inputs), a single linear layer
    with default PyTorch initialization (bias near 0).
  - `Problem.SampleUniverse` rebuilds the post-simulation transforms from their factory,
    so a value set in the transform's constructor applies to every freshly sampled
    universe; a checkpoint's fitted values replace it.
- **Implementation:** `model/custom.py` sets the `cancer_hazard` endpoint's bias to
  logit(1e-4 / 0.01), about -4.595, after the endpoint is created (new constant
  `CANCER_HAZARD_START`). Inputs are positive and weights are sign-constrained positive,
  so the starting score at `entry` is slightly above 1e-4 (1.2e-4 per day in the test).
  `model/heuristics.py` replaces `G_cancer_hazard_start` with
  `G_cancer_hazard_start_log` (bounds -inf to log(1e-4), in-band fallback log(1e-5)).
- **Evidence:** None; 1e-4 per day is the existing Requirement 24g convention, not a KB
  value. The hazard cap y_max = 0.01 per day (SE-059) is unchanged.
- **Verification (same test, low start):** the loss fell from 9.7e7 to 2.1e7 without the
  earlier jumps. At iteration 20 all 10 patients were detected, 5 reached mCRPC and the
  post-ARPI stage, 1 reached KEYNOTE-921, and no target lacked eligible patients.
  Predicted OS at iteration 0 averaged 0.89 against 0.89 observed. Untreated net growth
  was 5.5e-3 per day, in band. Early growth was still too fast: 42% undetected at day
  365 against a target of at least 90% (Requirement 25c). The remaining loss was mostly
  endocrine and PSA heuristics and the `AR_gain` and `PSA_clearance_rate` bound terms,
  which barely moved in 20 iterations.
- **JNJ-6143:** Unchanged.
- **Status:** Design revised and approved by the user on 2026-12-03 (Requirement 24a and
  24g, the Cancer_hazard_score readout row, and a revision note). Implementation applied.


### SE-074 — Castration resistance guided by AR-signal and resistant-growth soft constraints; PSA-progression targets censor deaths (Requirement 24c(7), 24e(8); readouts)

- **Decisions (user, 2026-12-03):**
  1. Score the AR-signal-on-ADT soft constraint (Requirement 24c(7)) in logit space:
     the pooled mean of each patient's mean logit(AR_signal) after day 84 of
     `mhspc_ADT`, at most logit(0.35) = -0.619.
  2. Add Requirement 24e(8): per patient, the log change of ArReact plus ArIndiff
     burden (both locations) over `mhspc_ADT` is at least 0 (convention, from the
     design principle that resistance arises by selection).
  3. Compare time-to-PSA-progression targets with a death-censored PSA-progression-free
     fraction instead of a progression-or-death form (a clarification of the readouts).
- **Diagnosis (10-patient, 200-iteration test fit after SE-073, iteration 190):**
  - Patients reached every stage (10 of 10 detected, 5 castration-resistant) and the
    gate timing was close to PEACE-1 (40% castration-resistant by day 365 of
    `ADT_to_mCRPC`, against about 50% CR-free at 1 year in the PEACE-1 ADT arm), so no
    timing target was added.
  - The mechanism was wrong: 3 of 5 castration-resistant patients crossed the gate with
    AdDep cells 73% to 99% of burden; AdDep burden did not shrink over four years of ADT
    in 5 of 10 patients (log change -0.1 to +1.4); resistant burden fell in 5 of 10.
  - Cause: on ADT, systemic androgen was castrate (median 0.005 nmol/L) but
    `Local_androgen` rose about 150-fold (0.012 to 1.84), because intratumoral androgen
    support scales with total burden; with `K_signal` fitted to 0.018, AR_signal stayed at
    0.99. The linear A7 bound had a slope of about 0.005 there, d(signal)/d(drive) =
    K / (K + drive)^2, so it could not pull the signal down (penalty 6.2e5).
- **Why these forms:** logit(AR_signal) = log(AR_sensitive_drive / K_signal), whose slope
  does not vanish when the signal saturates; a mean of logits is a slightly different
  statistic of the same 0.35 convention. The resistant-growth bound acts on every
  detected patient, where the PSA-based gate terms (24f) act only near the gate.
- **Alternatives considered:** a timing target for the gate (fraction castration-resistant
  by day 365; not needed, timing already near PEACE-1); a bound on the AdDep share at the
  castration-resistance event (held in reserve: it overlaps the mCRPC-entry composition
  targets and may be unnecessary once ADT suppresses AdDep).
- **Open design question:** intratumoral androgen production scales with total burden and
  has no ceiling; with first-order growth (SE-072), large tumors can override castration
  for every population alike. Intracrine androgen synthesis is a recognized CRPC
  mechanism, but here it is not selective. If the logit A7 bound cannot contain it, a
  saturating form may be needed (a design change, not decided).
- **PSA-progression death policy:**
  - Traced from the KEYNOTE-921 target times of 3.06 and 0.019 days, which looked wrong.
    They are correct: the source medians are 7.0 and 6.9 months (213.06 and 210.02 days;
    pca-science R00786 and R00785, KEYNOTE-921 final analysis, PMID 40043230), and
    `build_constraints.py` moves times after the 210-day docetaxel block to the
    continuation stage minus 210 days. The continuation stages carry arm readouts forward.
  - The real problem: `PSA_PFS_survival` was OS x (1 - PSA progressed), counting deaths as
    events, while every source record for these targets (LATITUDE R00343 and R00344,
    PREVAIL R00604 and R00605, KEYNOTE-921) says time to PSA progression censors deaths.
    With constant hazard, OS at the KEYNOTE-921 placebo median is about 0.77, so the fit
    only had to progress about 35% of patients by the median instead of 50%.
- **Applied (design, approved 2026-12-03):** Requirement 24c(7) scoring and new 24e(8),
  their review-status note and a revision note; a sentence on the death policy below the
  readout table and a revision note.
- **Applied (implementation):** `model/heuristics.py`: a `logit_mean` measure,
  `A7_ar_signal_on_ADT_logit`, `C9_resistant_grows_on_ADT`. `model/custom.py`: a
  `PSA_PF` channel (1 - PSA progressed), kept beside `PSA_PFS_survival`.
  `build_constraints.py` maps `PSA_progression` to `PSA_PF`; the source table
  `data/targets.csv` was copied from the earlier workspace (untracked, confidential), and
  the rebuild changed only the Analyte of the six PSA-progression rows in the training
  table (the reachable tables have none), so the source reproduces the existing tables.
- **Verification (evaluation on the iteration-190 checkpoint, no fit):** the model
  constructs; gradients are finite; A7 (logit) is 4.92 with a penalty of 5.5e6 (6.2e5
  before); C9 matches the per-patient diagnostic values (5 of 10 below 0, penalty
  4.1e5). The six `PSA_PF` targets load with eligible patients and show PSA progression
  far too slow: the progression-free fraction at the trial medians is 1.00 for KEYNOTE-921
  and PREVAIL placebo, 0.91 for PREVAIL enzalutamide, 0.94 for LATITUDE placebo and 0.62
  for LATITUDE abiraterone (target 0.5); each contributes at most about 1e4 to a loss of
  1.4e7. A 200-iteration test with these changes was started; its results are not
  recorded here.
- **Not checked:** the two PREVAIL rows are `validation` in the source but appear in the
  training loss; whether the kernel reads the Status column is unverified.
- **JNJ-6143:** Unchanged.
- **Status:** Design revisions approved by the user on 2026-12-03. Implementation applied.
