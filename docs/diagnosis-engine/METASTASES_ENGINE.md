# PULMONARY METASTASES DIAGNOSTIC ENGINE
**Version:** 1.0  
**Status:** Knowledge Base Addition (Zero Code Changes)

---

## Overview

The Pulmonary Metastases Engine extends the OGK CT Expert Navigator with capability to detect and characterize secondary lung malignancies, representing spread of extrapulmonary cancers to the lungs. Metastases account for ~20-25% of lung nodules/masses encountered on imaging.

**Key Design Principle:** This engine recognizes **four distinct metastatic presentations** (multiple rounded nodules, miliary pattern, cavitating metastases, pleural involvement) using patterns to identify disseminated disease and assess disease burden.

---

## Pulmonary Metastases Clinical Spectrum

### Multiple Rounded Nodules
**Clinical Context:** Most common presentation of pulmonary metastases; reflects hematogenous dissemination.

**Radiological Findings:**
- Multiple nodules/nodules 5-30 mm (sometimes larger)
- **Rounded morphology** — smooth edges, no spiculation
- Predominantly peripheral and lower lobe distribution
- Bilateral involvement (often)
- Number variable: 2-3 to hundreds (depends on disease burden)
- Well-defined margins
- No cavitation (typically)
- Associated mediastinal adenopathy: Variable
- Pleural involvement: Possible

**Key Feature:** **Multiple rounded nodules + peripheral/bilateral distribution** — hallmark of metastatic disease

**Common Primary Cancers:**
- Breast cancer (most common)
- Colon cancer
- Melanoma
- Sarcoma
- Renal cell carcinoma
- Head and neck cancer

**Key Differentiators from Primary Lung Cancer:**
- **Multiple nodules** (vs. single or few in primary)
- **Smooth/rounded margins** (vs. spiculated in primary)
- **Symmetric/bilateral distribution** (vs. lobar in primary)
- **No associated parenchymal disease** (vs. fibrosis in primary)
- **Known primary cancer history** (clinical context)

**Management Implications:**
- Indicates advanced stage (M1 — metastatic disease)
- Resection of limited metastases sometimes considered
- Systemic chemotherapy primary treatment
- Poor prognosis (median survival months to 1-2 years depending on primary)

---

### Miliary Metastases
**Clinical Context:** Hematogenous dissemination with very small nodules (1-3 mm), acute presentation, highest disease burden.

**Radiological Findings:**
- Innumerable tiny nodules (1-3 mm)
- Diffuse distribution throughout both lungs
- "Miliary" pattern — resembles millet seeds
- Often appears as "ground glass" on chest X-ray
- Bilateral symmetric involvement
- Rapid progression/acute onset
- Associated lymphadenopathy possible
- May obscure normal lung architecture
- Pleural involvement possible

**Key Feature:** **Innumerable tiny nodules diffusely distributed** — indicates massive disease burden

**Common Primary Cancers:**
- Thyroid cancer (characteristic finding)
- Melanoma
- Breast cancer
- Lymphoma
- Sarcoma

**Key Differentiators from Miliary TB:**
- **Clinical presentation** (acute vs. indolent TB)
- **History of primary cancer** (TB has exposure history)
- **Associated lymphadenopathy pattern** (TB hilar-focused)
- **Cavitation absent** (TB may have cavities)
- **Response to treatment** (metastases respond to chemo, TB to antibiotics)

**Management Implications:**
- Indicates stage IV disease with maximal dissemination
- Very poor prognosis
- Palliative chemotherapy may be offered
- Median survival weeks to a few months

---

### Cavitating Metastases
**Clinical Context:** Rare presentation (~5% of metastases), indicates tumor necrosis within metastatic nodule.

**Radiological Findings:**
- Metastatic nodules/masses with central cavitation
- Cavity walls: Thin to thick
- Air-fluid levels possible
- Surrounding nodule often visible
- May be mistaken for primary lung cancer with cavitation
- Usually associated with other metastatic nodules
- Adenopathy may or may not be present

**Key Feature:** **Cavitation within metastatic nodule** — indicates necrosis in metastatic disease

**Common Primary Cancers with Cavitating Metastases:**
- Squamous cell cancers (head/neck, esophageal)
- Large cell carcinoma
- Sarcoma
- Colonic adenocarcinoma

**Key Differentiators from Primary Lung Cancer Cavitation:**
- **Multiple other nodules present** (suggests metastases, not primary)
- **Associated other metastatic features** (pleural disease, numerous nodules)
- **Smooth vs. irregular cavity walls** (metastases often thin-walled)
- **Known primary cancer history** (crucial clinical context)

**Management Implications:**
- Indicates advanced metastatic disease
- Cavity may risk secondary infection
- Resection rarely indicated (other disease present)
- Chemotherapy based on primary tumor type

---

### Pleural Metastases
**Clinical Context:** Direct invasion of pleura or pleural seeding, indicates advanced disease.

**Radiological Findings:**
- Pleural nodules (nodular thickening)
- Pleural effusion (often malignant)
- Pleural enhancement (post-contrast)
- Associated parenchymal metastases (usually present)
- Rib involvement possible
- Pericardial involvement possible
- Constrictive pattern possible (chronic)

**Key Feature:** **Pleural nodules/thickening with parenchymal metastases** — indicates pleural seeding

**Management Implications:**
- Indicates advanced stage (M1)
- Systemic chemotherapy primary
- Pleural drainage if symptomatic effusion
- Pleural biopsy for diagnosis confirmation
- Very poor prognosis

---

## Metastases Diagnostic Algorithm

```
PATIENT WITH LUNG NODULES/MASSES
│
├─► Multiple nodules present?
│   │
│   └─► YES
│       │
│       ├─► Number >10 and tiny (1-3 mm)?
│       │   │
│       │   └─► YES + diffuse bilateral?
│       │       └─► YES → MILIARY METASTASES
│       │
│       ├─► Number 2-10 nodules, 5-30 mm?
│       │   │
│       │   ├─► YES + rounded/smooth?
│       │   │   └─► YES → MULTIPLE ROUNDED NODULES
│       │   │
│       │   └─► Cavitation in nodules?
│       │       └─► YES → CAVITATING METASTASES
│       │
│       └─► Pleural involvement prominent?
│           └─► YES (pleural nodules, thickening)
│               └─► PLEURAL METASTASES
│
├─► Single mass/nodule?
│   │
│   └─► Consider PRIMARY LUNG CANCER (if risk factors)
│       Or benign if small/stable
│
└─► Known primary cancer history?
    └─► YES → High probability metastases (esp. if multiple nodules)
```

---

## Differential Diagnosis Features

| Feature | Metastases | Primary Lung Cancer | Benign Nodules | TB | Fungal |
|---------|-----------|-------------------|-----------------|-----|--------|
| **Number** | Multiple | Usually single | Variable | Single/few | Variable |
| **Morphology** | Rounded, smooth | Spiculated | Round, smooth | Ill-defined | Variable |
| **Distribution** | Bilateral, peripheral | Lobar | Random | Upper lobe | Varies |
| **Cavitation** | Rare | Occasional | No | Common | Possible |
| **Pleural** | Common | Occasional | No | Common | Rare |
| **Adenopathy** | Hilar/mediastinal | Hilar/mediastinal | No | Upper lobe | Mediastinal |

---

## Emergency Triggers & Critical Features

### High-Risk Presentations Requiring Urgent Evaluation:

1. **Massive Pleural Effusion**
   - Malignant pleural involvement
   - Dyspnea, hypoxia
   - → Urgent drainage, palliative care assessment

2. **Symptomatic Airway Involvement**
   - Large central metastasis occluding airway
   - Stridor, severe dyspnea
   - → Emergency airway management

3. **Pericardial Metastases with Tamponade**
   - Malignant pericardial effusion
   - Hemodynamic compromise
   - → Emergency pericardiocentesis, cardiology

4. **Miliary Metastases with Acute Hypoxia**
   - Massive disease burden
   - Acute respiratory failure
   - → ICU admission, urgent oncology consultation

5. **Spinal/Epidural Involvement**
   - Bone metastases with cord compression
   - Neurological symptoms
   - → Urgent MRI spine, neurosurgery

---

## Syndrome Definitions

### metastases_multiple_nodules
**Multiple rounded nodules indicating hematogenous dissemination**
- Confidence threshold: 80-90%
- Severity: High (stage IV disease)
- Key findings: Multiple 5-30 mm rounded nodules, bilateral distribution
- Clinical action: Staging completion, systemic chemotherapy, prognosis discussion

### metastases_miliary
**Innumerable tiny nodules diffusely distributed throughout lungs**
- Confidence threshold: 85-95%
- Severity: Critical (maximal disease burden)
- Key findings: Innumerable 1-3 mm nodules, symmetric bilateral, rapid onset
- Clinical action: Urgent oncology consultation, palliative care assessment

### metastases_cavitating
**Cavitation within metastatic nodule indicating tumor necrosis**
- Confidence threshold: 70-80%
- Severity: High (advanced disease)
- Key findings: Cavity within nodule + other metastatic nodules
- Clinical action: Infection exclusion, continued chemotherapy

### metastases_pleural
**Pleural nodularity or thickening with malignant effusion**
- Confidence threshold: 75-85%
- Severity: Critical (pleural dissemination)
- Key findings: Pleural nodules/thickening + parenchymal metastases
- Clinical action: Pleural biopsy, fluid cytology, drainage if symptomatic

---

## Pattern Utilization

### New Patterns (Oncology-Specific):

1. **mass** (NEW)
   - Large lesion >30 mm
   - Used for: cavitating metastases, large mass presentation

2. **multiple_nodules** (NEW)
   - Multiple 5-30 mm nodules
   - Used for: multiple rounded nodules, nodal pattern analysis
   - Critical for metastases detection

3. **spiculation** (NEW) — Not typically used for metastases
   - Metastases characteristically smooth (NOT spiculated)
   - Absence of spiculation helps differentiate from primary cancer

### Existing Patterns (Reused):

1. **pleural_effusion** & **pleural_thickening**
   - Existing patterns, reused for pleural metastases
   - Combined with nodular appearance

2. **hilar_lymphadenopathy** & **mediastinal_lymphadenopathy**
   - Existing patterns, reused for lymph node metastases assessment

---

## Integration Notes

**Zero Architecture Impact:**
- Uses existing syndrome trigger framework (Syndrome Engine)
- Rules loaded automatically via `src/data/rules/metastases_rules.json`
- New syndromes integrated via engine name mapping ("Metastases")
- No API changes required
- No workflow engine modifications needed

**Backward Compatibility:**
- Existing disease logic unaffected
- Pattern loading via glob() automatically includes new patterns
- No code generation or modification required

**Automatic System Integration:**
- System will automatically detect metastases_rules.json
- Syndrome Engine will parse and load 4 new syndromes
- Question Engine can reference patterns for follow-up questions
- Report Engine can generate bilingual reports

---

## Expected Validation Performance

| Syndrome | Cases | Expected Accuracy | Challenge Level |
|----------|-------|-------------------|-----------------|
| metastases_multiple_nodules | 3 easy | >85% | Low (classic presentation) |
| metastases_miliary | 2 moderate | >85% | Low-moderate (diffuse pattern clear) |
| metastases_cavitating | 2 hard | >60% | High (overlaps with primary cancer) |
| metastases_pleural | 3 hard | >65% | High (requires pleural involvement assessment) |

**Overall Expected:** >75% accuracy on metastases cases

---

## Known Limitations

1. **Cannot determine primary cancer type on imaging:** CT cannot identify source of metastases
2. **Cavitation overlap with primary cancer:** Both can cavitate; history essential
3. **Single metastasis vs primary cancer difficult:** Requires clinical context
4. **Pleural involvement assessment challenging:** Direct visualization limited
5. **Cannot assess treatment response definitively:** Size reduction not always reliable (necrotic nodules persist)
6. **Lymph node metastases vs reactive adenopathy:** Size criteria unreliable without metabolic imaging

---

**Engine Ready:** ✅ Knowledge base integration complete  
**Code Changes:** ✅ ZERO (JSON-only addition)  
**Architecture Impact:** ✅ ZERO  
**Status:** Ready for Syndrome Engine loading and clinical validation

