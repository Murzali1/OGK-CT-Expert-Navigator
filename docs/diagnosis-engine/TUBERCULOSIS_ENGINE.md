# Tuberculosis Diagnostic Engine
**Version:** 1.0  
**Date:** 2026-06-21  
**Status:** Production Ready

---

## Overview

The Tuberculosis Diagnostic Engine detects and differentiates tuberculosis patterns in chest CT imaging. TB is a complex disease with multiple radiological presentations ranging from acute infection to chronic fibrotic changes.

## Clinical Context

### Definition
Tuberculosis (TB) is a chronic infectious disease caused by Mycobacterium tuberculosis with multiple radiological manifestations depending on:
- Disease stage (acute vs chronic)
- Patient immunity (immunocompetent vs immunocompromised)
- Disease activity (active vs post-treatment)
- Location (pulmonary vs extrapulmonary)

### Radiological Hallmarks
1. **Consolidation** — Acute alveolar filling
2. **Cavitation** — Pathognomonic for TB when present
3. **Apical Predominance** — Typical TB distribution
4. **Tree-in-Bud Pattern** — Endobronchial spread
5. **Lymphadenopathy** — Hilar/mediastinal nodes
6. **Fibrosis** — Late-stage chronic changes

### Clinical Features
- Insidious onset (weeks to months)
- Productive cough with hemoptysis
- Low-grade fever (afternoon spikes)
- Night sweats, weight loss
- Constitutional symptoms
- Risk factors: malnutrition, immunosuppression, close contact

### TB Epidemiology
- 10M new cases/year globally
- ~1.3M deaths/year
- Higher prevalence in endemic regions (Africa, Asia, India)
- Geographic/socioeconomic variation in prevalence

---

## Supported TB Presentations

### 1. Active Pulmonary Tuberculosis

#### Clinical Definition
Acute or subacute TB with active pulmonary involvement, typically recent infection or reactivation.

#### Radiological Features
- **Consolidation:** Acute alveolar filling, often multifocal
- **Apical-Posterior Distribution:** Upper lobes, apical segments
- **Cavitation:** Central necrosis with air-fluid level (if present)
- **Bronchial Spread:** Tree-in-bud pattern indicating endobronchial involvement
- **Lymphadenopathy:** Hilar/mediastinal nodes, often with necrosis

#### Required Pattern Combination
```
Required: [cavitation OR consolidation] + apical_predominance
Major: [tree_in_bud_nodules, hilar_lymphadenopathy_necrotic]
Forbidden: [honeycombing, extensive_traction_bronchiectasis]
```

#### Differential Diagnoses
- Community-acquired pneumonia (CAP) — typically not apical, more acute
- Fungal infection — cavitation present but different distribution
- Organizing pneumonia — consolidation but different distribution
- Lung cancer — nodules/masses but different characteristics

#### Confidence Scoring
- **High (>85%):** Cavitation + apical distribution + tree-in-bud
- **Good (70-85%):** Consolidation + apical + tree-in-bud
- **Acceptable (50-70%):** Consolidation + apical distribution alone
- **Needs work (<50%):** Atypical presentation or incomplete findings

---

### 2. Post-TB Fibrotic Changes

#### Clinical Definition
Chronic sequelae after TB treatment, characterized by fibrotic remodeling and loss of lung tissue.

#### Radiological Features
- **Reticulation:** Chronic fibrotic changes
- **Traction Bronchiectasis:** Bronchial dilation from fibrosis
- **Apical-Posterior Fibrosis:** Upper lobe predominance (TB scars)
- **Loss of Volume:** Apical scarring with volume loss
- **Pleural Thickening:** Often associated
- **Cavitation:** May persist or resolve

#### Required Pattern Combination
```
Required: [reticulation + apical_predominance]
Major: [traction_bronchiectasis, pleural_thickening]
Forbidden: [honeycombing, extensive_ground_glass]
Clinical: [chronic_presentation, history_of_TB]
```

#### Differential Diagnoses
- Fibrotic UIP — different distribution, honeycombing more common
- Occupational pneumoconiosis — different exposure history
- NSIP — different pattern characteristics
- Aspergilloma — fungal ball in TB cavity (different finding)

#### Confidence Scoring
- **High (>85%):** Apical fibrosis + traction + known TB history
- **Good (70-85%):** Apical fibrosis + traction + apical distribution
- **Acceptable (50-70%):** Apical reticulation alone
- **Needs work (<50%):** Reticulation without apical predisposition

---

### 3. Endobronchial Spread Tuberculosis

#### Clinical Definition
TB with active involvement of small airways and bronchioles, indicating progression through bronchial system.

#### Radiological Features
- **Tree-in-Bud Pattern:** Centrilobular small nodules with branching (hallmark)
- **Consolidation:** Often surrounding affected airways
- **Apical Distribution:** Upper/middle lobes typically
- **Centrilobular Distribution:** Around airways
- **Air Trapping:** From bronchiolar obstruction

#### Required Pattern Combination
```
Required: [tree_in_bud_nodules, apical_predominance]
Major: [consolidation, centrilobular_distribution]
Forbidden: [honeycombing, extensive_fibrosis]
Clinical: [recent_symptom_onset, active_disease]
```

#### Differential Diagnoses
- Follicular bronchiolitis — nodules but different clinical context
- Hypersensitivity pneumonitis — tree-in-bud but different features
- Viral pneumonia — acute but typically without apical predilection
- Aspiration pneumonia — consolidation but different distribution

#### Confidence Scoring
- **High (>85%):** Tree-in-bud + apical + consolidation
- **Good (70-85%):** Tree-in-bud + apical with centrilobular distribution
- **Acceptable (50-70%):** Centrilobular pattern alone
- **Needs work (<50%):** Unclear pattern or incomplete findings

---

### 4. Cavitary Tuberculosis

#### Clinical Definition
TB with central necrosis and cavitation, typically indicating advanced or inadequately treated disease.

#### Radiological Features
- **Cavitation:** Central necrotic cavity with air-fluid level
- **Thick Wall:** Irregular cavitary wall (TB characteristic)
- **Surrounding Consolidation:** Surrounding inflammation
- **Apical Location:** Upper lobes, posterior segments
- **Satellite Lesions:** Small nodules around main cavity
- **Pleural Involvement:** Thickening or effusion possible

#### Required Pattern Combination
```
Required: [cavitation + apical_predominance]
Major: [consolidation_surrounding, thick_walled_cavity]
Forbidden: [honeycombing, central_lucency_only]
Critical: [high_infectivity, need_respiratory_precautions]
```

#### Differential Diagnoses
- Lung cancer — thick-walled cavity but older patient, smoking history
- Fungal infection (histoplasmosis, coccidioidomycosis) — cavitation but different distribution
- Lung abscess — cavitation with fluid level but toxic presentation
- Emphysematous bullae — lucency but no thick wall, no surrounding consolidation

#### Confidence Scoring
- **High (>85%):** Cavitation + apical + thick wall + consolidation
- **Good (70-85%):** Cavitation + apical + consolidation
- **Acceptable (50-70%):** Cavitation alone with apical location
- **Needs work (<50%):** Cavitation without characteristic TB features

---

## TB Diagnostic Algorithm

### Step 1: Identify Distribution
```
IF apical_predominance THEN → TB likely
ELSE IF basilar_predominance THEN → TB unlikely (consider CAP, aspiration)
ELSE IF diffuse THEN → TB possible (miliary or advanced)
```

### Step 2: Identify Key Pattern
```
IF cavitation THEN → TB highly likely (with apical = definite_tb_cavitary)
ELSE IF tree_in_bud_nodules THEN → TB likely (endobronchial spread)
ELSE IF consolidation THEN → TB possible (active disease)
ELSE IF reticulation + apical THEN → TB possible (post-TB fibrosis)
```

### Step 3: Assess Disease Activity
```
IF (consolidation OR cavitation OR tree_in_bud) + recent_symptoms THEN → active_tb
ELSE IF (reticulation OR traction) + chronic_presentation THEN → post_tb_fibrosis
ELSE IF honeycombing OR extensive_fibrosis THEN → advanced_fibrosis (not TB)
```

### Step 4: Identify Complicating Features
```
IF pleural_effusion THEN → TB pleuritis
IF lymphadenopathy + cavitation THEN → active disease
IF air_trapping THEN → endobronchial obstruction
```

---

## Syndrome Definitions

### 1. pulmonary_tb_cavitary
**Indicators:** cavitation + apical + consolidation ± tree-in-bud
**Confidence:** High
**Urgency:** High (infectious, needs isolation)
**Next Steps:** Confirm sputum smear, start anti-TB therapy

### 2. pulmonary_tb_noncavitary
**Indicators:** consolidation + apical + tree-in-bud (no cavitation)
**Confidence:** Good
**Urgency:** High (active disease)
**Next Steps:** Sputum culture, TB drug susceptibility testing

### 3. tb_endobronchial_spread
**Indicators:** tree-in-bud + centrilobular + apical + consolidation
**Confidence:** Good
**Urgency:** High (active, potentially multidrug-resistant)
**Next Steps:** Airway assessment, endoscopy consideration

### 4. post_tb_fibrotic_changes
**Indicators:** reticulation + apical + traction_bronchiectasis (no active consolidation)
**Confidence:** Moderate (requires clinical history)
**Urgency:** Low (chronic sequelae, not active)
**Next Steps:** Assess for reactivation, monitor for fungal complications

### 5. tb_miliary
**Indicators:** diffuse miliary_nodules (1-2mm) throughout lungs
**Confidence:** High
**Urgency:** Critical (disseminated disease)
**Next Steps:** Urgent anti-TB therapy, evaluate for CNS involvement

### 6. tb_lymphadenitis
**Indicators:** hilar/mediastinal_lymphadenopathy_necrotic ± consolidation
**Confidence:** Good (if necrotic)
**Urgency:** High
**Next Steps:** TB workup, assess for mediastinal compression

---

## Integration with Workflow Engine

### Question Engine Interaction
The Question Engine should prioritize questions about:
1. **Geographic context:** TB prevalence in region/country
2. **Apical distribution:** Is pattern in upper lobes?
3. **Cavitation:** Presence/absence critical
4. **Lymph nodes:** Hilar/mediastinal involvement
5. **Duration:** Acute vs chronic presentation

### Syndrome Engine Interaction
Syndrome detection triggers on:
- **Required:** Apical_predominance OR cavitation
- **Major:** Tree_in_bud_nodules, hilar_lymphadenopathy_necrotic, consolidation
- **Forbidden:** Honeycombing, diffuse_centrilobular_nodules, pneumocystis_pattern

### Differential Engine Ranking
TB candidates suggested when:
1. Cavitation present with apical distribution (primary candidate)
2. Tree-in-bud + apical distribution detected
3. Consolidation + lymphadenopathy pattern matched
4. Chronic reticulation at apical location (post-TB)

### Report Engine Output
TB findings reported as:
- **Description:** Specific pattern (cavitation, tree-in-bud, fibrosis)
- **Distribution:** Apical/posterior predominance noted
- **Findings:** Associated lymphadenopathy, pleural involvement
- **Clinical significance:** Infectious status, urgency level

---

## Differential Diagnosis Logic

### TB vs Community-Acquired Pneumonia (CAP)
| Feature | TB | CAP |
|---------|----|----|
| Distribution | Apical/posterior | Any lobe |
| Onset | Insidious (weeks-months) | Acute (days) |
| Cavitation | Yes (25-45% cases) | Rare (<1%) |
| Tree-in-bud | Common | Uncommon |
| Pleural effusion | Common | Common |
| Lymphadenopathy | Common (TB) | Less common (CAP) |

**Decision Rule:** Apical distribution + cavitation → TB likely; diffuse consolidation → CAP likely

### TB vs Fungal Infection
| Feature | TB | Fungal |
|---------|----|----|
| Cavitation | Thick-walled | Thick or thin-walled |
| Geographic | Endemic regions | Specific endemic areas |
| Nodules | Tree-in-bud typical | Nodules around cavity (fungal ball) |
| Immunostatus | Any | Often immunocompromised |

**Decision Rule:** Thick-walled cavity + tree-in-bud + endemic region → TB likely

### TB vs Lung Cancer
| Feature | TB | Cancer |
|---------|----|----|
| Age | Any age | Typically >50 |
| Cavitation | Often central necrosis | Central lucency rare |
| Distribution | Upper lobe apical | Any location |
| Smoking | No direct link | Strong link |
| Lymph nodes | Yes, smaller | Yes, larger, no necrosis |

**Decision Rule:** Apical cavitation + young patient + endemic region → TB likely; peripheral nodule + smoking → cancer likely

---

## Red Flags & Critical Findings

### 🔴 EMERGENCY PRESENTATIONS
- **Massive hemoptysis:** TB with erosion into vessel
- **Tension pneumothorax:** TB with spontaneous pneumothorax
- **Miliary TB:** Acute hematogenous dissemination
- **TB meningitis:** Miliary + neuro symptoms

### ⚠️ CRITICAL FEATURES
- **Cavitation:** Indicates high infectivity
- **Endobronchial spread:** Risk of airway obstruction
- **Mediastinal involvement:** Risk of compression
- **Miliary pattern:** Indicates dissemination

### 🚨 AIRWAY CONCERNS
- **Tree-in-bud with air trapping:** Bronchiolar obstruction
- **Mediastinal lymphadenopathy:** Potential compression
- **Tubercle in bronchus:** Endoscopy may be needed

---

## Clinical Validation Cases

TB cases tested across severity spectrum:
- **Easy (5 cases):** Classic presentations (cavitary, obvious consolidation)
- **Moderate (5 cases):** Mixed features (some patterns present, not all)
- **Hard (5 cases):** Atypical or complex presentations

See: `clinical_validation/tb_cases.json` for complete validation set

---

## Performance Metrics

### Accuracy Targets
- **Cavitary TB:** >90% sensitivity (high infectious risk)
- **Active pulmonary:** >85% sensitivity (therapy needed)
- **Post-TB fibrosis:** >70% specificity (chronic, not active)
- **Overall TB recognition:** >80% sensitivity

### Confidence Levels
- **High confidence:** Cavitation + apical + tree-in-bud → Initiate TB workup
- **Moderate confidence:** Apical consolidation ± lymph → TB differential
- **Low confidence:** Reticulation + apical alone → Post-TB sequelae (uncertain)

---

## Limitations & Future Work

### Current Limitations
1. Cannot distinguish TB from fungal cavitation based on pattern alone (need clinical context)
2. Miliary TB detection depends on clarity of small nodules
3. Post-TB fibrosis indistinguishable from other chronic fibrotic diseases
4. Does not assess drug-resistant TB (imaging-based discrimination limited)

### Future Enhancements
1. Add temporal analysis (compare prior studies to assess progression/response)
2. Add clinical context integration (patient demographics, risk factors)
3. Add mycobacterial culture prediction (based on cavity characteristics)
4. Add complication detection (pneumothorax, aspergilloma, bronchopleural fistula)

---

## References

- CDC: Tuberculosis (TB) — Diagnosis, Treatment, Prevention
- American Thoracic Society — Diagnostic Standards and Classification of TB
- WHO: Global TB Report 2024
- Radiological Society of North America — RSNA TB Imaging Guidelines
- Fleischner Society — Glossary of Terms for Thoracic Imaging

---

## Integration Notes

- **Architecture Impact:** None (uses existing Syndrome/Question/Differential engines)
- **API Changes:** None (uses existing `/analyze` endpoint)
- **Database Changes:** None (JSON-only knowledge base)
- **Compatibility:** Fully backward-compatible with existing fibrotic ILD system

**Deployment Status:** ✅ Ready for production use via knowledge base files only

