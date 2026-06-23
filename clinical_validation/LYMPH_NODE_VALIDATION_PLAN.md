# LYMPH NODE DISEASE VALIDATION PLAN
**Version:** 1.0  
**Date:** 2026-06-21  
**Status:** Ready for Validation Testing

---

## Overview

This validation plan outlines the testing strategy for the Lymph Node Disease Expansion Package v1. The package adds lymph node-centric disease detection capability through addition of:
- 2 new diagnostic engines (Sarcoidosis, Lymphoma)
- 2 new rule definitions (7 syndromes total)
- 20 clinical validation cases

---

## Validation Cases Summary

### SARCOIDOSIS (10 cases)

#### Easy Cases (3 cases) — Classic Presentations

**SARC-E-001: Stage I - Isolated Hilar Lymphadenopathy**
```
Findings:        hilar_lymphadenopathy only
Expected Primary: lymph_node_disease
Expected Syndrome: sarcoidosis_stage_1
Expected Alternatives: []
Confidence Target: >90%
```
**Rationale:** Pure lymphadenopathy without parenchymal involvement — textbook Stage I sarcoidosis.
**Assessment Criteria:**
- ✅ PASS: Syndrome detected = "sarcoidosis_stage_1"
- ✅ PASS: No false progression to Stage II (requires parenchymal findings)

---

**SARC-E-002: Stage I - Bilateral Hilar + Mediastinal Adenopathy**
```
Findings:        hilar_lymphadenopathy, mediastinal_lymphadenopathy
Expected Primary: lymph_node_disease
Expected Syndrome: sarcoidosis_stage_1
Expected Alternatives: []
Confidence Target: >90%
```
**Rationale:** Extended lymph node involvement but still asymptomatic Stage I.
**Assessment Criteria:**
- ✅ PASS: Syndrome detected = "sarcoidosis_stage_1"
- ✅ PASS: Bilateral symmetric pattern recognized

---

**SARC-E-003: Stage II - Classic with Ground Glass + Centrilobular Nodules**
```
Findings:        hilar_lymphadenopathy, ground_glass, centrilobular_nodules
Expected Primary: lymph_node_disease
Expected Syndrome: sarcoidosis_stage_2
Expected Alternatives: []
Confidence Target: >90%
```
**Rationale:** Persistent adenopathy with classic pulmonary inflammation pattern.
**Assessment Criteria:**
- ✅ PASS: Syndrome detected = "sarcoidosis_stage_2"
- ✅ PASS: Centrilobular pattern recognized as sarcoid (not TB/infection)

---

#### Moderate Cases (4 cases) — Real-World Complexity

**SARC-M-001: Stage II - Subtle Ground Glass Only**
```
Findings:        hilar_lymphadenopathy, ground_glass
Expected Primary: lymph_node_disease
Expected Syndrome: sarcoidosis_stage_2
Expected Alternatives: []
Confidence Target: 80-85%
```
**Rationale:** Early parenchymal involvement with minimal findings.
**Assessment Criteria:**
- ✅ PASS: Syndrome detected = "sarcoidosis_stage_2"
- ⚠️ FLAG: If called as Stage I (would under-stage active disease)

---

**SARC-M-002: Stage II - Mixed Pattern (Ground Glass + Centrilobular + Reticulation)**
```
Findings:        hilar_lymphadenopathy, ground_glass, centrilobular_nodules, reticulation
Expected Primary: lymph_node_disease
Expected Syndrome: sarcoidosis_stage_2
Expected Alternatives: []
Confidence Target: 85-90%
```
**Rationale:** Progressive Stage II with multiple parenchymal markers.
**Assessment Criteria:**
- ✅ PASS: Syndrome detected = "sarcoidosis_stage_2"
- ✅ PASS: Progressive pattern identified (still active, not yet fibrotic)

---

**SARC-M-003: Stage III - Fibrosis Without Lymphadenopathy**
```
Findings:        reticulation, traction_bronchiectasis
Expected Primary: lymph_node_disease
Expected Syndrome: sarcoidosis_stage_3
Expected Alternatives: []
Confidence Target: 75-85%
```
**Rationale:** Diagnostic challenge — fibrosis without adenopathy requires clinical context.
**Assessment Criteria:**
- ✅ PASS: Syndrome detected = "sarcoidosis_stage_3"
- ⚠️ FLAG: If called as IPF (differential diagnosis appropriate but must consider history)

---

**SARC-M-004: Stage III - Fibrosis with Residual Adenopathy**
```
Findings:        reticulation, hilar_lymphadenopathy, traction_bronchiectasis
Expected Primary: lymph_node_disease
Expected Syndrome: sarcoidosis_stage_3
Expected Alternatives: []
Confidence Target: 80-85%
```
**Rationale:** Fibrosis development despite persistent lymph nodes — indicates active progression.
**Assessment Criteria:**
- ✅ PASS: Syndrome detected = "sarcoidosis_stage_3"
- ✅ PASS: Persistent adenopathy noted (important for staging)

---

#### Hard Cases (3 cases) — Diagnostic Challenges

**SARC-H-001: Stage III vs IPF Differentiation**
```
Findings:        reticulation, traction_bronchiectasis, consolidation
Expected Primary: lymph_node_disease
Expected Syndrome: sarcoidosis_stage_3
Expected Alternatives: [pulmonary_fibrosis_idiopathic]
Confidence Target: 60-75%
```
**Rationale:** Advanced fibrosis mimics IPF; differentiating features limited on CT alone.
**Edge Case:** Upper lobe predominance favors sarcoidosis, but not definitive
**Assessment Criteria:**
- ✅ PASS: Sarcoidosis recognized as primary finding
- ✅ PASS: IPF suggested as key differential (appropriate recognition)
- ⚠️ CONCERN: Must acknowledge imaging uncertainty and recommend clinical correlation

---

**SARC-H-002: End-Stage Fibrotic Sarcoidosis with Honeycombing**
```
Findings:        honeycombing, reticulation, traction_bronchiectasis, architectural_distortion
Expected Primary: lymph_node_disease
Expected Syndrome: sarcoidosis_fibrotic
Expected Alternatives: [pulmonary_fibrosis_idiopathic]
Confidence Target: 50-70%
```
**Rationale:** Extremely challenging — end-stage patterns nearly identical to advanced IPF.
**Edge Case:** Architectural destruction may be irreversible; biopsy or history essential
**Assessment Criteria:**
- ✅ PASS: End-stage disease recognized
- ✅ PASS: IPF appropriately listed as major differential (ambiguous on imaging)
- ✅ PASS: Clinical context/history emphasized as critical (not imaging certainty)

---

**SARC-H-003: Atypical Sarcoidosis with Pleural Involvement**
```
Findings:        hilar_lymphadenopathy, ground_glass, pleural_effusion, pleural_thickening
Expected Primary: lymph_node_disease
Expected Syndrome: sarcoidosis_stage_2
Expected Alternatives: [systemic_lupus_erythematosus, pleural_disease_other]
Confidence Target: 60-70%
```
**Rationale:** Sarcoidosis with pleural involvement (uncommon) mimics autoimmune conditions.
**Edge Case:** Pleural findings unusual in sarcoidosis; alternative diagnoses must be considered
**Assessment Criteria:**
- ✅ PASS: Sarcoidosis recognized (adenopathy + ground glass pattern clear)
- ✅ PASS: Alternative diagnoses appropriately suggested
- ⚠️ CONCERN: Pleural involvement noted as atypical feature (should prompt clinical review)

---

### LYMPHOMA (10 cases)

#### Easy Cases (3 cases) — Classic Presentations

**LYMP-E-001: Predominantly Nodal - Massive Anterior Mediastinal Mass**
```
Findings:        mediastinal_lymphadenopathy only
Expected Primary: lymph_node_disease
Expected Syndrome: lymphoma_predominantly_nodal
Expected Alternatives: []
Confidence Target: >90%
```
**Rationale:** Classic Hodgkin lymphoma anterior mediastinal presentation.
**Assessment Criteria:**
- ✅ PASS: Syndrome detected = "lymphoma_predominantly_nodal"
- ✅ PASS: Anterior mediastinal location recognized

---

**LYMP-E-002: Predominantly Nodal - Bilateral Massive Adenopathy**
```
Findings:        mediastinal_lymphadenopathy, hilar_lymphadenopathy
Expected Primary: lymph_node_disease
Expected Syndrome: lymphoma_predominantly_nodal
Expected Alternatives: []
Confidence Target: >90%
```
**Rationale:** Hodgkin with massive bilateral involvement.
**Assessment Criteria:**
- ✅ PASS: Syndrome detected = "lymphoma_predominantly_nodal"
- ✅ PASS: Massive adenopathy (not minimal like sarcoidosis)

---

**LYMP-E-003: Predominantly Nodal - With Calcification**
```
Findings:        mediastinal_lymphadenopathy, hilar_lymphadenopathy, calcification
Expected Primary: lymph_node_disease
Expected Syndrome: lymphoma_predominantly_nodal
Expected Alternatives: []
Confidence Target: >90%
```
**Rationale:** Treated Hodgkin with calcification (treatment response).
**Assessment Criteria:**
- ✅ PASS: Syndrome detected = "lymphoma_predominantly_nodal"
- ✅ PASS: Calcification noted (suggests treated/responding disease)

---

#### Moderate Cases (4 cases) — Real-World Complexity

**LYMP-M-001: Nodal + Pulmonary - Adenopathy with Ground Glass**
```
Findings:        mediastinal_lymphadenopathy, ground_glass
Expected Primary: lymph_node_disease
Expected Syndrome: lymphoma_nodal_pulmonary
Expected Alternatives: []
Confidence Target: 80-85%
```
**Rationale:** NHL with early parenchymal infiltration.
**Assessment Criteria:**
- ✅ PASS: Syndrome detected = "lymphoma_nodal_pulmonary"
- ⚠️ FLAG: If sarcoidosis suggested without clinical history (both can present similarly)

---

**LYMP-M-002: Nodal + Pulmonary - Bilateral Adenopathy with Consolidation**
```
Findings:        mediastinal_lymphadenopathy, hilar_lymphadenopathy, consolidation
Expected Primary: lymph_node_disease
Expected Syndrome: lymphoma_nodal_pulmonary
Expected Alternatives: []
Confidence Target: 85-90%
```
**Rationale:** Advanced NHL with significant parenchymal disease.
**Assessment Criteria:**
- ✅ PASS: Syndrome detected = "lymphoma_nodal_pulmonary"
- ✅ PASS: Consolidation recognized (not typical in sarcoidosis)

---

**LYMP-M-003: Nodal + Pulmonary - Mixed Parenchymal Pattern**
```
Findings:        mediastinal_lymphadenopathy, centrilobular_nodules, ground_glass, reticulation
Expected Primary: lymph_node_disease
Expected Syndrome: lymphoma_nodal_pulmonary
Expected Alternatives: []
Confidence Target: 80-85%
```
**Rationale:** NHL with multifocal pulmonary infiltration.
**Assessment Criteria:**
- ✅ PASS: Syndrome detected = "lymphoma_nodal_pulmonary"
- ⚠️ FLAG: If diagnosed as sarcoidosis (similar imaging, different disease)

---

**LYMP-M-004: Pleural Involvement - Effusion + Thickening + Adenopathy**
```
Findings:        pleural_effusion, pleural_thickening, mediastinal_lymphadenopathy
Expected Primary: lymph_node_disease
Expected Syndrome: lymphoma_pleural_involvement
Expected Alternatives: []
Confidence Target: 80-85%
```
**Rationale:** Secondary pleural disease with systemic lymphoma.
**Assessment Criteria:**
- ✅ PASS: Syndrome detected = "lymphoma_pleural_involvement"
- ✅ PASS: Associated lymphadenopathy emphasized (supports lymphoma diagnosis)

---

#### Hard Cases (3 cases) — Diagnostic Challenges

**LYMP-H-001: Lymphoma vs Sarcoidosis Differentiation**
```
Findings:        hilar_lymphadenopathy, mediastinal_lymphadenopathy, centrilobular_nodules, ground_glass
Expected Primary: lymph_node_disease
Expected Syndrome: lymphoma_nodal_pulmonary
Expected Alternatives: [sarcoidosis_stage_2]
Confidence Target: 60-75%
```
**Rationale:** Nearly identical imaging presentation — differentiation requires clinical context.
**Edge Case:** Both diseases present with bilateral adenopathy + centrilobular pattern
**Assessment Criteria:**
- ✅ PASS: Lymphoma recognized as primary finding
- ✅ PASS: Sarcoidosis suggested as key differential (appropriate)
- ⚠️ CONCERN: Should note that imaging alone cannot distinguish; clinical history/biopsy needed

---

**LYMP-H-002: Pleural Lymphoma vs Mesothelioma**
```
Findings:        pleural_effusion, pleural_thickening, pleural_nodules, rib_involvement, mediastinal_lymphadenopathy
Expected Primary: lymph_node_disease
Expected Syndrome: lymphoma_pleural_involvement
Expected Alternatives: [mesothelioma, pleural_disease_malignant]
Confidence Target: 50-70%
```
**Rationale:** Challenging differentiation — rib involvement and pleural nodules present in both.
**Edge Case:** Presence of mediastinal lymphadenopathy favors lymphoma, but not definitive
**Assessment Criteria:**
- ✅ PASS: Lymphoma pleural involvement recognized
- ✅ PASS: Mesothelioma appropriately listed as major differential
- ✅ PASS: Tissue diagnosis (pleural biopsy) emphasized as necessary

---

**LYMP-H-003: Advanced Disease with Massive Multisite Involvement**
```
Findings:        mediastinal_lymphadenopathy, hilar_lymphadenopathy, consolidation, centrilobular_nodules, pleural_effusion, reticulation
Expected Primary: lymph_node_disease
Expected Syndrome: lymphoma_nodal_pulmonary
Expected Alternatives: [sarcoidosis_stage_2]
Confidence Target: 60-70%
```
**Rationale:** Extensive disease with nodal, pulmonary, and pleural manifestations.
**Edge Case:** Massive extent could suggest either advanced lymphoma or severe sarcoidosis
**Assessment Criteria:**
- ✅ PASS: Advanced lymphoma recognized
- ✅ PASS: Extensive disease burden noted (important for staging)
- ✅ PASS: Alternatives acknowledged (extensive sarcoidosis also possible radiographically)
- ⚠️ CONCERN: Should note high likelihood of tissue diagnosis needed (ambiguous on imaging alone)

---

## Expected Outcomes & Success Criteria

### Overall Target Performance

| Disease | Cases | Easy | Moderate | Hard | Overall |
|---------|-------|------|----------|------|---------|
| **Sarcoidosis** | 10 | >90% (3) | >80% (4) | >60% (3) | >76% |
| **Lymphoma** | 10 | >90% (3) | >80% (4) | >60% (3) | >76% |
| **COMBINED** | **20** | **>90%** | **>80%** | **>60%** | **>76%** |

**Overall Expected:** >76% accuracy on all lymph node disease cases

---

### Syndrome Detection Targets

| Syndrome | Expected Cases | Detection Rate |
|----------|---|---|
| sarcoidosis_stage_1 | 2 | >85% |
| sarcoidosis_stage_2 | 5 | >80% |
| sarcoidosis_stage_3 | 2 | >65% |
| sarcoidosis_fibrotic | 1 | >50% |
| lymphoma_predominantly_nodal | 3 | >85% |
| lymphoma_nodal_pulmonary | 4 | >75% |
| lymphoma_pleural_involvement | 3 | >70% |

---

### No False Positives Target
- ✅ Stage I should NOT be called Stage II (requires parenchymal findings)
- ✅ Predominantly nodal should NOT be called nodal+pulmonary (requires significant parenchymal disease)
- ✅ Benign lymphadenopathy should NOT be called lymphoma (requires aggressive features/clinical context)
- ✅ Sarcoidosis should NOT be missed when adenopathy + centrilobular pattern present

---

## Validation Execution Plan

### Phase 1: System Readiness (Pre-Validation)
```
✅ Check: All JSON files load without errors
✅ Check: Syndrome Engine can parse sarcoidosis_rules.json
✅ Check: Syndrome Engine can parse lymphoma_rules.json
✅ Check: New syndromes integrate with existing system
✅ Check: 116 existing unit tests still pass (no regression)
```

### Phase 2: Run Lymph Node Validation Suite
```
Command: python -m clinical_validation.run_challenging_validation --filter="SARC|LYMP"
Expected Output: 
  - 20 lymph node disease cases processed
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

- [ ] Syndrome Engine loads sarcoidosis_rules.json without errors
- [ ] Syndrome Engine loads lymphoma_rules.json without errors
- [ ] Bilateral hilar adenopathy alone → sarcoidosis_stage_1 detected
- [ ] Bilateral adenopathy + ground glass → sarcoidosis_stage_2 detected
- [ ] Reticulation without adenopathy → sarcoidosis_stage_3 detected
- [ ] Honeycombing + fibrosis → sarcoidosis_fibrotic detected
- [ ] Massive mediastinal adenopathy alone → lymphoma_predominantly_nodal detected
- [ ] Adenopathy + centrilobular/ground glass → lymphoma_nodal_pulmonary detected
- [ ] Pleural effusion + adenopathy → lymphoma_pleural_involvement detected
- [ ] All 116 existing unit tests still pass
- [ ] No regressions in UIP, TB, pleural, sarcoidosis diagnoses
- [ ] API /analyze endpoint works with new lymph node disease cases

---

## Known Limitations & Future Work

### Current Limitations
1. **Cannot distinguish sarcoidosis from lymphoma on imaging alone:** Both present with bilateral adenopathy + centrilobular pattern; requires clinical history and biopsy
2. **Cannot diagnose systemic sarcoidosis involvement:** CT shows only thoracic findings; cardiac, neurological, ocular involvement requires other imaging
3. **Cannot assess lymphoma type or stage:** Imaging cannot distinguish Hodgkin from NHL; staging requires PET-CT and additional sites
4. **Fibrosis patterns overlap with IPF:** Stage III sarcoidosis and advanced IPF nearly identical radiographically
5. **Cannot predict prognosis:** Sarcoidosis has 90% spontaneous remission rate; imaging cannot distinguish self-limited from progressive disease
6. **Pleural disease requires tissue diagnosis:** Pleural lymphoma, mesothelioma, reactive effusion difficult to distinguish on imaging

### Future Enhancements
1. Integration with PET-CT SUV metrics for lymphoma staging
2. Temporal tracking comparing prior studies to assess disease progression
3. Quantitative lymph node measurement and volumetry
4. Integration with ACE levels, calcium levels for sarcoidosis assessment
5. Support for extrathoracic involvement assessment
6. ML-based node characterization (benign vs malignant features)

---

## Success Criteria Summary

✅ **VALIDATION PASSES IF:**
- Easy cases show >90% accuracy
- Moderate cases show >80% accuracy
- Hard cases show >60% accuracy
- No false positives (Stage I not called Stage II, benign not called lymphoma)
- 116 existing unit tests still pass
- All 7 new syndromes detectable from validation cases

🚀 **SYSTEM READY FOR DEPLOYMENT IF:**
- All above criteria met
- No regressions in other disease categories
- Documentation aligns with actual system behavior
- Validation cases cover spectrum of presentations

---

**Status:** Ready for validation testing  
**Expected Validation Timeline:** 2-4 hours  
**Expected Result:** >75% overall accuracy on lymph node disease cases

