# SARCOIDOSIS DIAGNOSTIC ENGINE
**Version:** 1.0  
**Status:** Knowledge Base Addition (Zero Code Changes)

---

## Overview

The Sarcoidosis Engine extends the OGK CT Expert Navigator with capability to detect and stage pulmonary sarcoidosis, a multisystem granulomatous disease presenting with characteristic lymphadenopathy patterns and progressive pulmonary involvement.

**Key Design Principle:** This engine uses **existing radiological patterns** (hilar_lymphadenopathy, mediastinal_lymphadenopathy, reticulation, ground_glass) to identify four distinct sarcoidosis presentations, each requiring different clinical management and follow-up strategies.

---

## Sarcoidosis Clinical Spectrum

### Stage I: Asymptomatic Lymphadenopathy
**Clinical Context:** Early-stage disease, often discovered incidentally on imaging.

**Radiological Findings:**
- Bilateral hilar lymphadenopathy (symmetric, well-defined nodes)
- No parenchymal lung involvement
- Normal lung periphery
- Absence of pleural involvement

**Key Feature:** **Lymphadenopathy-only presentation** — the most common initial presentation (40-50% of sarcoidosis patients)

**Management Implications:**
- Monitor for progression to Stage II
- Consider systemic involvement screening (ACE levels, calcium)
- Often requires no treatment if asymptomatic
- Follow-up imaging in 6-12 months

---

### Stage II: Lymphadenopathy with Parenchymal Disease
**Clinical Context:** Progressive disease with pulmonary involvement developing.

**Radiological Findings:**
- Bilateral hilar lymphadenopathy (persistent/progressive)
- Associated mediastinal lymphadenopathy
- Parenchymal involvement:
  - Ground-glass opacities (early inflammation)
  - Centrilobular nodules (granulomatous infiltration)
  - Reticulation (interstitial involvement)
  - Nodular consolidation (more advanced)
- Upper/mid lobe predominance typical
- Pleural involvement possible

**Key Features:**
- **Combination of lymph node enlargement + parenchymal pattern** — represents active pulmonary disease
- Ground glass with preserved vasculature (vs. infection/edema)
- Nodules often centrilobular (vs. subpleural in other conditions)

**Management Implications:**
- High likelihood of symptomatic disease (cough, dyspnea)
- Consider systemic corticosteroid therapy
- More intensive monitoring required
- Pulmonary function testing indicated
- Risk of progression to pulmonary fibrosis

---

### Stage III: Progressive Fibrosis (Nodal Regression)
**Clinical Context:** Advanced disease with resolution of lymphadenopathy but progressive parenchymal fibrosis.

**Radiological Findings:**
- **Absence or regression of hilar/mediastinal lymphadenopathy** (key finding)
- Progressive fibrotic changes:
  - Extensive reticulation
  - Traction bronchiectasis
  - Architectural distortion
  - Possible honeycombing (end-stage)
- Upper lobe predominance (typical sarcoid distribution)
- Progressive loss of lung volume

**Key Feature:** **Fibrosis without lymphadenopathy** — diagnostic challenge requiring careful history correlation

**Management Implications:**
- High risk for progressive pulmonary fibrosis
- Requires long-term immunosuppressive therapy
- Significant respiratory compromise expected
- Transplant consideration in advanced cases
- High mortality risk if untreated

---

### Fibrotic Sarcoidosis (Advanced Stage III)
**Clinical Context:** End-stage pulmonary sarcoidosis with irreversible architectural distortion.

**Radiological Findings:**
- Extensive upper lobe fibrosis with honeycombing
- Advanced traction bronchiectasis
- Significant architectural distortion
- Bullae formation possible
- Complete loss of normal lung architecture
- Pulmonary hypertension changes (if present)

**Key Feature:** **Irreversible fibrotic transformation** — cannot be reversed with immunosuppression alone

**Management Implications:**
- Palliative care focus
- Lung transplant only definitive option
- Very high morbidity/mortality
- Opportunistic infection risk (aspergilloma formation common)
- Requires aggressive pulmonary hypertension management

---

## Sarcoidosis Diagnostic Algorithm

```
PATIENT PRESENTATION WITH LYMPHADENOPATHY
│
├─► Bilateral hilar + mediastinal adenopathy? 
│   │
│   └─► YES
│       │
│       ├─► Parenchymal findings present?
│       │   │
│       │   ├─► NO → STAGE I (lymphadenopathy-only)
│       │   │
│       │   └─► YES (ground glass, nodules, reticulation, consolidation)
│       │       │
│       │       ├─► Early/active pattern? → STAGE II (active sarcoidosis)
│       │       │
│       │       └─► Fibrotic pattern? → STAGE III (progressive fibrosis)
│       │
│       ├─► Upper lobe predominant fibrosis without nodes?
│       │   └─► YES → STAGE III (nodal regression with fibrosis)
│       │
│       └─► Extensive honeycombing + architectural distortion?
│           └─► YES → FIBROTIC SARCOIDOSIS (end-stage)
│
└─► Unilateral adenopathy or atypical distribution?
    └─► Consider alternative diagnosis (TB, lymphoma, infection)
```

---

## Differential Diagnosis Features

| Feature | Sarcoidosis | TB | Lymphoma | Silicosis |
|---------|-------------|-----|----------|-----------|
| **Lymphadenopathy** | Bilateral, symmetric | Often unilateral | Variable, can be massive | Bilateral |
| **Cavitation** | Rare | Common | Rare | No |
| **Centrilobular nodules** | Common | Rare | Can occur | No |
| **Upper lobe fibrosis** | Common | Can occur | Rare | Yes (eggshell pattern) |
| **Pleural involvement** | Uncommon | Common | Variable | No |
| **Calcification** | Rare (eggshell) | Common | Rare | Yes (punctate) |
| **Timeline** | Gradual over months | Acute/subacute | Variable | Years to decades |

---

## Emergency Triggers & Critical Features

### High-Risk Presentations Requiring Urgent Evaluation:

1. **Massive Mediastinal Adenopathy**
   - Superior vena cava obstruction risk
   - Airway compression symptoms
   - → Urgent CT with 3D reconstruction, consider interventional radiology

2. **Acute Pulmonary Deterioration**
   - Rapid progression of ground glass/consolidation
   - Respiratory distress
   - → Cor pulmonale risk, urgent PFT, consider ICU monitoring

3. **Hypercalcemia (Systemic)**
   - Clinical symptoms: altered mental status, arrhythmias
   - Imaging finding: nodules with calcification
   - → Immediate calcium level check, hydration, corticosteroids

4. **Pleural Involvement with Effusion**
   - Sarcoid pleural disease uncommon but serious
   - Large effusion with dyspnea
   - → Thoracentesis, pleural biopsy, drainage consideration

5. **Neurological Signs (Neurosarcoidosis)**
   - Cranial nerve palsy (facial nerve common)
   - Meningitis signs
   - → Lumbar puncture, brain MRI, immediate neuroimaging

---

## Syndrome Definitions

### sarcoidosis_stage_1
**Bilateral hilar lymphadenopathy without parenchymal involvement**
- Confidence threshold: 80-85%
- Severity: Low (asymptomatic often)
- Required for diagnosis: Bilateral hilar adenopathy + absence of parenchymal disease
- Clinical action: Follow-up imaging, systemic screening

### sarcoidosis_stage_2
**Lymphadenopathy with active parenchymal inflammation**
- Confidence threshold: 75-80%
- Severity: Moderate (symptomatic likely)
- Required for diagnosis: Bilateral adenopathy + parenchymal findings (ground glass, nodules, centrilobular pattern)
- Clinical action: Consider corticosteroid therapy, PFT baseline

### sarcoidosis_stage_3
**Progressive fibrosis with lymph node regression**
- Confidence threshold: 60-70%
- Severity: High (progressive disease)
- Required for diagnosis: Upper lobe fibrosis + reticulation without active lymphadenopathy
- Clinical action: Long-term immunosuppression, transplant assessment

### sarcoidosis_fibrotic
**End-stage irreversible fibrosis**
- Confidence threshold: 75-85%
- Severity: Critical (end-stage disease)
- Required for diagnosis: Honeycombing + architectural distortion + advanced fibrosis
- Clinical action: Transplant consultation, palliative care

---

## Pattern Utilization

### Primary Patterns Used:
1. **hilar_lymphadenopathy** 
   - Core finding for Stages I, II
   - Must be bilateral to support sarcoidosis diagnosis
   - Symmetric appearance favors sarcoidosis over malignancy

2. **mediastinal_lymphadenopathy**
   - Supportive in Stages I, II, III
   - Prognostic significance in progression assessment
   - Eggshell calcification pattern highly specific for sarcoidosis

3. **ground_glass**
   - Active inflammatory phase marker
   - Stage II defining feature
   - Preserved vasculature helps differentiate from infection

4. **centrilobular_nodules**
   - Highly specific for sarcoidosis (vs. subpleural in other disease)
   - Stage II characteristic finding
   - Can indicate disease activity

5. **reticulation**
   - Progressive fibrosis marker
   - Critical for Stage III identification
   - Indicates transition from active to chronic disease

---

## Integration Notes

**Zero Architecture Impact:**
- Uses existing syndrome trigger framework (Syndrome Engine)
- Rules loaded automatically via `src/data/rules/sarcoidosis_rules.json`
- New syndromes integrated via engine name mapping ("Sarcoidosis")
- No API changes required
- No workflow engine modifications needed

**Backward Compatibility:**
- Existing UIP, TB, pleural disease logic unaffected
- Pattern loading via glob() automatically includes new rules
- No code generation or modification required

**Automatic System Integration:**
- System will automatically detect sarcoidosis_rules.json
- Syndrome Engine will parse and load 4 new syndromes
- Question Engine can reference patterns for follow-up questions
- Report Engine can generate bilingual (English/Russian) reports

---

## Expected Validation Performance

| Syndrome | Cases | Expected Accuracy | Challenge Level |
|----------|-------|-------------------|-----------------|
| sarcoidosis_stage_1 | 3 easy | >85% | Low (clear lymphadenopathy-only pattern) |
| sarcoidosis_stage_2 | 4 moderate | >75% | Moderate (lymph nodes + parenchymal findings) |
| sarcoidosis_stage_3 | 2 hard | >60% | High (fibrosis without lymphadenopathy) |
| sarcoidosis_fibrotic | 1 hard | >50% | Very high (end-stage, overlaps with IPF) |

**Overall Expected:** >72% accuracy on sarcoidosis cases

---

## Known Limitations

1. **Cannot distinguish sarcoidosis from chronic HP:** Both present with centrilobular nodules and reticulation; requires clinical history and exposure assessment
2. **Stage III overlap with IPF:** Progressive fibrosis patterns similar; clinical context essential
3. **Systemic involvement not visible on CT:** Cardiac, neurological, ocular sarcoidosis require other imaging/testing
4. **Cannot quantify disease activity:** ACE levels, 18F-FDG uptake on PET better markers than CT patterns
5. **Eggshell calcification rare on CT:** Often only visible on chest X-ray; limits specificity for advanced disease
6. **Cannot predict prognosis:** 90% spontaneous remission possible; imaging cannot distinguish self-limited from progressive disease

---

**Engine Ready:** ✅ Knowledge base integration complete  
**Code Changes:** ✅ ZERO (JSON-only addition)  
**Architecture Impact:** ✅ ZERO  
**Status:** Ready for Syndrome Engine loading and clinical validation

