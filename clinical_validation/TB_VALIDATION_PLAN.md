# TUBERCULOSIS VALIDATION PLAN
**Version:** 1.0  
**Date:** 2026-06-21  
**Status:** Ready for Validation Testing

---

## Overview

This validation plan outlines the testing strategy for the Tuberculosis Expansion Package v1. The package adds TB detection capability to the OGK CT Expert Navigator system through addition of:
- 3 new radiological patterns (tree_in_bud, hilar_lymphadenopathy, mediastinal_lymphadenopathy)
- 1 new rule engine (tuberculosis_rules.json)
- 6 TB-specific syndromes
- 10 clinical validation cases

---

## Validation Cases Summary

### Easy Cases (3 cases) — Textbook Presentations
These cases present classic TB features that should be clearly detected.

#### TB-E-001: Classic Cavitary TB
```
Findings:        cavitation + apical_predominance + consolidation + tree_in_bud
Expected Primary: tuberculosis
Expected Syndrome: pulmonary_tb_cavitary
Expected Alternatives: []
Confidence Target: >95%
```
**Rationale:** All four cardinal TB features present. Cavitation is highly specific for TB. Apical location with endobronchial spread creates textbook presentation.
**Edge Case:** None (straightforward)
**Assessment Criteria:** 
- ✅ PASS: Syndrome detected = "pulmonary_tb_cavitary"
- ✅ PASS: No false alternatives suggested
- ⚠️ FLAG: If honeycombing detected (would decrease TB confidence)

---

#### TB-E-002: Active TB Without Cavitation
```
Findings:        consolidation + apical_predominance + hilar_lymphadenopathy + tree_in_bud
Expected Primary: tuberculosis
Expected Syndrome: pulmonary_tb_noncavitary
Expected Alternatives: []
Confidence Target: >90%
```
**Rationale:** Active TB without cavitation. Upper lobe consolidation with lymphadenopathy and endobronchial spread indicate infection. Common in early-stage TB.
**Edge Case:** None (clear features)
**Assessment Criteria:**
- ✅ PASS: Syndrome detected = "pulmonary_tb_noncavitary"
- ✅ PASS: Apical location emphasized in reasoning
- ⚠️ FLAG: If fungal infection suggested as alternative (clinical context should differentiate)

---

#### TB-E-003: Simple Cavitary Presentation
```
Findings:        cavitation + consolidation + apical_predominance
Expected Primary: tuberculosis
Expected Syndrome: pulmonary_tb_cavitary
Expected Alternatives: []
Confidence Target: >90%
```
**Rationale:** Minimal findings but classic combination. Cavitation alone in apical location is highly suspicious. Consolidation around cavity indicates active disease.
**Edge Case:** Cavitation could be fungal or malignant (lung cancer) — clinical context needed
**Assessment Criteria:**
- ✅ PASS: Syndrome detected = "pulmonary_tb_cavitary"
- ⚠️ FLAG: If malignancy or fungal suggested (not wrong, but TB should be primary differential)
- ⚠️ FLAG: If no syndrome detected (cavitation requirement not met)

---

### Moderate Cases (4 cases) — Real-World Complexity
These cases present actual clinical scenarios with mixed or partially-present features.

#### TB-M-001: TB with Lymphadenitis Focus
```
Findings:        consolidation + apical_predominance + mediastinal_lymphadenopathy
Expected Primary: tuberculosis
Expected Syndrome: tb_lymphadenitis
Expected Alternatives: [sarcoidosis]
Confidence Target: 70-85%
```
**Rationale:** TB presentation focused on lymph node involvement rather than parenchymal consolidation. Mediastinal involvement suggests active lymphadenitis.
**Edge Case:** Sarcoidosis also presents with mediastinal lymphadenopathy (bilateral symmetric) — differentiation challenging without additional features
**Assessment Criteria:**
- ✅ PASS: Syndrome detected = "tb_lymphadenitis"
- ✅ PASS: TB recognized as primary differential
- ✅ PASS: Sarcoidosis suggested as alternative
- ⚠️ FLAG: If TB not suggested (would miss diagnosis in TB-endemic region)
- ⚠️ FLAG: If unilateral vs bilateral distinction missed (bilateral = more likely sarcoid)

---

#### TB-M-002: Endobronchial Spread Pattern
```
Findings:        tree_in_bud + apical_predominance + consolidation + centrilobular_nodules
Expected Primary: tuberculosis
Expected Syndrome: tb_endobronchial_spread
Expected Alternatives: []
Confidence Target: 80-90%
```
**Rationale:** Progressive airway involvement pattern. Tree-in-bud with centrilobular distribution around consolidation indicates TB spreading through bronchial tree.
**Edge Case:** None (tree-in-bud + apical is fairly specific)
**Assessment Criteria:**
- ✅ PASS: Syndrome detected = "tb_endobronchial_spread"
- ✅ PASS: Centrilobular distribution recognized
- ⚠️ FLAG: If hypersensitivity pneumonitis suggested (HP also has tree-in-bud pattern — clinical context critical)

---

#### TB-M-003: Post-TB Fibrotic Sequelae
```
Findings:        reticulation + apical_predominance + traction_bronchiectasis
Expected Primary: tuberculosis
Expected Syndrome: post_tb_fibrotic_changes
Expected Alternatives: [uip]
Confidence Target: 60-75%
```
**Rationale:** Chronic TB sequelae with apical scarring. Reticulation and traction present, but no active consolidation or cavitation.
**Edge Case:** Difficult to distinguish from UIP (both have reticulation + traction). Apical location is TB marker.
**Assessment Criteria:**
- ✅ PASS: Syndrome detected = "post_tb_fibrotic_changes"
- ✅ PASS: UIP suggested as alternative (correct differential)
- ✅ PASS: TB primary if apical distribution emphasized
- ⚠️ FLAG: If basilar or diffuse described (would favor UIP)
- ⚠️ FLAG: If honeycombing detected (would favor UIP)

---

#### TB-M-004: TB with Airway Obstruction
```
Findings:        consolidation + apical_predominance + hilar_lymphadenopathy + air_trapping
Expected Primary: tuberculosis
Expected Syndrome: pulmonary_tb_noncavitary
Expected Alternatives: []
Confidence Target: 75-85%
```
**Rationale:** TB with secondary bronchial obstruction. Air trapping suggests bronchiolar involvement without needing explicit tree-in-bud pattern.
**Edge Case:** Air trapping present — could suggest HP or bronchiolar disease (clinical context differentiates)
**Assessment Criteria:**
- ✅ PASS: Syndrome detected (cavitary or noncavitary TB)
- ✅ PASS: Air trapping interpreted as bronchiolar involvement, not primary finding
- ⚠️ FLAG: If HP suggested as primary (would miss TB diagnosis)

---

### Hard Cases (3 cases) — Diagnostic Challenges
These cases test the system's ability to handle atypical or overlapping presentations.

#### TB-H-001: Cavitation with Atypical Features
```
Findings:        cavitation + ground_glass + consolidation
Expected Primary: tuberculosis
Expected Syndrome: pulmonary_tb_cavitary
Expected Alternatives: [fungal_infection]
Confidence Target: 60-75%
```
**Rationale:** Cavitation present but lacks clear apical predominance. Surrounding ground glass suggests inflammatory response, which can be seen with both TB and fungal infections.
**Edge Case:** Thick-walled cavitation + ground glass halo could represent histoplasmosis or coccidioidomycosis (geographic/clinical context needed)
**Assessment Criteria:**
- ✅ PASS: TB recognized as primary (cavitation is specific)
- ✅ PASS: Fungal infection suggested as alternative (appropriate differential)
- ⚠️ CONCERN: If apical predominance not explicitly stated, differential becomes challenging
- ⚠️ FLAG: If consolidation around cavity misinterpreted as aspergilloma (would be wrong entity)
- **Clinical Note:** "Mark as 'suspicious for TB with cavitation — rule out fungal' if geographic/risk factors suggest fungal disease"

---

#### TB-H-002: Tree-in-Bud Without Clear Distribution
```
Findings:        consolidation + tree_in_bud + hilar_lymphadenopathy
Expected Primary: tuberculosis
Expected Syndrome: tb_endobronchial_spread
Expected Alternatives: [hypersensitivity_pneumonitis]
Confidence Target: 50-70%
```
**Rationale:** Tree-in-bud pattern with lymphadenopathy, but apical predominance not explicitly stated. Could represent TB endobronchial disease OR HP with nodal involvement.
**Edge Case:** Both TB and HP can present with tree-in-bud + lymph nodes. Clinical history (antigen exposure vs TB risk factors) is critical.
**Assessment Criteria:**
- ✅ PASS: TB considered in differential
- ✅ PASS: HP suggested as alternative (both are valid differentials)
- ⚠️ FLAG: If distribution not clarified (system should ask about apical vs diffuse location)
- ⚠️ CONCERN: If only one diagnosis suggested without listing alternative
- **Clinical Note:** "Differential resolution requires: (1) apical location → TB more likely, or (2) diffuse location → HP more likely"

---

#### TB-H-003: Advanced Fibrosis with Mixed Features
```
Findings:        reticulation + traction_bronchiectasis + pleural_thickening + ground_glass
Expected Primary: tuberculosis
Expected Syndrome: post_tb_fibrotic_changes
Expected Alternatives: [fibrotic_nsip, uip]
Confidence Target: 40-60%
```
**Rationale:** Severe chronic disease with mixed fibrotic findings. Could represent end-stage TB fibrosis OR idiopathic fibrotic disease (UIP/NSIP).
**Edge Case:** Extremely difficult case — fibrotic pattern alone cannot differentiate without clinical history, imaging comparison, or apical distribution clarity
**Assessment Criteria:**
- ⚠️ FLAG: If TB confidence too high (chronic fibrosis indistinguishable from UIP without clinical context)
- ✅ PASS: If TB suggested with UIP/NSIP alternatives (appropriate differential)
- ✅ PASS: If confidence score reflects uncertainty (40-60% range appropriate)
- ⚠️ CONCERN: If pleural thickening over-interpreted (can be seen in both TB and UIP)
- **Clinical Note:** "This case requires clinical history to resolve — prior TB diagnosis or current TB symptoms would favor TB; progressive dyspnea in non-endemic region would favor UIP"

---

## Expected Outcomes & Success Criteria

### Overall Target Performance
| Metric | Target | Rationale |
|--------|--------|-----------|
| Easy Cases (TB-E-*) | >90% accuracy | Textbook presentations should be clearly recognized |
| Moderate Cases (TB-M-*) | >75% accuracy | Real-world complexity expected, but primary diagnosis should be correct |
| Hard Cases (TB-H-*) | >50% accuracy | Challenging differentials; accuracy limited without clinical context |
| **Overall** | **>72% accuracy** | (3×90 + 4×75 + 3×50) / 10 = 72% |

### Syndrome Detection Target
| Syndrome | Expected Cases | Detection Rate |
|----------|---|---|
| pulmonary_tb_cavitary | 3 (E-001, E-003, H-001) | >95% |
| pulmonary_tb_noncavitary | 2 (E-002, M-004) | >85% |
| tb_endobronchial_spread | 2 (M-002, H-002) | >80% |
| post_tb_fibrotic_changes | 2 (M-003, H-003) | >70% |
| tb_lymphadenitis | 1 (M-001) | >85% |

### No False Positives Target
- ✅ Honeycombing should NOT be detected in TB cases (would be negative finding)
- ✅ Extensive traction bronchiectasis should NOT be primary finding (suggests chronic fibrosis, not active TB)
- ✅ Basilar consolidation should NOT drive TB diagnosis (TB is apical disease)

---

## Validation Execution Plan

### Phase 1: System Readiness (Pre-Validation)
```
✅ Check: All JSON files load without errors
✅ Check: Syndrome Engine can parse tuberculosis_rules.json
✅ Check: New patterns (tree_in_bud, lymphadenopathy) integrate with existing patterns
✅ Check: 116 existing unit tests still pass (no regression)
```

### Phase 2: Run TB Validation Suite
```
Command: python -m clinical_validation.run_challenging_validation --filter="TB"
Expected Output: 
  - 10 TB cases processed
  - Results per case with syndrome detection
  - Accuracy metrics (primary, syndrome, alternatives, clinically_acceptable)
```

### Phase 3: Analyze Results
```
✅ Review each case result
✅ Compare expected vs actual syndrome
✅ Identify any false positives (e.g., honeycombing detected)
✅ Document edge cases or unexpected behaviors
✅ Check confidence scores are appropriate
```

### Phase 4: Create TB Validation Report
```
Output: clinical_validation/TB_VALIDATION_REPORT.md
Include:
  - Case-by-case results
  - Accuracy breakdown by difficulty
  - Edge cases identified
  - Recommendations for refinement
```

---

## Integration Testing Checklist

- [ ] Syndrome Engine loads tuberculosis_rules.json without errors
- [ ] New patterns (tree_in_bud, hilar_lymphadenopathy, mediastinal_lymphadenopathy) are recognized
- [ ] Cavitation + apical_predominance → pulmonary_tb_cavitary syndrome detected
- [ ] Tree-in-bud + apical → tb_endobronchial_spread syndrome detected
- [ ] Reticulation + apical + traction (no consolidation) → post_tb_fibrotic_changes detected
- [ ] Honeycombing presence does NOT trigger TB syndromes (negative feature)
- [ ] Basilar distribution does NOT drive TB diagnosis
- [ ] All 116 existing unit tests still pass
- [ ] No regressions in UIP, HP, NSIP, OP, infection diagnoses
- [ ] API /analyze endpoint still works with new TB cases

---

## Known Limitations & Future Work

### Current Limitations
1. **No geographic context:** System doesn't weight TB higher in endemic regions
2. **No clinical history:** Can't use "known TB history" or "recent exposure" as inputs
3. **Can't distinguish TB from fungal cavitation:** Imaging alone insufficient; need clinical context
4. **Miliary TB not fully testable:** Requires miliary_nodules pattern (not yet in system)
5. **No temporal tracking:** Can't compare with prior studies to assess response to therapy

### Future Enhancements
1. Add geographic prevalence weighting
2. Integrate clinical context (symptoms, risk factors, TB history)
3. Add miliary_nodules pattern for disseminated TB detection
4. Support temporal analysis (progression/regression on serial imaging)
5. Add aspergilloma detection (fungal colonization in TB cavities)
6. Add TB complications (pneumothorax, bronchopleural fistula, hemoptysis)

---

## Success Criteria Summary

✅ **VALIDATION PASSES IF:**
- Easy cases (TB-E-*) show >90% accuracy
- Moderate cases (TB-M-*) show >75% accuracy
- Hard cases (TB-H-*) show >50% accuracy
- No false positives (honeycombing or basilar patterns don't drive TB diagnosis)
- 116 existing unit tests still pass
- TB syndromes detected for all 10 TB cases

🚀 **SYSTEM READY FOR DEPLOYMENT IF:**
- All above criteria met
- No regressions in other disease categories
- TB documentation (TUBERCULOSIS_ENGINE.md) aligns with actual system behavior
- Validation cases cover spectrum of TB presentations

---

## Post-Validation Workflow

### If Validation Passes ✅
1. Commit TB expansion package to main branch
2. Tag as "TB-v1.0" release
3. Update system documentation with TB capabilities
4. Deploy to production

### If Validation Fails ⚠️
1. Analyze failure patterns
2. Determine if issue is pattern definition or rule triggering
3. Refine JSON definitions (no code changes)
4. Re-run validation
5. Document lessons learned

---

**Status:** Ready for validation testing  
**Expected Validation Timeline:** 2-4 hours  
**Expected Result:** >70% overall accuracy on TB cases

