# LUNG CANCER DIAGNOSTIC ENGINE
**Version:** 1.0  
**Status:** Knowledge Base Addition (Zero Code Changes)

---

## Overview

The Lung Cancer Engine extends the OGK CT Expert Navigator with capability to detect and characterize primary lung malignancies, the most common type of thoracic cancer with variable presentations depending on tumor location, histology, and stage.

**Key Design Principle:** This engine recognizes **five distinct primary lung cancer presentations** (peripheral, central, cavitating, pleural invasion, nodal spread) using new and existing patterns to identify malignancy features and assess disease extent and resectability.

---

## Primary Lung Cancer Clinical Spectrum

### Peripheral Lung Cancer
**Clinical Context:** Lesions in outer third of lung, often adenocarcinoma histology, may be incidentally discovered.

**Radiological Findings:**
- Nodular or mass opacity in lung periphery (outer third)
- Size: Typically 1.5-4 cm at presentation (or larger if symptomatic)
- Margins: Variable (smooth, lobulated, irregular, spiculated)
- Spiculation: Radiating strands indicate desmoplastic reaction (high specificity for malignancy)
- Air bronchograms: May be present (indicates central cavitation or central airway involvement)
- Pleural involvement: Possible if abutting pleura
- Associated atelectasis: May indicate airway involvement
- Mediastinal adenopathy: Often absent at early stages

**Key Feature:** **Peripheral lesion + spiculation** — hallmark of malignancy, high specificity

**Key Differentiators from Benign:**
- **Spiculation present** (benign nodules usually smooth)
- **Irregular/lobulated margins** (benign typically smooth)
- **Size >20 mm** (high malignancy likelihood)
- **Growth on serial imaging** (benign usually stable)

**Management Implications:**
- Likely resectable if no pleural involvement/adenopathy
- Lobectomy primary treatment option
- Excellent prognosis if completely resected (Stage IA)
- PET-CT essential for staging

---

### Central Lung Cancer
**Clinical Context:** Lesions within 2 cm of carina, often squamous cell or small cell histology, presents with airway symptoms.

**Radiological Findings:**
- Mass centered in main bronchi or lobar bronchi
- Bronchial wall thickening (>3 mm abnormal)
- Airway obstruction with post-obstructive consolidation/atelectasis
- Tumor narrowing lumen (visible as irregular mass)
- Often symmetric, minimal pleural involvement initially
- Associated hilar lymphadenopathy (frequent)
- Mediastinal invasion possible (extends resectability risk)
- Superior vena cava involvement possible

**Key Feature:** **Central endobronchial mass causing airway obstruction** — indicates central tumor location

**Key Differentiators:**
- **Airway obstruction pattern** (vs. peripheral lesion)
- **Associated atelectasis** (distal to obstruction)
- **Hilar location** (vs. peripheral)
- **Rapid clinical presentation** (airway obstruction symptoms)

**Management Implications:**
- High surgical risk (mediastinal invasion assessment critical)
- Chemotherapy/radiation often primary (vs. surgery)
- Airway stenting may be needed for symptom relief
- Worse prognosis than peripheral (central lesions more advanced)

---

### Cavitating Lung Cancer
**Clinical Context:** Tumor with central necrosis creating air-filled cavity, often squamous cell type, rare presentation (<5% of lung cancer).

**Radiological Findings:**
- Mass with central cavitation/necrosis
- Cavity walls: Thick (>4 mm), irregular
- Air-fluid level: May be present
- Surrounding consolidation/mass
- Associated pleural involvement possible
- Mediastinal/hilar adenopathy present
- Often in upper lobes
- Secondary infection risk (cavity infections)

**Key Feature:** **Thick-walled cavity in mass** — indicates malignant necrosis (not infectious cavitation)

**Key Differentiators from TB/Infection:**
- **Thick irregular cavity walls** (TB often thin-walled, smooth)
- **Associated pleural thickening** (suggests malignancy)
- **Hilar/mediastinal adenopathy** (TB has more selective patterns)
- **Clinical history** (smoking, no infectious symptoms)
- **Rapid development** (TB more indolent)

**Management Implications:**
- Resectability assessment critical (pleural/mediastinal involvement)
- Higher stage disease (cavitation indicates advanced)
- Secondary infection risk requires monitoring
- Pneumothorax risk if cavitation ruptures

---

### Pleural Invasion
**Clinical Context:** Tumor extending to visceral pleura or beyond, critical for staging and resectability.

**Radiological Findings:**
- Tumor abutting or invading pleura
- Pleural thickening at tumor site
- Pleural effusion (may be malignant)
- Pleural nodules (direct invasion)
- Loss of normal fat planes (mediastinal invasion)
- Rib involvement (direct invasion)
- Pericardial involvement possible
- T4 disease indicator (generally unresectable)

**Key Feature:** **Pleural thickening/nodules adjacent to tumor** — indicates pleural involvement

**Management Implications:**
- Renders most tumors unresectable (T4)
- Chemotherapy or chemoradiation primary treatment
- Poor prognosis (advanced stage)
- May still be amenable to multimodal therapy

---

### Nodal Spread
**Clinical Context:** Involvement of regional and distant lymph nodes, critical staging information.

**Radiological Findings:**
- Hilar lymphadenopathy (N1) — ipsilateral hilar nodes
- Mediastinal lymphadenopathy (N2/N3) — ipsilateral mediastinal or contralateral nodes
- Node size >1 cm (short axis) suspicious for involvement
- Contralateral mediastinal or hilar nodes (N3 — very poor prognosis)
- Distant metastatic nodes outside thorax (M1a)

**Key Feature:** **Lymph node enlargement with primary tumor** — indicates nodal metastases

**Key Differentiators:**
- **Node size and appearance** (>1 cm, round, enhanced post-contrast)
- **Associated primary tumor** (confirms nodal spread vs. isolated adenopathy)
- **Location pattern** (follows lymphatic pathways)

**Management Implications:**
- Node staging determines treatment approach
- N0-N1: Surgery possible
- N2: Limited surgery, usually requires induction chemotherapy
- N3: Generally inoperable, chemoradiation
- Requires PET-CT for metabolic confirmation

---

## Lung Cancer Diagnostic Algorithm

```
PATIENT WITH LUNG LESION
│
├─► Size >20 mm?
│   │
│   └─► YES
│       │
│       ├─► Peripheral location (outer lung third)?
│       │   │
│       │   ├─► YES + spiculation?
│       │   │   └─► YES → PERIPHERAL LUNG CANCER
│       │   │
│       │   └─► Pleural abutment/thickening?
│       │       └─► YES → PLEURAL INVASION
│       │
│       ├─► Central location (hilar/mediastinal)?
│       │   │
│       │   └─► YES + airway obstruction?
│       │       └─► YES → CENTRAL LUNG CANCER
│       │
│       ├─► Cavitation present?
│       │   │
│       │   ├─► YES + thick irregular walls?
│       │   │   └─► YES → CAVITATING LUNG CANCER
│       │   │
│       │   └─► Mediastinal/hilar adenopathy?
│       │       └─► YES (N2/N3) → NODAL SPREAD
│       │
│       └─► Associated adenopathy?
│           └─► YES → NODAL SPREAD (with primary)
│
└─► Size <20 mm with suspicious features?
    └─► YES (growth history, high-risk patient) → Monitor with follow-up
```

---

## Differential Diagnosis Features

| Feature | Lung Cancer | TB | Fungal | Infection | Sarcoidosis |
|---------|------------|-----|--------|-----------|------------|
| **Nodule/Mass** | Spiculated | Ill-defined | Variable | Halo sign | Smooth |
| **Cavitation** | Thick-walled | Thin-walled | Thick wall | Variable | Rare |
| **Pleural** | Common | Common | Rare | Possible | Rare |
| **Lymphadenopathy** | Hilar/mediastinal | Upper lobe bias | Mediastinal | Bilateral | Bilateral symmetric |
| **Distribution** | Varied | Upper lobe | Bases common | Variable | Symmetric |
| **Clinical** | Smoking history | TB history | Exposure history | Acute illness | Systemic symptoms |

---

## Emergency Triggers & Critical Features

### High-Risk Presentations Requiring Urgent Evaluation:

1. **Superior Vena Cava Syndrome**
   - Mediastinal mass compressing SVC
   - Facial swelling, neck vein distention
   - → Urgent oncology consultation, cardiothoracic imaging

2. **Airway Obstruction with Hypoxia**
   - Central tumor causing severe stenosis
   - Stridor, dyspnea
   - → Emergency airway assessment, possible stenting

3. **Massive Pleural Effusion**
   - Dyspnea, hemodynamic compromise
   - Likely malignant
   - → Urgent drainage, pleural fluid cytology

4. **Spinal Cord Compression**
   - Epidural disease from vertebral invasion
   - Neurological symptoms
   - → Urgent MRI spine, neurosurgery consultation

5. **Pericardial Effusion with Tamponade**
   - Pericardial involvement
   - Chest pain, hypotension
   - → Emergency pericardiocentesis

---

## Syndrome Definitions

### lung_cancer_peripheral
**Peripheral malignancy with spiculation indicating desmoplastic reaction**
- Confidence threshold: 80-90%
- Severity: Moderate (potentially resectable)
- Key findings: Peripheral nodule/mass + spiculation
- Clinical action: PET-CT staging, oncology referral, consider resection

### lung_cancer_central
**Endobronchial tumor causing airway obstruction**
- Confidence threshold: 75-85%
- Severity: High (airway involvement)
- Key findings: Central mass + airway obstruction + atelectasis
- Clinical action: Bronchoscopy, staging, airway management

### lung_cancer_cavitating
**Malignant cavitation with thick irregular walls**
- Confidence threshold: 70-80%
- Severity: High (advanced disease)
- Key findings: Mass + cavity with thick walls + adenopathy
- Clinical action: Exclusion of infection, staging, oncology consultation

### lung_cancer_pleural_invasion
**Tumor extending to or invading pleura**
- Confidence threshold: 70-80%
- Severity: High (generally unresectable)
- Key findings: Tumor abutting pleura + thickening/nodules
- Clinical action: Staging with PET, palliative assessment

### lung_cancer_nodal_spread
**Regional or distant lymph node metastases**
- Confidence threshold: 75-85%
- Severity: Variable (depends on N stage)
- Key findings: Lymphadenopathy + primary tumor
- Clinical action: PET-CT confirmation, staging completion

---

## Pattern Utilization

### New Patterns (Oncology-Specific):

1. **mass** (NEW)
   - Lesion >30 mm with significant opacity
   - Defines large tumors vs nodules
   - Used for: central, peripheral, cavitating presentations

2. **multiple_nodules** (NEW)
   - Multiple 5-30 mm nodules
   - May indicate satellite nodules or diffuse disease
   - Used for: nodal spread, metastatic spread assessment

3. **spiculation** (NEW)
   - Radiating strands from nodule/mass
   - High specificity for malignancy (desmoplastic reaction)
   - Used for: peripheral lung cancer identification

### Existing Patterns (Reused):

1. **cavity**
   - Existing pattern, reused for cavitating lung cancer
   - Wall thickness assessment critical (thick = malignant)

2. **pleural_thickening** & **pleural_effusion**
   - Existing patterns, reused for pleural involvement assessment

3. **mediastinal_lymphadenopathy** & **hilar_lymphadenopathy**
   - Existing patterns, reused for nodal staging

---

## Integration Notes

**Zero Architecture Impact:**
- Uses existing syndrome trigger framework (Syndrome Engine)
- Rules loaded automatically via `src/data/rules/lung_cancer_rules.json`
- New syndromes integrated via engine name mapping ("LungCancer")
- No API changes required
- No workflow engine modifications needed

**Backward Compatibility:**
- Existing disease logic unaffected
- Pattern loading via glob() automatically includes new patterns
- No code generation or modification required

**Automatic System Integration:**
- System will automatically detect lung_cancer_rules.json
- Syndrome Engine will parse and load 5 new syndromes
- Question Engine can reference patterns for follow-up questions
- Report Engine can generate bilingual reports

---

## Expected Validation Performance

| Syndrome | Cases | Expected Accuracy | Challenge Level |
|----------|-------|-------------------|-----------------|
| lung_cancer_peripheral | 3 easy | >85% | Low (spiculation very specific) |
| lung_cancer_central | 2 moderate | >75% | Moderate (airway obstruction diagnosis) |
| lung_cancer_cavitating | 2 hard | >60% | High (overlaps with infection) |
| lung_cancer_pleural_invasion | 2 moderate | >75% | Moderate (requires pleural involvement assessment) |
| lung_cancer_nodal_spread | 1 hard | >60% | High (requires PET confirmation) |

**Overall Expected:** >74% accuracy on lung cancer cases

---

## Known Limitations

1. **Cannot determine histology on imaging alone:** CT cannot distinguish adenocarcinoma from squamous cell from small cell
2. **Cannot reliably assess lymph node metastases:** Size >1 cm suspicious but not diagnostic (PET-CT essential)
3. **Cavitation overlap with infection:** Thick-walled cavities in both; requires clinical history and growth pattern
4. **Pleural invasion assessment challenging:** Adjacent contact doesn't guarantee invasion (PET-CT helpful)
5. **Cannot assess distant metastases:** Only thoracic findings visible (staging requires whole-body imaging)
6. **Cannot predict resectability definitively:** Requires intraoperative assessment

---

**Engine Ready:** ✅ Knowledge base integration complete  
**Code Changes:** ✅ ZERO (JSON-only addition)  
**Architecture Impact:** ✅ ZERO  
**Status:** Ready for Syndrome Engine loading and clinical validation

