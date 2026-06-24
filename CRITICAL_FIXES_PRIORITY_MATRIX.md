# CRITICAL FIXES — PRIORITY MATRIX & IMPLEMENTATION ROADMAP

**Prepared For:** Development Team  
**Date:** 2026-06-23  
**Timeline:** 10-14 weeks to production deployment

---

## PRIORITY MATRIX: Urgency vs. Effort

```
EFFORT (Complexity)
^
|    [C2] Syndrome Naming (1h)
|
| [C1] ID Leaks (1d) ─────────── [B2] Audit Trail (1d)
|                                      |
| [B1] NSIP (1d) ─────────────────── [B4] Focal Scar (1d)
|          |                              |
|   [P0-D] HP Minimal (1d) ────── [B3] Bronchiolitis (1d)
|               |                           |
|   [P0-C] Focal Patterns (1d) ── [B5] Focal vs Diffuse (2d)
|                    |                      |
|      [P0-B] Halo Sign (1d) ──────────────┤
|                 |                         |
|           [P0-A] Contradiction (1d)      |
|                         |                |
|                    [P0-E] Location Override (2d)
|
└─────────────────────────────────────────────────────────────> IMPACT
  1d    2d    3d    4d    5d    6d    7d    8d    9d   10d   11d
```

**Legend:**
- **P0** = CRITICAL (blocks deployment, must fix this week)
- **B** = HIGH (major accuracy, must fix before Phase 1 pilot)
- **C** = MEDIUM (quality/polish, can defer if time-constrained)

---

## WEEK-BY-WEEK IMPLEMENTATION PLAN

### WEEK 1: CRITICAL BLOCKERS (P0) — 5-6 Days Total

**Goal:** Get system from 45% to 80% ready for pilot consideration

#### Day 1: Location Override Architecture
**File:** `src/core/question_engine.py`  
**Complexity:** Medium (refactor, not just add)  
**Effort:** 1.5-2 days

**What to Do:**
1. Create `_should_prioritize_location_context()` method (150 lines)
   - Input: syndrome, findings, location_state, evidence_scores, diagnostic_stage
   - Output: boolean (prioritize location or not?)
   - Logic: focal→yes, empty→yes, diffuse+syndrome→no, locked→no
2. Refactor `select_next_question()` to use conditional priority (20 lines modified)
3. Add integration with diagnostic lock status (10 lines)
4. Test: All 25 question sequencing scenarios

**Success Criteria:**
- [ ] Focal patterns ask pattern questions (not location) first
- [ ] Diffuse patterns ask discriminators (not location) after syndrome forms
- [ ] Locked diagnoses skip to completion
- [ ] 25/25 test scenarios pass

**Tests to Run:**
```bash
pytest tests/test_question_sequencing_regression.py::test_location_priority_* -v
pytest tests/test_question_sequencing_regression.py::test_discriminator_* -v
```

---

#### Days 2-2.5: Halo Sign Detection
**Files:** 
- `src/core/syndrome_formation_engine.py`
- `src/core/diagnostic_evidence_engine.py`
- `src/core/diagnostic_evidence_map.py`

**Complexity:** Low (add rules and weights)  
**Effort:** 1 day

**What to Do:**
1. Add halo sign rule to SyndromeFormationEngine (10 lines)
   ```python
   if "halo_sign" in findings:
       # Halo is pathognomonic for invasive fungal → acute_infection
       return SyndromeResult(
           primary_syndrome="acute_infection",
           confidence=0.95,  # Very high confidence
           supporting_patterns=["halo_sign", "nodule", "ground_glass"]
       )
   ```

2. Add halo_sign weights to evidence map (8 lines)
   ```python
   EVIDENCE_MAP["fibrotic_hp"]["halo_sign"] = -10  # Opposes HP
   EVIDENCE_MAP["acute_infection"]["halo_sign"] = +15  # Strong support
   EVIDENCE_MAP["organizing_pneumonia"]["halo_sign"] = -8  # Opposes OP
   ```

3. Add focal ground glass rule (10 lines)
   ```python
   if "focal_process" in findings and "ground_glass" in findings:
       return SyndromeResult(primary_syndrome="localized_inflammatory")
   ```

**Success Criteria:**
- [ ] A4 test (halo + nodule → acute_infection)
- [ ] D3 test (halo + consolidation → acute_infection, not OP)
- [ ] Halo sign correctly weights all diagnoses
- [ ] Focal ground glass triggers localized_inflammatory

**Tests to Run:**
```bash
pytest tests/test_clinical_logic_regression.py::test_halo_sign_* -v
pytest tests/test_clinical_logic_regression.py::test_focal_* -v
```

---

#### Days 2.5-3.5: Contradiction Detection
**File:** `src/core/clinical_facts_registry.py`  
**Complexity:** Very Low  
**Effort:** 1 day (code: 30 min, tests: 30 min)

**What to Do:**
1. Add exception classes (10 lines)
   ```python
   class ContradictionError(ValueError):
       """Raised when contradiction detected."""
       pass
   
   class PresenceContradictionError(ContradictionError):
       """Raised when both X and no_X present."""
       pass
   ```

2. Add validation check in `register_findings()` (15 lines)
   ```python
   def _check_contradiction(self, concept, new_status):
       if concept in self.facts:
           existing_status = self.facts[concept].status
           if existing_status != new_status:
               raise PresenceContradictionError(
                   f"Contradiction: {concept} already {existing_status}, "
                   f"cannot change to {new_status}"
               )
   
   # Call before: self.facts[concept] = fact
   self._check_contradiction(concept, new_status)
   ```

3. Update workflow to catch exceptions (5 lines)
   ```python
   try:
       registry.register_findings(findings)
   except PresenceContradictionError as e:
       return WorkflowError(message=str(e), type="contradiction")
   ```

**Success Criteria:**
- [ ] Registry raises PresenceContradictionError when X + no_X attempted
- [ ] All 5 presence contradictions detected (honeycombing, reticulation, consolidation, air_trapping, cavitation)
- [ ] Workflow handles exception gracefully
- [ ] API returns 400 error with contradiction message

**Tests to Run:**
```bash
pytest tests/test_contradiction_detection_regression.py::test_*_contradiction -v
```

---

#### Days 3.5-4.5: HP Minimal Pattern Recognition
**File:** `src/core/syndrome_formation_engine.py`  
**Complexity:** Low  
**Effort:** 1 day

**What to Do:**
1. Modify HP detection rule (25 lines)
   ```python
   # OLD (restrictive):
   if all([
       "air_trapping" in findings,
       "mosaic_attenuation" in findings,
       "reticulation" in findings,
       "centrilobular_nodules" in findings
   ]):
       return fibrotic_hp
   
   # NEW (recognizes variants):
   if ("air_trapping" in findings or "mosaic_attenuation" in findings):
       if ("centrilobular_nodules" in findings or "tree_in_bud" in findings):
           return fibrotic_hp_minimal
   
   if all([
       "air_trapping" in findings,
       "mosaic_attenuation" in findings,
       "reticulation" in findings
   ]):
       return fibrotic_hp_classic
   
   if all([
       "reticulation" in findings,
       "centrilobular_nodules" in findings,
       "no_honeycombing" in findings,
       "no_air_trapping" not_in findings
   ]):
       return fibrotic_hp_early  # Early-stage HP
   ```

2. Update DiagnosticEvidenceEngine with HP variant weights (15 lines)
   ```python
   if syndrome == "fibrotic_hp_minimal":
       uip_score -= 2  # Less likely UIP
       hp_score += 8  # More likely HP
   if syndrome == "fibrotic_hp_early":
       hp_score += 6
       uip_score -= 3
   ```

**Success Criteria:**
- [ ] B2 test (air_trapping + mosaic + upper_lobe → fibrotic_hp)
- [ ] B3 test (centrilobular + no_reticulation → fibrotic_hp_early)
- [ ] B1 test (centrilobular + tree_in_bud + air_trapping → fibrotic_hp_minimal)
- [ ] System recognizes 3 HP variants

**Tests to Run:**
```bash
pytest tests/test_clinical_logic_regression.py::test_hp_* -v
```

---

#### Day 4.5-5: Focal Patterns Detection
**File:** `src/core/syndrome_formation_engine.py`  
**Complexity:** Low  
**Effort:** 1 day

**What to Do:**
1. Add focal ground glass rule (already in halo sign fix, verify)
2. Add focal consolidation rule (10 lines)
   ```python
   if "consolidation" in findings and "focal_process" in findings:
       if "halo_sign" in findings:
           return "acute_infection"  # Fungal/invasive
       elif "air_bronchogram" in findings:
           return "organizing_pneumonia"
       else:
           return "lobar_pneumonia"
   ```

3. Add focal cavitation rule (8 lines)
   ```python
   if "cavitation" in findings and "focal_process" in findings:
       return "necrotizing_infection"
   ```

**Success Criteria:**
- [ ] A1 test (focal ground glass → localized_inflammatory)
- [ ] A2 test (focal ground glass + no_reticulation → localized_inflammatory)
- [ ] A5 test (focal + cavitation + pleural_effusion → necrotizing_infection)
- [ ] Focal patterns detected with appropriate syndromes

**Tests to Run:**
```bash
pytest tests/test_clinical_logic_regression.py::test_focal_* -v
```

---

#### Day 5: Bronchiolitis Pattern
**File:** `src/core/syndrome_formation_engine.py`  
**Complexity:** Very Low  
**Effort:** 0.5 day

**What to Do:**
1. Add bronchiolitis + tree-in-bud rule (8 lines)
   ```python
   if "tree_in_bud" in findings and "bronchiolitis_pattern" in findings:
       return "acute_infection"
   ```

**Success Criteria:**
- [ ] B4 test (tree_in_bud + bronchiolitis_pattern → acute_infection)
- [ ] D4 test (tree_in_bud + centrilobular + no_consolidation → acute_infection)

**Tests to Run:**
```bash
pytest tests/test_clinical_logic_regression.py::test_bronchiolitis_* -v
```

---

### AFTER WEEK 1: REGRESSION TESTING (2-3 Days)

**Run Complete Regression Suite:**
```bash
cd /Users/dr.murzalin/Projects/OGK-CT-Expert-Navigator
pytest tests/test_clinical_logic_regression.py -v
pytest tests/test_question_sequencing_regression.py -v
pytest tests/test_contradiction_detection_regression.py -v
# Expect: 90%+ pass rate on critical tests
```

**Expected Results After Week 1:**
- Clinical logic: 17/30 → 25/30 (83.3%)
- Question sequencing: 0/25 → 22/25 (88%)
- Contradiction detection: 9/15 → 15/15 (100%)
- **System readiness: 45% → 80%** ✓ Pilot-eligible

---

## WEEK 2: HIGH-PRIORITY FIXES (B1-B5) — 5 Days Total

**Goal:** Get system to 90%+ accuracy, ready for Phase 1 pilot planning

#### Day 6: NSIP-Specific Discrimination (B1)
**File:** `src/core/diagnostic_evidence_engine.py`  
**Effort:** 1 day

**What to Do:**
```python
if ("reticulation" in findings and 
    "ground_glass" in findings and 
    "no_honeycombing" in findings):
    nsip_score += 8
    uip_score -= 3
    hp_score -= 2
```

**Tests:**
```bash
pytest tests/test_clinical_logic_regression.py::test_nsip_* -v
```

---

#### Day 7: Focal Scar Detection (B4)
**File:** `src/core/syndrome_formation_engine.py`  
**Effort:** 1 day

**What to Do:**
```python
if ("focal_process" in findings and 
    ("upper_lobe" in findings or "unilateral" in findings) and
    "no_traction" in findings and
    "reticulation" in findings):
    return "localized_fibrotic_scar_pattern"
```

**Tests:**
```bash
pytest tests/test_clinical_logic_regression.py::test_focal_scar_* -v
```

---

#### Day 8: Audit Trail Implementation (B2)
**File:** `src/core/clinical_facts_registry.py`  
**Effort:** 1 day

**What to Do:**
1. Add audit_trail list in __init__ (2 lines)
2. Add logging after registration (8 lines)
3. Add query methods for audit history (20 lines)
4. Update tests (15 lines)

---

#### Days 9-10: Focal vs Diffuse Discriminators (B5)
**File:** `src/core/question_engine.py`  
**Effort:** 2 days

**What to Do:**
Add discriminators to distinguish focal from diffuse patterns when ambiguous.

---

### WEEKS 3-4: MEDIUM-PRIORITY FIXES (C1-C2) — 3-5 Days

#### Day 11: Diagnosis ID Leak Fix (C1)
**File:** `src/core/report_engine.py`  
**Effort:** 1 day

Create mapping layer:
```python
DIAGNOSIS_NAMES = {
    "necrotizing_infection": "Necrotizing Infection",
    "acute_infection": "Acute Infection",
    # ... all 24 IDs
}

def format_diagnosis_for_report(diagnosis_id):
    return DIAGNOSIS_NAMES.get(diagnosis_id, diagnosis_id)
```

#### Day 12: Syndrome Naming Standardization (C2)
**File:** `src/core/syndrome_formation_engine.py`  
**Effort:** 1 day

Choose convention and rename all syndromes consistently.

---

## TESTING VALIDATION CHECKLIST

### After Each Fix Day

```
Day 1 (Location Override):
  [ ] Run: pytest tests/test_question_sequencing_regression.py -v
  [ ] Check: 25/25 tests pass
  [ ] Manual: Test location-first scenarios in workflow

Day 2 (Halo Sign):
  [ ] Run: pytest tests/test_clinical_logic_regression.py::test_halo* -v
  [ ] Check: A4, D3 tests pass
  [ ] Manual: Verify halo sign weights across diagnoses

Day 3 (Contradiction):
  [ ] Run: pytest tests/test_contradiction_detection_regression.py -v
  [ ] Check: 5/5 presence contradictions caught
  [ ] Manual: Try registering honeycombing + no_honeycombing

Day 4 (HP Minimal):
  [ ] Run: pytest tests/test_clinical_logic_regression.py::test_hp* -v
  [ ] Check: B1, B2, B3 tests pass
  [ ] Manual: Verify HP variants detected

Day 5 (Focal Patterns):
  [ ] Run: pytest tests/test_clinical_logic_regression.py::test_focal* -v
  [ ] Check: A1, A2, A5 tests pass
  [ ] Manual: Verify focal ground glass recognized

Day 5b (Bronchiolitis):
  [ ] Run: pytest tests/test_clinical_logic_regression.py::test_bronchiolitis* -v
  [ ] Check: B4, D4 tests pass
  [ ] Manual: Verify airway patterns recognized

End of Week 1:
  [ ] Run: pytest tests/ -v (ALL tests)
  [ ] Check: 90%+ pass rate
  [ ] Manual: Clinical team review of 5 representative scenarios
  [ ] Document: Update PROGRESS.md with results
```

---

## DEPLOYMENT GO/NO-GO GATE

### Before Phase 1 Pilot Deployment (After Week 1-2 Fixes)

**Must Pass ALL Checks:**

**Clinical Logic:**
- [ ] Group A (Focal): ≥80% (was 0%)
- [ ] Group B (HP): ≥80% (was 20%)
- [ ] Group C (ILD): ≥90% (was 80%)
- [ ] Group D (Infection): ≥85% (was 60%)
- [ ] Overall: ≥85% (was 57%)

**Question Sequencing:**
- [ ] Location-focal scenarios: 100%
- [ ] Location-empty scenarios: 100%
- [ ] Diffuse+syndrome scenarios: ≥90%
- [ ] Overall: ≥90% (was 0%)

**Data Integrity:**
- [ ] Contradiction detection: 100%
- [ ] Audit trail creation: 100%
- [ ] Registry consistency: 100%

**Report Quality:**
- [ ] Diagnosis ID leaks: 0 (was 24)
- [ ] Clinical names: 100% correct
- [ ] Professional appearance: YES

**Regression Tests:**
- [ ] 250+ tests: ≥95% pass
- [ ] Critical tests: 100% pass
- [ ] No unexpected failures: TRUE

**System Performance:**
- [ ] Response time: <5 seconds
- [ ] No crashes: TRUE
- [ ] Memory stable: TRUE

**Clinical Team Review:**
- [ ] 50 test scenarios reviewed: YES
- [ ] Acceptance rate: ≥95%
- [ ] No safety concerns: CONFIRMED
- [ ] Ready for Phase 1: YES

---

## SUCCESS METRICS

### Endpoint (After All Fixes, Full Deployment)

| Metric | Current | Target | Status |
|--------|---------|--------|--------|
| Clinical Logic Accuracy | 57% | ≥90% | ✗ |
| Question Sequencing | 0% | ≥90% | ✗ |
| Report Quality | 65% | ≥95% | ✗ |
| Data Integrity | 60% | 100% | ✗ |
| System Readiness | 45% | ≥90% | ✗ |
| Patient Safety | RISK | SAFE | ✗ |
| Regulatory Compliance | GAPS | COMPLETE | ✗ |
| User Satisfaction | UNKNOWN | ≥4/5 | ? |

**Timeline to All Green:** 10-14 weeks

---

## RISK MITIGATION

### If P0 Fixes Take Longer Than Expected

**Week 1 Overrun → Slip to Week 2:**
- Focus ONLY on location override (2 days, most critical)
- Defer other P0 fixes to Week 2
- Continue with regression testing in parallel
- Goal: Get location override + contradiction detection done by end of Week 2

### If Clinical Logic Tests Still Failing After Week 1

**Causes to Check:**
1. Syndrome rules not triggering (debug SyndromeFormationEngine)
2. Evidence weights not applied (debug DiagnosticEvidenceEngine)
3. Question routing still wrong (verify QuestionEngine refactor)
4. Test assertions incorrect (compare with audit report)

**Debug Protocol:**
```bash
# Enable debug logging
export DEBUG=true
pytest tests/test_clinical_logic_regression.py::test_failing_test -v -s

# Check system internal state
python scripts/debug_workflow_state.py <scenario_id>

# Verify syndrome detection
python scripts/debug_syndrome_detection.py <findings>

# Verify evidence scoring
python scripts/debug_evidence_scoring.py <findings> <diagnoses>
```

### If Phase 1 Pilot Can't Wait

**Minimal Viable Fixes (3 Days) for Emergency Pilot:**
1. Location override (CRITICAL)
2. Contradiction detection (CRITICAL)
3. Halo sign (CRITICAL)

**Can proceed to Phase 1 with:**
- Group C only (80% baseline)
- Limited to 5-10 cases/day
- Radiologist review 100% of cases
- Daily safety review

---

## DOCUMENTATION & HANDOFF

### Developer Documentation (To Complete)
- [ ] Code comments on all P0 fixes (why logic is correct)
- [ ] Updated architecture diagram (location priority conditional)
- [ ] Pytest documentation (how to run tests, interpret results)
- [ ] Debug guide (how to troubleshoot failures)
- [ ] Migration guide (if database schema changes)

### Clinical Team Documentation (To Complete)
- [ ] Clinical validation report (accuracy by pattern group)
- [ ] Safety assessment (risk mitigation)
- [ ] Pilot protocol (Phase 1 scope, success criteria)
- [ ] Training guide (how to use system correctly)
- [ ] Escalation procedure (what to do if diagnosis seems wrong)

### Regulatory Documentation (To Complete)
- [ ] Audit trail specification (what's logged, how long retained)
- [ ] Contradiction handling procedure (how system responds to violations)
- [ ] Validation plan (how accuracy was tested)
- [ ] Risk management (what failures are mitigated, what aren't)
- [ ] Change control log (track all modifications)

---

**Last Updated:** 2026-06-23  
**Status:** READY FOR DEVELOPMENT TEAM

---

For questions or clarifications, consult `PROFESSOR_FINAL_VERDICT.md` or `QA_TECHNICAL_FINDINGS.md`.
