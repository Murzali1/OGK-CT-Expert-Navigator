# LYMPHOMA DIAGNOSTIC ENGINE
**Version:** 1.0  
**Status:** Knowledge Base Addition (Zero Code Changes)

---

## Overview

The Lymphoma Engine extends the OGK CT Expert Navigator with capability to detect and classify thoracic lymphoma presentations, a heterogeneous group of malignancies with variable radiological manifestations ranging from isolated lymphadenopathy to widespread parenchymal and pleural involvement.

**Key Design Principle:** This engine recognizes **three distinct thoracic lymphoma presentations** using existing patterns (hilar_lymphadenopathy, mediastinal_lymphadenopathy, ground_glass, centrilobular_nodules, pleural_effusion, pleural_thickening) and integrates clinical context (histology type, stage, treatment status) for optimal diagnostic confidence.

---

## Thoracic Lymphoma Clinical Spectrum

### Predominantly Nodal Disease
**Clinical Context:** Limited thoracic involvement with massive lymphadenopathy as primary finding.

**Presentation Types:**
- Hodgkin lymphoma (classical presentation)
- Primary mediastinal B-cell lymphoma (PMBCL)
- Early-stage disease

**Radiological Findings:**
- Massive mediastinal lymphadenopathy (often >4 cm nodes)
- Bilateral hilar lymphadenopathy (variable)
- Mediastinal mass effect:
  - Tracheal compression
  - Superior vena cava narrowing
  - Esophageal compression
- **Minimal or absent parenchymal involvement**
- Pleural involvement: Absent or minimal

**Key Feature:** **Isolated/dominant lymphadenopathy without significant pulmonary parenchymal disease** — classic Hodgkin presentation

**Key Differentiators from Sarcoidosis:**
- **Asymmetric adenopathy** (vs. symmetric in sarcoidosis)
- **Massive node size** (often >3-4 cm, sarcoidosis typically <2 cm)
- **Anterior mediastinal predominance** (Hodgkin classic)
- **Necrosis/cystic change within nodes** (very suggestive of lymphoma)
- **Rapid onset** (weeks to months vs. gradual in sarcoidosis)

**Management Implications:**
- Risk of airway/vascular compromise (define resectability/operability)
- PET-CT critical for staging and treatment planning
- Chemotherapy primary treatment
- Good prognosis if treated early
- Monitor for treatment response (size reduction expected)

---

### Nodal + Pulmonary Disease
**Clinical Context:** Lymphoma with combined lymph node and parenchymal lung involvement.

**Presentation Types:**
- Non-Hodgkin lymphoma (more common with parenchymal involvement)
- Lymphoma with direct infiltration
- Advanced/progressive disease

**Radiological Findings:**
- Mediastinal and/or hilar lymphadenopathy (variable size)
- Associated parenchymal involvement:
  - Ground-glass opacities (early infiltration)
  - Centrilobular nodules (lymphomatous infiltration)
  - Nodular consolidation (solid tumor infiltration)
  - Airspace consolidation (airway involvement)
- Patterns often heterogeneous (vs. uniform in sarcoidosis)
- Irregular distribution (not necessarily upper lobe predominant)
- **Pleural involvement possible** (separate category if dominant)

**Key Feature:** **Combination of lymphadenopathy + multifocal parenchymal disease** — indicates advanced/disseminated disease

**Key Differentiators from Sarcoidosis:**
- **Irregular distribution** (sarcoid typically organized by lobe)
- **Rapid progression** (days to weeks)
- **Asymmetric adenopathy** (vs. bilateral symmetric in sarcoid)
- **Centrilobular + other patterns mixed** (pure centrilobular less common)
- **Consolidation predominance** (vs. ground glass in sarcoid)

**Key Differentiators from Infection/TB:**
- **Absence of cavitation** (TB often has cavities)
- **No air bronchograms in consolidation** (TB shows clear bronchi)
- **Minimal pleural involvement** (unless specific pleural type)
- **No centrilobular tree-in-bud** (TB can show this pattern)

**Management Implications:**
- High disease burden indicates advanced stage
- Chemotherapy with consideration for CNS prophylaxis
- Higher relapse risk than nodal-only disease
- PET-CT essential for assessment of disease extent
- Biopsy often needed for diagnosis confirmation

---

### Pleural Involvement
**Clinical Context:** Lymphoma with predominant pleural manifestation.

**Presentation Types:**
- Primary pleural lymphoma (rare)
- Secondary pleural involvement from systemic lymphoma
- Pleural effusion as presentation

**Radiological Findings:**
- Pleural effusion (often unilateral)
- Pleural thickening (nodular or smooth)
- Pleural nodules (direct infiltration)
- Pleural enhancement (post-contrast)
- **Associated lymphadenopathy** (mediastinal/hilar, usually present)
- Possible rib involvement (in aggressive disease)
- Possible pericardial involvement

**Key Feature:** **Pleural nodularity/thickening with effusion + lymphadenopathy** — indicates pleural disease involvement

**Key Differentiators from Malignant Pleural Mesothelioma:**
- **Associated lymphadenopathy** (mesothelioma lacks this)
- **Pleural enhancement pattern** (different from mesothelioma)
- **Less likely to involve both pleural layers** (mesothelioma characteristic)
- **History of systemic lymphoma** (mesothelioma isolated)

**Key Differentiators from Empyema:**
- **No fever/systemic toxicity** (unless secondary infection)
- **Nodular pleural surface** (empyema: smooth thickening)
- **Associated lymphadenopathy** (empyema lacks this)
- **Lab: pleural fluid cytology positive for malignant cells** (diagnostic)

**Management Implications:**
- Thoracentesis with flow cytometry essential
- Pleural biopsy may be needed (pleuroscopy)
- Systemic chemotherapy primary treatment
- Prognosis variable (depends on primary lymphoma type)
- Consider pleural drainage if symptomatic effusion

---

## Lymphoma Diagnostic Algorithm

```
PATIENT WITH MEDIASTINAL/HILAR ADENOPATHY
│
├─► Massive adenopathy (>3 cm nodes)?
│   │
│   └─► YES
│       │
│       ├─► Anterior mediastinal predominance?
│       │   └─► YES, minimal parenchymal involvement?
│       │       └─► YES → PREDOMINANTLY NODAL (Hodgkin classic)
│       │
│       ├─► Significant parenchymal involvement (ground glass, nodules)?
│       │   └─► YES → NODAL + PULMONARY DISEASE
│       │
│       └─► Pleural involvement dominant?
│           └─► YES (pleural nodules, thickening, effusion)
│               └─► PLEURAL INVOLVEMENT
│
├─► Moderate adenopathy + multifocal parenchymal?
│   └─► YES → NODAL + PULMONARY DISEASE
│
└─► Pleural effusion/thickening + adenopathy?
    └─► YES → PLEURAL INVOLVEMENT
        (Confirm with thoracentesis/pleural biopsy)
```

---

## Differential Diagnosis Features

| Feature | Lymphoma | Sarcoidosis | TB | Metastases |
|---------|----------|-------------|-----|-----------|
| **Adenopathy** | Asymmetric, massive | Bilateral, symmetric | Unilateral common | Variable |
| **Node size** | Often >3 cm | Usually <2 cm | Variable | Variable |
| **Anterior mediastinal** | Common (Hodgkin) | Rare | No | Rare |
| **Necrotic nodes** | Common | Rare | Common (caseous) | Rare |
| **Parenchymal** | Variable | Ground glass, centrilobular | Cavitation, tree-in-bud | Nodules, masses |
| **Pleural involvement** | Can occur | Rare | Common | Common |
| **Calcification** | Very rare | Possible (eggshell) | Common | Rare |
| **Rapid progression** | Weeks to months | Months to years | Weeks to months | Variable |

---

## Emergency Triggers & Critical Features

### High-Risk Presentations Requiring Urgent Evaluation:

1. **Massive Mediastinal Mass**
   - Superior vena cava syndrome
   - Airway obstruction (dyspnea, stridor)
   - → Urgent airway assessment, consider emergency chemotherapy
   - → Avoid sedation/anesthesia until treated

2. **Pericardial Involvement**
   - Pericardial effusion with tamponade risk
   - Chest pain, hypotension
   - → Urgent echocardiogram, pericardiocentesis if signs of tamponade
   - → Cardiology consultation

3. **Spinal Involvement**
   - Epidural disease causing cord compression
   - Neurological symptoms (leg weakness, incontinence)
   - → Urgent MRI spine, neurosurgery consultation
   - → Consider emergency decompression

4. **Rapid Progression**
   - Acute deterioration over days
   - Respiratory distress
   - → Consider tumor lysis syndrome, urgent labs
   - → ICU monitoring

5. **Large Pleural Effusion**
   - Dyspnea, hypoxia from effusion
   - → Consider urgent drainage (even before diagnosis confirmed)
   - → Thoracentesis essential for diagnosis

---

## Syndrome Definitions

### lymphoma_predominantly_nodal
**Massive lymphadenopathy as dominant finding with minimal parenchymal involvement**
- Confidence threshold: 75-85%
- Severity: Moderate (airway/vascular risk)
- Required for diagnosis: Large mediastinal and/or hilar adenopathy + minimal parenchymal disease
- Clinical action: PET-CT staging, cardiothoracic surgery evaluation, urgent chemotherapy

### lymphoma_nodal_pulmonary
**Combined lymph node enlargement and parenchymal infiltration**
- Confidence threshold: 70-80%
- Severity: High (advanced disease)
- Required for diagnosis: Lymphadenopathy + multifocal parenchymal involvement (ground glass, nodules, consolidation)
- Clinical action: Tissue diagnosis needed, systemic staging, chemotherapy planning

### lymphoma_pleural_involvement
**Predominant pleural disease with nodularity, thickening, or effusion**
- Confidence threshold: 60-75%
- Severity: High (pleural complications)
- Required for diagnosis: Pleural nodules/thickening/effusion + associated lymphadenopathy
- Clinical action: Thoracentesis with flow cytometry/cytology, pleural biopsy if needed, chemotherapy

---

## Pattern Utilization

### Primary Patterns Used:
1. **mediastinal_lymphadenopathy** (Critical)
   - Classic anterior mediastinal location for Hodgkin
   - Size >3 cm highly suggestive of lymphoma (vs. sarcoidosis)
   - Necrosis/heterogeneity indicators

2. **hilar_lymphadenopathy** (Supporting)
   - Often asymmetric in lymphoma (vs. bilateral in sarcoidosis)
   - May be massive in advanced disease
   - Helps stage and stratify risk

3. **ground_glass** (Context)
   - Indicates parenchymal involvement
   - Early infiltration marker
   - Common in NHL with lung involvement

4. **centrilobular_nodules** (Context)
   - Direct lymphomatous infiltration marker
   - Less common than in sarcoidosis
   - Often mixed with other parenchymal patterns

5. **pleural_effusion** (Context)
   - Marker of pleural involvement
   - Can be massive and symptomatic
   - Requires thoracentesis for diagnosis

6. **pleural_thickening** (Context)
   - Nodular pattern highly suggestive of lymphoma
   - Smooth thickening more common in other disease
   - Combined with effusion: strong pleural involvement indicator

---

## Integration Notes

**Zero Architecture Impact:**
- Uses existing syndrome trigger framework (Syndrome Engine)
- Rules loaded automatically via `src/data/rules/lymphoma_rules.json`
- New syndromes integrated via engine name mapping ("Lymphoma")
- No API changes required
- No workflow engine modifications needed

**Backward Compatibility:**
- Existing UIP, TB, sarcoidosis, pleural disease logic unaffected
- Pattern loading via glob() automatically includes new rules
- No code generation or modification required

**Automatic System Integration:**
- System will automatically detect lymphoma_rules.json
- Syndrome Engine will parse and load 3 new syndromes
- Question Engine can reference patterns for follow-up questions
- Report Engine can generate bilingual (English/Russian) reports

---

## Expected Validation Performance

| Syndrome | Cases | Expected Accuracy | Challenge Level |
|----------|-------|-------------------|-----------------|
| lymphoma_predominantly_nodal | 3 easy | >85% | Low (massive adenopathy very characteristic) |
| lymphoma_nodal_pulmonary | 4 moderate | >75% | Moderate (distinguishing NHL from sarcoidosis) |
| lymphoma_pleural_involvement | 3 hard | >60% | High (overlaps with mesothelioma, infection) |

**Overall Expected:** >73% accuracy on lymphoma cases

---

## Known Limitations

1. **Cannot distinguish Hodgkin from NHL on imaging alone:** Requires tissue diagnosis; Hodgkin more mediastinal, NHL more varied
2. **Centrilobular nodules overlap:** Both sarcoidosis and NHL can present similarly; clinical history and PET-CT critical
3. **Cannot assess bone marrow involvement:** Skeletal imaging required for complete staging
4. **Cannot detect minimal nodal disease:** Nodes <1 cm often not visible on CT (PET-CT more sensitive)
5. **Pleural lymphoma vs. other pleural malignancy:** Diagnosis requires tissue confirmation (pleural biopsy)
6. **Cannot predict treatment response:** Serial imaging and PET-CT needed during therapy
7. **Cannot assess chemotherapy-resistant disease on CT alone:** Requires clinical/lab correlation

---

**Engine Ready:** ✅ Knowledge base integration complete  
**Code Changes:** ✅ ZERO (JSON-only addition)  
**Architecture Impact:** ✅ ZERO  
**Status:** Ready for Syndrome Engine loading and clinical validation

