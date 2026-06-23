# THORACIC ONCOLOGY VALIDATION PLAN
**Version:** 1.0  
**Date:** 2026-06-21  
**Status:** Ready for Validation Testing

---

## Overview

This validation plan outlines the testing strategy for the Thoracic Oncology Expansion Package v1. The package adds malignancy detection capability through addition of:
- 2 new diagnostic engines (Lung Cancer, Metastases)
- 9 syndromes for diverse oncologic presentations
- 3 new radiological patterns (mass, multiple_nodules, spiculation)
- 20 clinical validation cases

---

## Validation Cases Summary

### LUNG CANCER (10 cases)

#### Easy Cases (3 cases) — Classic Presentations

**LUCA-E-001: Peripheral Lung Cancer with Spiculation**
```
Findings:        mass, spiculation
Expected Primary: malignancy
Expected Syndrome: lung_cancer_peripheral
Confidence Target: >90%
```
**Rationale:** Spiculated nodule is hallmark of malignancy; desmoplastic reaction highly specific.
**Assessment Criteria:**
- ✅ PASS: Syndrome detected = "lung_cancer_peripheral"
- ✅ PASS: Spiculation recognized as malignancy marker

---

**LUCA-E-002: Peripheral Cancer with Pleural Contact**
```
Findings:        mass, spiculation, pleural_thickening
Expected Primary: malignancy
Expected Syndrome: lung_cancer_peripheral
Confidence Target: >90%
```
**Rationale:** Spiculation + pleural involvement indicates potential invasion.
**Assessment Criteria:**
- ✅ PASS: Peripheral cancer recognized
- ✅ PASS: Pleural contact noted (important for staging)

---

**LUCA-E-003: Peripheral Cancer with Nodal Spread**
```
Findings:        mass, spiculation, hilar_lymphadenopathy
Expected Primary: malignancy
Expected Syndrome: lung_cancer_nodal_spread
Confidence Target: >90%
```
**Rationale:** Spiculated mass + nodal involvement indicates N1 disease.
**Assessment Criteria:**
- ✅ PASS: Syndrome detected = "lung_cancer_nodal_spread"
- ✅ PASS: N1 staging recognized

---

#### Moderate Cases (4 cases) — Real-World Complexity

**LUCA-M-001: Central Lung Cancer**
```
Findings:        mass, hilar_lymphadenopathy, atelectasis
Expected Primary: malignancy
Expected Syndrome: lung_cancer_central
Confidence Target: 85-90%
```
**Rationale:** Central mass + lymphadenopathy + atelectasis indicates endobronchial obstruction.
**Assessment Criteria:**
- ✅ PASS: Syndrome detected = "lung_cancer_central"
- ✅ PASS: Airway obstruction pattern recognized

---

**LUCA-M-002: Cavitating Lung Cancer**
```
Findings:        mass, cavitation, mediastinal_lymphadenopathy
Expected Primary: malignancy
Expected Syndrome: lung_cancer_cavitating
Confidence Target: 80-85%
```
**Rationale:** Cavitating mass with adenopathy indicates tumor necrosis and nodal disease.
**Assessment Criteria:**
- ✅ PASS: Syndrome detected = "lung_cancer_cavitating"
- ⚠️ FLAG: If TB considered (differential important but clinical history guides)

---

**LUCA-M-003: Pleural Invasion**
```
Findings:        mass, pleural_thickening, pleural_effusion
Expected Primary: malignancy
Expected Syndrome: lung_cancer_pleural_invasion
Confidence Target: 80-85%
```
**Rationale:** Mass with pleural involvement indicates T4 disease, unresectable.
**Assessment Criteria:**
- ✅ PASS: Syndrome detected = "lung_cancer_pleural_invasion"
- ✅ PASS: T4 status recognized (critical for management)

---

**LUCA-M-004: Advanced Nodal Disease**
```
Findings:        mass, mediastinal_lymphadenopathy, hilar_lymphadenopathy
Expected Primary: malignancy
Expected Syndrome: lung_cancer_nodal_spread
Confidence Target: 80-85%
```
**Rationale:** N2/N3 disease with bilateral lymphadenopathy indicates advanced stage.
**Assessment Criteria:**
- ✅ PASS: Syndrome detected = "lung_cancer_nodal_spread"
- ✅ PASS: Advanced nodal stage recognized

---

#### Hard Cases (3 cases) — Diagnostic Challenges

**LUCA-H-001: Cavitating Lung Cancer vs TB**
```
Findings:        mass, cavity, hilar_lymphadenopathy
Expected Primary: malignancy
Expected Syndrome: lung_cancer_cavitating
Expected Alternatives: [tuberculosis, fungal_infection]
Confidence Target: 60-75%
```
**Rationale:** Cavitation imaging similar in malignancy and TB; clinical differentiation needed.
**Edge Case:** Thick-walled cavity suggests cancer, thin-walled suggests TB, but not definitive
**Assessment Criteria:**
- ✅ PASS: Cavitation recognized
- ✅ PASS: TB/fungal alternatives appropriately suggested
- ⚠️ CONCERN: Should emphasize clinical/microbiologic confirmation needed

---

**LUCA-H-002: Advanced Disease with Multiple Sites**
```
Findings:        mass, mediastinal_lymphadenopathy, pleural_thickening, pleural_effusion
Expected Primary: malignancy
Expected Syndrome: lung_cancer_pleural_invasion
Expected Alternatives: []
Confidence Target: 70-80%
```
**Rationale:** Multiple involvement sites indicate stage IV disease with pleural invasion.
**Assessment Criteria:**
- ✅ PASS: Syndrome detected = "lung_cancer_pleural_invasion"
- ✅ PASS: Multi-site involvement recognized

---

**LUCA-H-003: Atypical Presentation with Inflammatory Features**
```
Findings:        mass, ground_glass, consolidation
Expected Primary: malignancy
Expected Syndrome: lung_cancer_peripheral
Expected Alternatives: [organizing_pneumonia, acute_pneumonia]
Confidence Target: 60-70%
```
**Rationale:** Malignancy with inflammatory features mimics pneumonia; requires follow-up.
**Edge Case:** Peripheral consolidation could be infection or malignancy
**Assessment Criteria:**
- ✅ PASS: Malignancy recognized despite inflammatory features
- ✅ PASS: Pneumonia appropriately listed as differential
- ⚠️ CONCERN: Should recommend follow-up imaging for stability assessment

---

### METASTASES (10 cases)

#### Easy Cases (3 cases) — Classic Presentations

**METS-E-001: Multiple Rounded Nodules**
```
Findings:        multiple_nodules
Expected Primary: malignancy
Expected Syndrome: metastases_multiple_nodules
Confidence Target: >90%
```
**Rationale:** Multiple rounded nodules are hallmark of metastatic disease.
**Assessment Criteria:**
- ✅ PASS: Syndrome detected = "metastases_multiple_nodules"
- ✅ PASS: Hematogenous dissemination pattern recognized

---

**METS-E-002: Bilateral Lower Lobe Nodules**
```
Findings:        multiple_nodules, lower_lobe_predominance
Expected Primary: malignancy
Expected Syndrome: metastases_multiple_nodules
Confidence Target: >90%
```
**Rationale:** Bilateral lower lobe distribution classic for metastatic hematogenous spread.
**Assessment Criteria:**
- ✅ PASS: Syndrome detected = "metastases_multiple_nodules"
- ✅ PASS: Typical distribution recognized

---

**METS-E-003: Miliary Pattern**
```
Findings:        miliary_nodules
Expected Primary: malignancy
Expected Syndrome: metastases_miliary
Confidence Target: >90%
```
**Rationale:** Innumerable tiny nodules indicate massive disease burden.
**Assessment Criteria:**
- ✅ PASS: Syndrome detected = "metastases_miliary"
- ✅ PASS: Acute dissemination pattern recognized

---

#### Moderate Cases (4 cases) — Real-World Complexity

**METS-M-001: Metastases with Effusion**
```
Findings:        multiple_nodules, pleural_effusion
Expected Primary: malignancy
Expected Syndrome: metastases_multiple_nodules
Confidence Target: 85-90%
```
**Rationale:** Nodules + effusion indicates pleural seeding possible.
**Assessment Criteria:**
- ✅ PASS: Syndrome detected = "metastases_multiple_nodules"
- ⚠️ FLAG: If pleural involvement syndrome triggered instead (depends on prominence of pleural findings)

---

**METS-M-002: Cavitating Metastases**
```
Findings:        multiple_nodules, cavitation
Expected Primary: malignancy
Expected Syndrome: metastases_cavitating
Confidence Target: 80-85%
```
**Rationale:** Cavity in metastatic nodule indicates tumor necrosis.
**Assessment Criteria:**
- ✅ PASS: Syndrome detected = "metastases_cavitating"
- ✅ PASS: Multiple nodules with cavitation recognized

---

**METS-M-003: Advanced Disease with Nodal Involvement**
```
Findings:        multiple_nodules, mediastinal_lymphadenopathy, pleural_effusion
Expected Primary: malignancy
Expected Syndrome: metastases_multiple_nodules
Confidence Target: 80-85%
```
**Rationale:** Multiple sites of involvement indicate disseminated disease.
**Assessment Criteria:**
- ✅ PASS: Syndrome detected = "metastases_multiple_nodules"
- ✅ PASS: Advanced disease burden recognized

---

**METS-M-004: Pleural Metastases**
```
Findings:        pleural_effusion, pleural_thickening, multiple_nodules
Expected Primary: malignancy
Expected Syndrome: metastases_pleural
Confidence Target: 80-85%
```
**Rationale:** Pleural involvement with nodular thickening indicates pleural seeding.
**Assessment Criteria:**
- ✅ PASS: Syndrome detected = "metastases_pleural"
- ✅ PASS: Pleural disease pattern recognized

---

#### Hard Cases (3 cases) — Diagnostic Challenges

**METS-H-001: Miliary Metastases vs Miliary TB**
```
Findings:        miliary_nodules, ground_glass
Expected Primary: malignancy
Expected Syndrome: metastases_miliary
Expected Alternatives: [miliary_tuberculosis, miliary_fungal_infection]
Confidence Target: 60-75%
```
**Rationale:** Miliary pattern similar in TB and metastases; clinical history essential.
**Edge Case:** Both present with innumerable tiny nodules; clinical context guides diagnosis
**Assessment Criteria:**
- ✅ PASS: Miliary pattern recognized
- ✅ PASS: TB/fungal alternatives appropriately suggested
- ⚠️ CONCERN: Should emphasize clinical/microbiologic confirmation required

---

**METS-H-002: Cavitating Metastases vs Primary Cancer**
```
Findings:        multiple_nodules, cavitation, pleural_effusion
Expected Primary: malignancy
Expected Syndrome: metastases_cavitating
Expected Alternatives: [lung_cancer_cavitating]
Confidence Target: 60-75%
```
**Rationale:** Multiple nodules favor metastases, but distinction from cavitating primary challenging.
**Edge Case:** Single cavitating lesion = primary cancer; multiple = metastases, but overlap exists
**Assessment Criteria:**
- ✅ PASS: Cavitation recognized
- ✅ PASS: Primary cancer suggested as alternative (appropriate differential)
- ⚠️ CONCERN: Multiple nodules favor metastases, but clinical history critical

---

**METS-H-003: Extensive Pleural Disease**
```
Findings:        pleural_effusion, pleural_thickening, pleural_nodules, multiple_nodules
Expected Primary: malignancy
Expected Syndrome: metastases_pleural
Expected Alternatives: []
Confidence Target: 70-80%
```
**Rationale:** Nodular pleural thickening with parenchymal disease indicates pleural metastases.
**Assessment Criteria:**
- ✅ PASS: Syndrome detected = "metastases_pleural"
- ✅ PASS: Extensive pleural involvement recognized

---

## Expected Outcomes & Success Criteria

### Overall Target Performance

| Disease | Cases | Easy | Moderate | Hard | Overall |
|---------|-------|------|----------|------|---------|
| **Lung Cancer** | 10 | >90% (3) | >80% (4) | >65% (3) | >78% |
| **Metastases** | 10 | >90% (3) | >80% (4) | >65% (3) | >78% |
| **COMBINED** | **20** | **>90%** | **>80%** | **>65%** | **>78%** |

**Overall Expected:** >78% accuracy on all oncology cases

---

### Syndrome Detection Targets

| Syndrome | Expected Cases | Detection Rate |
|----------|---|---|
| lung_cancer_peripheral | 3 | >85% |
| lung_cancer_central | 2 | >75% |
| lung_cancer_cavitating | 2 | >70% |
| lung_cancer_pleural_invasion | 2 | >75% |
| lung_cancer_nodal_spread | 1 | >70% |
| metastases_multiple_nodules | 4 | >85% |
| metastases_miliary | 2 | >85% |
| metastases_cavitating | 2 | >70% |
| metastases_pleural | 2 | >75% |

---

### Critical Differentiations

- ✅ Lung cancer vs TB: Spiculation favors cancer; thick vs thin cavitation wall helpful
- ✅ Metastases vs primary cancer: Multiple nodules favor metastases; smooth vs spiculated morphology
- ✅ Metastases vs benign: Clinical history of primary cancer guides interpretation
- ✅ Miliary metastases vs miliary TB: Rapid onset/imaging pattern may help, but clinical/lab confirmation needed

---

## Validation Execution Plan

### Phase 1: System Readiness (Pre-Validation)
```
✅ Check: All JSON files load without errors
✅ Check: 3 new patterns (mass, multiple_nodules, spiculation) parse correctly
✅ Check: Syndrome Engine can parse lung_cancer_rules.json
✅ Check: Syndrome Engine can parse metastases_rules.json
✅ Check: New syndromes integrate with existing system
✅ Check: 116 existing unit tests still pass (no regression)
```

### Phase 2: Run Oncology Validation Suite
```
Command: python -m clinical_validation.run_challenging_validation --filter="LUCA|METS"
Expected Output: 
  - 20 oncology cases processed
  - Results per case with syndrome detection
  - Accuracy metrics (primary, syndrome, alternatives, clinically_acceptable)
```

### Phase 3: Analyze Results
```
✅ Review each case result
✅ Compare expected vs actual syndrome
✅ Identify false positives/negatives
✅ Document edge cases and unexpected behaviors
✅ Check confidence scores are appropriate
✅ Verify differential diagnoses suggested
```

---

## Integration Testing Checklist

- [ ] Syndrome Engine loads lung_cancer_rules.json without errors
- [ ] Syndrome Engine loads metastases_rules.json without errors
- [ ] Mass + spiculation → lung_cancer_peripheral detected
- [ ] Mass + central location + atelectasis → lung_cancer_central detected
- [ ] Mass + cavitation → lung_cancer_cavitating detected
- [ ] Mass + pleural thickening → lung_cancer_pleural_invasion detected
- [ ] Multiple nodules alone → metastases_multiple_nodules detected
- [ ] Miliary nodules → metastases_miliary detected
- [ ] Multiple nodules + cavitation → metastases_cavitating detected
- [ ] Pleural effusion + thickening → metastases_pleural detected
- [ ] All 116 existing unit tests still pass
- [ ] No regressions in other disease categories
- [ ] API /analyze endpoint works with new oncology cases

---

## Known Limitations & Future Work

### Current Limitations
1. **Cannot determine histology on imaging:** CT cannot distinguish adenocarcinoma from squamous cell
2. **Cannot reliably assess lymph node involvement:** Size >1 cm suspicious but not diagnostic
3. **Cavitation overlap:** Both malignancy and infection can cavitate
4. **Cannot assess distant metastases beyond thorax:** Only thoracic findings visible
5. **Cannot reliably distinguish cavitating metastases from primary cancer:** Multiple nodules help but not definitive
6. **Miliary pattern overlap:** Both metastases and TB present similarly

### Future Enhancements
1. PET-CT SUV metrics for metabolic confirmation
2. Temporal tracking for growth rate assessment
3. Quantitative size measurements and volumetry
4. AI-based spiculation detection and morphology analysis
5. Integration with biomarkers (CEA, tumor markers)
6. Radiomics-based aggressiveness assessment
7. Whole-body staging integration

---

## Success Criteria Summary

✅ **VALIDATION PASSES IF:**
- Easy cases show >90% accuracy
- Moderate cases show >80% accuracy
- Hard cases show >65% accuracy
- No false positives (benign not called malignant, metastases not called primary)
- 116 existing unit tests still pass
- All 9 new syndromes detectable from validation cases
- Differentials appropriately suggested for ambiguous cases

🚀 **SYSTEM READY FOR DEPLOYMENT IF:**
- All above criteria met
- No regressions in other disease categories
- Documentation aligns with actual system behavior
- Validation cases cover spectrum of presentations
- New patterns (mass, multiple_nodules, spiculation) working correctly

---

**Status:** Ready for validation testing  
**Expected Validation Timeline:** 2-4 hours  
**Expected Result:** >78% overall accuracy on oncology cases

