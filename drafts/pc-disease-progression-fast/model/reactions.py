"""Mechanistic structure of pc-disease-progression-fast (design.approved.md).

Two compartments, `systemic` and `tumor`; twelve tumor populations crossing location
(local, distant), growth phenotype (AdDep, ArReact, ArIndiff) and drug-bindable AR
availability (BindHi, BindLo); one CTL and one suppressive pool per location; CavgPK
drug inputs; the design's explicit algebraics (custom.AlgebraicCalculator).

Activity priors, gates and modulation flags follow the approved reaction macros:
KB confidence (Low 0.85, Moderate 0.9, High 0.95) where a KB edge directly supports the
reaction; 0.8 where none does; 0.95 for clearance and other sinks; every reaction that
carries a drug effect (the drug-class targets and cell death) keeps an assigned (forced)
gate. Externally supplied prior overrides (active_reaction_prior, active_modulator_prior,
modulator_sign_prior) must stay unset (Implementation Requirement 6).
"""

from turin import (
    CavgPKModule,
    Compartment,
    Creates,
    DepletingDrugClass,
    Destroys,
    Grows,
    Inhibits,
    InhibitoryDrugClass,
    Parameter,
    Promotes,
    Sources,
    Species,
)
from turin.core import UnitConverter

from custom import AlgebraicCalculator

# Pint supplies SI prefixes (gigacell) after the biological count unit is registered.
# Species units are parsed at declaration, so this precedes every Species below.
if 'cell' not in UnitConverter.unit_registry:
    UnitConverter.unit_registry.define('cell = [cell]')


INF = float('inf')


# ---- systemic ----

systemic_species_list = [
    Species('Androgen', low_bound=0, high_bound=INF, unit='nanomole / liter'),
    Species('PSA_tumor', low_bound=0, high_bound=INF, unit='microgram / liter'),
]

systemic_explicit_pop_par_names = [
    'systemic.Androgen_scale',
]

systemic_user_par_decls = [
    Parameter('systemic.Androgen_scale', unit='nanomole / liter', low_bound=0, high_bound=INF, fixed_value=1.0),
    Parameter('Androgen_clearance_rate', unit='1 / day', low_bound=0.07, high_bound=INF),
    Parameter('PSA_clearance_rate', unit='1 / day', low_bound=0.25, high_bound=0.47),
]

systemic_rules = [
    Sources('Androgen', name='systemic_androgen_production', use_learned_structure=False, use_learned_modulation=False),
    Destroys('Androgen', name='systemic_androgen_clearance', fit_rate_par_name='Androgen_clearance_rate', active_prior=0.95, use_learned_structure=True, use_learned_modulation=False),
    Destroys('PSA_tumor', name='PSA_clearance', fit_rate_par_name='PSA_clearance_rate', active_prior=0.95, use_learned_structure=True, use_learned_modulation=False),
    # Drug Classes: one additive class per drug on the aggregate production reaction
    # (the approved design fits the ADT and abiraterone magnitudes separately).
    InhibitoryDrugClass(['systemic_androgen_production'], {'ADT': 1.0}, active_prior=1.0, sign_confidence=1.0),
    InhibitoryDrugClass(['systemic_androgen_production'], {'Abiraterone': 1.0}, active_prior=1.0, sign_confidence=1.0),
]

systemic = Compartment(
    'systemic',
    systemic_species_list,
    systemic_rules,
    explicit_par_names=systemic_explicit_pop_par_names,
    user_par_decls=systemic_user_par_decls,
)


# ---- tumor ----

tumor_species_list = [
    Species('local_AdDep_BindHi', low_bound=0, high_bound=INF, unit='gigacell'),
    Species('local_AdDep_BindLo', low_bound=0, high_bound=INF, unit='gigacell'),
    Species('local_ArReact_BindHi', low_bound=0, high_bound=INF, unit='gigacell'),
    Species('local_ArReact_BindLo', low_bound=0, high_bound=INF, unit='gigacell'),
    Species('local_ArIndiff_BindHi', low_bound=0, high_bound=INF, unit='gigacell'),
    Species('local_ArIndiff_BindLo', low_bound=0, high_bound=INF, unit='gigacell'),
    Species('distant_AdDep_BindHi', low_bound=0, high_bound=INF, unit='gigacell'),
    Species('distant_AdDep_BindLo', low_bound=0, high_bound=INF, unit='gigacell'),
    Species('distant_ArReact_BindHi', low_bound=0, high_bound=INF, unit='gigacell'),
    Species('distant_ArReact_BindLo', low_bound=0, high_bound=INF, unit='gigacell'),
    Species('distant_ArIndiff_BindHi', low_bound=0, high_bound=INF, unit='gigacell'),
    Species('distant_ArIndiff_BindLo', low_bound=0, high_bound=INF, unit='gigacell'),
    Species('Local_androgen', low_bound=0, high_bound=INF, unit='dimensionless'),
    Species('local_CTL', low_bound=0, high_bound=INF, unit='dimensionless'),
    Species('distant_CTL', low_bound=0, high_bound=INF, unit='dimensionless'),
    Species('local_Suppressive', low_bound=0, high_bound=INF, unit='dimensionless'),
    Species('distant_Suppressive', low_bound=0, high_bound=INF, unit='dimensionless'),
]

tumor_explicit_pop_par_names = [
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

tumor_user_par_decls = [
    Parameter('tumor.K_signal', unit='dimensionless', low_bound=0, high_bound=INF),
    Parameter('tumor.IC50_enzalutamide', unit='dimensionless', low_bound=0, high_bound=INF),
    Parameter('tumor.AR_gain', unit='dimensionless', low_bound=1, high_bound=INF),
    Parameter('tumor.AR_constitutive', unit='dimensionless', low_bound=0, high_bound=INF),
    Parameter('tumor.EC50_engagement', unit='dimensionless', low_bound=0, high_bound=INF),
    Parameter('tumor.availability_ratio', unit='dimensionless', low_bound=0, high_bound=1),
    Parameter('tumor.IC50_PD1', unit='dimensionless', low_bound=0, high_bound=INF),
    Parameter('tumor.recognition', unit='dimensionless', low_bound=0, high_bound=1),
    Parameter('tumor.checkpoint_brake', unit='dimensionless', low_bound=0, high_bound=1),
    Parameter('CTL_turnover', unit='1 / day', low_bound=0.005, high_bound=0.25),
    Parameter('Suppressive_turnover', unit='1 / day', low_bound=0.005, high_bound=0.25),
    # Kernel per-patient Gompertz capacities: K = (1 + growth_capacity) x baseline
    # initial value. Names follow the kernel's growth_capacity_<qualified state> form.
    Parameter('growth_capacity_tumor.local_AdDep_BindHi', unit='dimensionless', low_bound=0.01, high_bound=1e6),
    Parameter('growth_capacity_tumor.local_AdDep_BindLo', unit='dimensionless', low_bound=0.01, high_bound=1e6),
    Parameter('growth_capacity_tumor.local_ArReact_BindHi', unit='dimensionless', low_bound=0.01, high_bound=1e6),
    Parameter('growth_capacity_tumor.local_ArReact_BindLo', unit='dimensionless', low_bound=0.01, high_bound=1e6),
    Parameter('growth_capacity_tumor.local_ArIndiff_BindHi', unit='dimensionless', low_bound=0.01, high_bound=1e6),
    Parameter('growth_capacity_tumor.local_ArIndiff_BindLo', unit='dimensionless', low_bound=0.01, high_bound=1e6),
    Parameter('growth_capacity_tumor.distant_AdDep_BindHi', unit='dimensionless', low_bound=0.01, high_bound=1e6),
    Parameter('growth_capacity_tumor.distant_AdDep_BindLo', unit='dimensionless', low_bound=0.01, high_bound=1e6),
    Parameter('growth_capacity_tumor.distant_ArReact_BindHi', unit='dimensionless', low_bound=0.01, high_bound=1e6),
    Parameter('growth_capacity_tumor.distant_ArReact_BindLo', unit='dimensionless', low_bound=0.01, high_bound=1e6),
    Parameter('growth_capacity_tumor.distant_ArIndiff_BindHi', unit='dimensionless', low_bound=0.01, high_bound=1e6),
    Parameter('growth_capacity_tumor.distant_ArIndiff_BindLo', unit='dimensionless', low_bound=0.01, high_bound=1e6),
]

# Taxane depletion, one class per tumor population (Requirement 8, SE-052, SE-071).
# KDs supplied by the user at implementation; lower KD is more potent, so
# Cabazitaxel is normalized to 1 and Docetaxel scales by 0.0635 (ratio about 15.7).
# Exposure anchors (data/pk_cavg_review.md, 2026-10-06): normalized exposure 1 is
# the label-regimen cycle average, docetaxel 75 mg/m2 q21d = 3.87 ng/mL total plasma
# (Vermunt 2022, doi:10.1007/s00280-022-04433-3) and cabazitaxel 20 mg/m2 q21d =
# 1.47 ng/mL (Ferron 2013, doi:10.1007/s00280-012-2058-9; dose-proportional
# extrapolation from 25 mg/m2). The review supports these exposures, not the KD ratio,
# whose source is not recorded there.
TAXANE_KDS = {'Docetaxel': 1.0, 'Cabazitaxel': 0.06354734408250352}

tumor_rules = [
    # activity priors: AdDep growth High 0.95 (E007); ArReact growth Moderate 0.9 (E018); PSA production Moderate 0.9 (END_E003); Local_androgen turnover and immune pool turnover 0.95 (sinks); AR-bypass growth and immune pool recruitment 0.8 (no strict KB entry). Cell death carries the RIPTAC engagement and intratumoral androgen support is targeted by the abiraterone drug class, so both keep an assigned (forced) gate.
    Grows('local_AdDep_BindHi', modulators=[Promotes('AR_signal'), Inhibits('Local_burden')], name='local_AdDep_BindHi_growth', fit_rate_par_name='growth_AdDep', modulation_bias_name='growth_bias', active_prior=0.95, use_learned_structure=True, use_learned_modulation=False),
    Destroys('local_AdDep_BindHi', modulators=[Promotes('Engagement_BindHi'), Promotes('local_Immune_stimulus')], name='local_AdDep_BindHi_death', fit_rate_par_name='basal_loss', modulation_bias_name='death_bias', use_learned_structure=False, use_learned_modulation=False),
    Creates('local_AdDep_BindHi', 'systemic.PSA_tumor', modulators=[Promotes('AR_signal')], name='local_AdDep_BindHi_PSA', fit_rate_par_name='PSA_production', modulation_bias_name='PSA_bias', active_prior=0.9, use_learned_structure=True, use_learned_modulation=False),
    Grows('local_AdDep_BindLo', modulators=[Promotes('AR_signal'), Inhibits('Local_burden')], name='local_AdDep_BindLo_growth', fit_rate_par_name='growth_AdDep', modulation_bias_name='growth_bias', active_prior=0.95, use_learned_structure=True, use_learned_modulation=False),
    Destroys('local_AdDep_BindLo', modulators=[Promotes('Engagement_BindLo'), Promotes('local_Immune_stimulus')], name='local_AdDep_BindLo_death', fit_rate_par_name='basal_loss', modulation_bias_name='death_bias', use_learned_structure=False, use_learned_modulation=False),
    Creates('local_AdDep_BindLo', 'systemic.PSA_tumor', modulators=[Promotes('AR_signal')], name='local_AdDep_BindLo_PSA', fit_rate_par_name='PSA_production', modulation_bias_name='PSA_bias', active_prior=0.9, use_learned_structure=True, use_learned_modulation=False),
    # AR-reactivated (ArReact) populations: growth and PSA follow AR_signal_ArReact
    Grows('local_ArReact_BindHi', modulators=[Promotes('AR_signal_ArReact'), Inhibits('Local_burden')], name='local_ArReact_BindHi_growth', fit_rate_par_name='growth_ArReact', modulation_bias_name='growth_bias', active_prior=0.9, use_learned_structure=True, use_learned_modulation=False),
    Destroys('local_ArReact_BindHi', modulators=[Promotes('Engagement_BindHi'), Promotes('local_Immune_stimulus')], name='local_ArReact_BindHi_death', fit_rate_par_name='basal_loss', modulation_bias_name='death_bias', use_learned_structure=False, use_learned_modulation=False),
    Creates('local_ArReact_BindHi', 'systemic.PSA_tumor', modulators=[Promotes('AR_signal_ArReact')], name='local_ArReact_BindHi_PSA', fit_rate_par_name='PSA_production', modulation_bias_name='PSA_bias', active_prior=0.9, use_learned_structure=True, use_learned_modulation=False),
    Grows('local_ArReact_BindLo', modulators=[Promotes('AR_signal_ArReact'), Inhibits('Local_burden')], name='local_ArReact_BindLo_growth', fit_rate_par_name='growth_ArReact', modulation_bias_name='growth_bias', active_prior=0.9, use_learned_structure=True, use_learned_modulation=False),
    Destroys('local_ArReact_BindLo', modulators=[Promotes('Engagement_BindLo'), Promotes('local_Immune_stimulus')], name='local_ArReact_BindLo_death', fit_rate_par_name='basal_loss', modulation_bias_name='death_bias', use_learned_structure=False, use_learned_modulation=False),
    Creates('local_ArReact_BindLo', 'systemic.PSA_tumor', modulators=[Promotes('AR_signal_ArReact')], name='local_ArReact_BindLo_PSA', fit_rate_par_name='PSA_production', modulation_bias_name='PSA_bias', active_prior=0.9, use_learned_structure=True, use_learned_modulation=False),
    Grows('local_ArIndiff_BindHi', modulators=[Inhibits('Local_burden')], name='local_ArIndiff_BindHi_growth', fit_rate_par_name='growth_ArIndiff', modulation_bias_name='growth_bias', active_prior=0.8, use_learned_structure=True, use_learned_modulation=False),
    Destroys('local_ArIndiff_BindHi', modulators=[Promotes('Engagement_BindHi'), Promotes('local_Immune_stimulus')], name='local_ArIndiff_BindHi_death', fit_rate_par_name='basal_loss', modulation_bias_name='death_bias', use_learned_structure=False, use_learned_modulation=False),
    Creates('local_ArIndiff_BindHi', 'systemic.PSA_tumor', modulators=[Promotes('AR_signal')], name='local_ArIndiff_BindHi_PSA', fit_rate_par_name='PSA_production', modulation_bias_name='PSA_bias_ArIndiff', active_prior=0.9, use_learned_structure=True, use_learned_modulation=False),
    Grows('local_ArIndiff_BindLo', modulators=[Inhibits('Local_burden')], name='local_ArIndiff_BindLo_growth', fit_rate_par_name='growth_ArIndiff', modulation_bias_name='growth_bias', active_prior=0.8, use_learned_structure=True, use_learned_modulation=False),
    Destroys('local_ArIndiff_BindLo', modulators=[Promotes('Engagement_BindLo'), Promotes('local_Immune_stimulus')], name='local_ArIndiff_BindLo_death', fit_rate_par_name='basal_loss', modulation_bias_name='death_bias', use_learned_structure=False, use_learned_modulation=False),
    Creates('local_ArIndiff_BindLo', 'systemic.PSA_tumor', modulators=[Promotes('AR_signal')], name='local_ArIndiff_BindLo_PSA', fit_rate_par_name='PSA_production', modulation_bias_name='PSA_bias_ArIndiff', active_prior=0.9, use_learned_structure=True, use_learned_modulation=False),
    Grows('distant_AdDep_BindHi', modulators=[Promotes('AR_signal'), Inhibits('Distant_burden')], name='distant_AdDep_BindHi_growth', fit_rate_par_name='growth_AdDep', modulation_bias_name='growth_bias', active_prior=0.95, use_learned_structure=True, use_learned_modulation=False),
    Destroys('distant_AdDep_BindHi', modulators=[Promotes('Engagement_BindHi'), Promotes('distant_Immune_stimulus')], name='distant_AdDep_BindHi_death', fit_rate_par_name='basal_loss', modulation_bias_name='death_bias', use_learned_structure=False, use_learned_modulation=False),
    Creates('distant_AdDep_BindHi', 'systemic.PSA_tumor', modulators=[Promotes('AR_signal')], name='distant_AdDep_BindHi_PSA', fit_rate_par_name='PSA_production', modulation_bias_name='PSA_bias', active_prior=0.9, use_learned_structure=True, use_learned_modulation=False),
    Grows('distant_AdDep_BindLo', modulators=[Promotes('AR_signal'), Inhibits('Distant_burden')], name='distant_AdDep_BindLo_growth', fit_rate_par_name='growth_AdDep', modulation_bias_name='growth_bias', active_prior=0.95, use_learned_structure=True, use_learned_modulation=False),
    Destroys('distant_AdDep_BindLo', modulators=[Promotes('Engagement_BindLo'), Promotes('distant_Immune_stimulus')], name='distant_AdDep_BindLo_death', fit_rate_par_name='basal_loss', modulation_bias_name='death_bias', use_learned_structure=False, use_learned_modulation=False),
    Creates('distant_AdDep_BindLo', 'systemic.PSA_tumor', modulators=[Promotes('AR_signal')], name='distant_AdDep_BindLo_PSA', fit_rate_par_name='PSA_production', modulation_bias_name='PSA_bias', active_prior=0.9, use_learned_structure=True, use_learned_modulation=False),
    # AR-reactivated (ArReact) populations: growth and PSA follow AR_signal_ArReact
    Grows('distant_ArReact_BindHi', modulators=[Promotes('AR_signal_ArReact'), Inhibits('Distant_burden')], name='distant_ArReact_BindHi_growth', fit_rate_par_name='growth_ArReact', modulation_bias_name='growth_bias', active_prior=0.9, use_learned_structure=True, use_learned_modulation=False),
    Destroys('distant_ArReact_BindHi', modulators=[Promotes('Engagement_BindHi'), Promotes('distant_Immune_stimulus')], name='distant_ArReact_BindHi_death', fit_rate_par_name='basal_loss', modulation_bias_name='death_bias', use_learned_structure=False, use_learned_modulation=False),
    Creates('distant_ArReact_BindHi', 'systemic.PSA_tumor', modulators=[Promotes('AR_signal_ArReact')], name='distant_ArReact_BindHi_PSA', fit_rate_par_name='PSA_production', modulation_bias_name='PSA_bias', active_prior=0.9, use_learned_structure=True, use_learned_modulation=False),
    Grows('distant_ArReact_BindLo', modulators=[Promotes('AR_signal_ArReact'), Inhibits('Distant_burden')], name='distant_ArReact_BindLo_growth', fit_rate_par_name='growth_ArReact', modulation_bias_name='growth_bias', active_prior=0.9, use_learned_structure=True, use_learned_modulation=False),
    Destroys('distant_ArReact_BindLo', modulators=[Promotes('Engagement_BindLo'), Promotes('distant_Immune_stimulus')], name='distant_ArReact_BindLo_death', fit_rate_par_name='basal_loss', modulation_bias_name='death_bias', use_learned_structure=False, use_learned_modulation=False),
    Creates('distant_ArReact_BindLo', 'systemic.PSA_tumor', modulators=[Promotes('AR_signal_ArReact')], name='distant_ArReact_BindLo_PSA', fit_rate_par_name='PSA_production', modulation_bias_name='PSA_bias', active_prior=0.9, use_learned_structure=True, use_learned_modulation=False),
    Grows('distant_ArIndiff_BindHi', modulators=[Inhibits('Distant_burden')], name='distant_ArIndiff_BindHi_growth', fit_rate_par_name='growth_ArIndiff', modulation_bias_name='growth_bias', active_prior=0.8, use_learned_structure=True, use_learned_modulation=False),
    Destroys('distant_ArIndiff_BindHi', modulators=[Promotes('Engagement_BindHi'), Promotes('distant_Immune_stimulus')], name='distant_ArIndiff_BindHi_death', fit_rate_par_name='basal_loss', modulation_bias_name='death_bias', use_learned_structure=False, use_learned_modulation=False),
    Creates('distant_ArIndiff_BindHi', 'systemic.PSA_tumor', modulators=[Promotes('AR_signal')], name='distant_ArIndiff_BindHi_PSA', fit_rate_par_name='PSA_production', modulation_bias_name='PSA_bias_ArIndiff', active_prior=0.9, use_learned_structure=True, use_learned_modulation=False),
    Grows('distant_ArIndiff_BindLo', modulators=[Inhibits('Distant_burden')], name='distant_ArIndiff_BindLo_growth', fit_rate_par_name='growth_ArIndiff', modulation_bias_name='growth_bias', active_prior=0.8, use_learned_structure=True, use_learned_modulation=False),
    Destroys('distant_ArIndiff_BindLo', modulators=[Promotes('Engagement_BindLo'), Promotes('distant_Immune_stimulus')], name='distant_ArIndiff_BindLo_death', fit_rate_par_name='basal_loss', modulation_bias_name='death_bias', use_learned_structure=False, use_learned_modulation=False),
    Creates('distant_ArIndiff_BindLo', 'systemic.PSA_tumor', modulators=[Promotes('AR_signal')], name='distant_ArIndiff_BindLo_PSA', fit_rate_par_name='PSA_production', modulation_bias_name='PSA_bias_ArIndiff', active_prior=0.9, use_learned_structure=True, use_learned_modulation=False),
    Creates('Total_burden', 'Local_androgen', name='intratumoral_androgen_support', use_learned_structure=False, use_learned_modulation=False),
    Destroys('Local_androgen', name='local_androgen_turnover', active_prior=0.95, use_learned_structure=True, use_learned_modulation=False),
    # immune pools: burden-promoted recruitment from outside the modeled tumor and first-order turnover, one pair of pools per location
    Sources('local_CTL', modulators=[Promotes('Local_burden')], name='local_CTL_recruitment', fit_rate_par_name='CTL_recruitment', modulation_bias_name='CTL_recruitment_bias', active_prior=0.8, use_learned_structure=True, use_learned_modulation=False),
    Destroys('local_CTL', name='local_CTL_turnover', fit_rate_par_name='CTL_turnover', active_prior=0.95, use_learned_structure=True, use_learned_modulation=False),
    Sources('distant_CTL', modulators=[Promotes('Distant_burden')], name='distant_CTL_recruitment', fit_rate_par_name='CTL_recruitment', modulation_bias_name='CTL_recruitment_bias', active_prior=0.8, use_learned_structure=True, use_learned_modulation=False),
    Destroys('distant_CTL', name='distant_CTL_turnover', fit_rate_par_name='CTL_turnover', active_prior=0.95, use_learned_structure=True, use_learned_modulation=False),
    Sources('local_Suppressive', modulators=[Promotes('Local_burden')], name='local_Suppressive_recruitment', fit_rate_par_name='Suppressive_recruitment', modulation_bias_name='Suppressive_recruitment_bias', active_prior=0.8, use_learned_structure=True, use_learned_modulation=False),
    Destroys('local_Suppressive', name='local_Suppressive_turnover', fit_rate_par_name='Suppressive_turnover', active_prior=0.95, use_learned_structure=True, use_learned_modulation=False),
    Sources('distant_Suppressive', modulators=[Promotes('Distant_burden')], name='distant_Suppressive_recruitment', fit_rate_par_name='Suppressive_recruitment', modulation_bias_name='Suppressive_recruitment_bias', active_prior=0.8, use_learned_structure=True, use_learned_modulation=False),
    Destroys('distant_Suppressive', name='distant_Suppressive_turnover', fit_rate_par_name='Suppressive_turnover', active_prior=0.95, use_learned_structure=True, use_learned_modulation=False),
    # Drug Classes
    InhibitoryDrugClass(['intratumoral_androgen_support'], {'Abiraterone': 1.0}, active_prior=1.0, sign_confidence=1.0),
    DepletingDrugClass('local_AdDep_BindHi', TAXANE_KDS),
    DepletingDrugClass('local_AdDep_BindLo', TAXANE_KDS),
    DepletingDrugClass('local_ArReact_BindHi', TAXANE_KDS),
    DepletingDrugClass('local_ArReact_BindLo', TAXANE_KDS),
    DepletingDrugClass('local_ArIndiff_BindHi', TAXANE_KDS),
    DepletingDrugClass('local_ArIndiff_BindLo', TAXANE_KDS),
    DepletingDrugClass('distant_AdDep_BindHi', TAXANE_KDS),
    DepletingDrugClass('distant_AdDep_BindLo', TAXANE_KDS),
    DepletingDrugClass('distant_ArReact_BindHi', TAXANE_KDS),
    DepletingDrugClass('distant_ArReact_BindLo', TAXANE_KDS),
    DepletingDrugClass('distant_ArIndiff_BindHi', TAXANE_KDS),
    DepletingDrugClass('distant_ArIndiff_BindLo', TAXANE_KDS),
]

tumor = Compartment(
    'tumor',
    tumor_species_list,
    tumor_rules,
    explicit_par_names=tumor_explicit_pop_par_names,
    user_par_decls=tumor_user_par_decls,
)


COMPARTMENTS = [systemic, tumor]


# ---- PK: stage-constant normalized exposures ----

CavgPKModule(['JNJ_6143'], ['tumor'], map_drug_units={'JNJ_6143': 'dimensionless'})
CavgPKModule(['ADT'], ['systemic'], map_drug_units={'ADT': 'dimensionless'})
CavgPKModule(['Enzalutamide'], ['tumor'], map_drug_units={'Enzalutamide': 'dimensionless'})
CavgPKModule(['Abiraterone'], ['systemic', 'tumor'], map_drug_units={'Abiraterone': 'dimensionless'})
CavgPKModule(['Docetaxel'], ['tumor'], map_drug_units={'Docetaxel': 'dimensionless'})
CavgPKModule(['Cabazitaxel'], ['tumor'], map_drug_units={'Cabazitaxel': 'dimensionless'})
CavgPKModule(['PD1_blockade'], ['tumor'], map_drug_units={'PD1_blockade': 'dimensionless'})


# ---- Explicit algebraics ----

AlgebraicCalculator()
