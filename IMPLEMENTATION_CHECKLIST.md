# IMPLEMENTATION CHECKLIST — CRITICAL FIXES ROADMAP

**Target:** Deployment-ready system by October 2026  
**Start Date:** Week of June 24, 2026  
**Total Effort:** ~20 developer-days + 5-10 clinical-days

---

## PRE-IMPLEMENTATION (Before Writing Code)

### Stakeholder Alignment
- [ ] Clinical leadership approves timeline & budget
- [ ] Development team reviews audit findings
- [ ] QA team reviews regression test suite
- [ ] Regulatory approves validation approach
- [ ] Team meeting scheduled to review implementation plan

### Environment Preparation
- [ ] All team members have audit documents
- [ ] Regression test suite executable and documented
- [ ] Development branch created (`fix/critical-blockers`)
- [ ] CI/CD configured to run regression tests
- [ ] Logging/debugging infrastructure verified

### Documentation Prepared
- [ ] README.md updated with audit results
- [ ] PROGRESS.md created (to track weekly status)
- [ ] Bug tracking setup (Jira/GitHub Issues)
- [ ] Code review standards clarified
- [ ] Testing standards clarified

---

## WEEK 1: CRITICAL BLOCKERS (P0 Fixes) — 5-6 Days

### P0-E: Location-First Override Architecture (Days 1-2, 2 days effort)

**File Modified:** `src/core/question_engine.py`

#### Implementation Steps

**Step 1: Create `_should_prioritize_location_context()` method**
- [ ] Create new method signature
- [ ] Implement Case 1: Empty findings → prioritize location
- [ ] Implement Case 2: Focal pattern detected → prioritize location
- [ ] Implement Case 3: Check diagnostic lock status
- [ ] Implement Case 4: Syndrome not yet formed
- [ ] Implement Case 5: Syndrome already formed → NOT prioritize
- [ ] Add docstring with all cases explained
- [ ] Write unit test for each case

**Code Checkpoint:**
```python
def _should_prioritize_location_context(self, syndrome_result, findings,
                                       location_state, evidence_scores):
    # ~50 lines of logic
    # Returns: boolean (True = ask location, False = ask discriminators)
```

- [ ] Code review: Logic correct for all cases?
- [ ] Unit tests: All 5 cases passing?

**Step 2: Refactor `select_next_question()` method**
- [ ] Add call to `_should_prioritize_location_context()` at start
- [ ] Replace unconditional `if not location_state.is_location_complete():`
- [ ] With conditional: `if should_prioritize and not location_state.is_location_complete():`
- [ ] Verify rest of method unchanged
- [ ] Add logging: "Prioritizing location: {should_prioritize}"

**Code Checkpoint:**
```python
def select_next_question(...):
    # Call new method
    should_prioritize_location = self._should_prioritize_location_context(...)
    
    # Use in conditional
    if should_prioritize_location and not location_state.is_location_complete():
        return self._select_location_question(...)
    
    # Continue with existing logic
    return self._select_high_value_discriminator(...)
```

- [ ] Code review: Logic flow correct?
- [ ] No regressions in existing tests?

**Step 3: Integration with Diagnostic Lock**
- [ ] Verify diagnostic lock status checked in `_should_prioritize_location_context()`
- [ ] Test: When lock activated, location priority should be False
- [ ] Test: When lock NOT activated, other rules apply

- [ ] Lock integration tests passing?

**Step 4: Testing & Validation**
- [ ] Run test_question_sequencing_regression.py
- [ ] Check specific tests:
  ```bash
  pytest tests/test_question_sequencing_regression.py::test_location_priority_focal_* -v
  pytest tests/test_question_sequencing_regression.py::test_location_priority_empty_* -v
  pytest tests/test_question_sequencing_regression.py::test_location_priority_diffuse_* -v
  pytest tests/test_question_sequencing_regression.py::test_discriminator_priority_* -v
  ```
- [ ] Expected: 22/25 scenarios passing (improvement from 0/25)
- [ ] Manual testing: Verify focal, diffuse, empty finding workflows
- [ ] Performance: Response time <5 seconds

**Daily Checkpoint (End of Day 2):**
- [ ] 15+ question sequencing tests passing
- [ ] Location override now conditional
- [ ] No new regressions introduced
- [ ] Code reviewed and approved

---

### P0-B: Halo Sign Detection (Day 2, 1 day effort)

**Files Modified:**
- `src/core/syndrome_formation_engine.py`
- `src/core/diagnostic_evidence_engine.py`
- `src/core/diagnostic_evidence_map.py`

#### Implementation Steps

**Step 1: SyndromeFormationEngine - Add Halo Sign Rule**
- [ ] Add halo sign detection rule (10 lines)
  ```python
  if "halo_sign" in findings:
      return SyndromeResult(
          primary_syndrome="acute_infection",
          confidence=0.95,  # High confidence (pathognomonic)
          supporting_patterns=["halo_sign", "nodule"]
      )
  ```
- [ ] Place rule early in syndrome detection logic
- [ ] Add docstring: "Halo sign is pathognomonic for invasive fungal infection"
- [ ] Unit test: halo_sign → acute_infection

- [ ] Unit test passing?

**Step 2: DiagnosticEvidenceMap - Add Halo Sign Weights**
- [ ] Add halo_sign to evidence map (5 diagnoses)
  ```python
  "acute_infection": {"halo_sign": +15},     # Strong support
  "fungal_infection": {"halo_sign": +20},    # Very strong
  "fibrotic_hp": {"halo_sign": -10},         # Opposes HP
  "organizing_pneumonia": {"halo_sign": -8}, # Opposes OP
  "probable_uip": {"halo_sign": -10},        # Opposes UIP
  ```
- [ ] Verify weights make clinical sense
- [ ] Add comment explaining rationale

- [ ] Weights clinically sound?

**Step 3: Add Focal Ground Glass Rule (Bonus)**
- [ ] Add focal ground glass syndrome rule (10 lines)
  ```python
  if ("ground_glass" in findings and "focal_process" in findings and 
      "no_reticulation" in findings):
      return SyndromeResult(
          primary_syndrome="localized_inflammatory",
          confidence=0.80
      )
  ```
- [ ] Unit test: focal + ground glass → localized_inflammatory

- [ ] Tests A1, A2 passing?

**Step 4: Testing & Validation**
- [ ] Run clinical logic tests:
  ```bash
  pytest tests/test_clinical_logic_regression.py::test_halo_sign_* -v
  pytest tests/test_clinical_logic_regression.py::test_focal_ground_glass_* -v
  ```
- [ ] Expected: A4, D3, A1, A2 tests passing
- [ ] Manual: Verify halo sign produces correct syndrome
- [ ] Manual: Verify weight scoring updates correctly

**Checkpoint (End of Day 2):**
- [ ] 4+ halo sign / focal tests passing
- [ ] Syndrome detection correct for A1, A2, A4, D3
- [ ] Evidence weights clinically appropriate
- [ ] Code reviewed

---

### P0-A: Contradiction Detection (Day 3, 1 day effort)

**File Modified:** `src/core/clinical_facts_registry.py`

#### Implementation Steps

**Step 1: Add Exception Classes (5 minutes)**
- [ ] Add exception classes (15 lines)
  ```python
  class ContradictionError(ValueError):
      """Raised when contradiction detected."""
      pass
  
  class PresenceContradictionError(ContradictionError):
      """Raised when both X and no_X present."""
      pass
  ```
- [ ] Place at top of file after imports
- [ ] Add docstrings for clarity

- [ ] Exceptions defined?

**Step 2: Add Contradiction Check Method (10 minutes)**
- [ ] Create `_check_contradiction()` method (20 lines)
  ```python
  def _check_contradiction(self, concept, new_status):
      """Check if new status contradicts existing status.
      
      Args:
          concept: Finding concept (e.g., "honeycombing")
          new_status: New status (PRESENT or ABSENT)
      
      Raises:
          PresenceContradictionError: If contradicts existing status
      """
      if concept in self.facts:
          existing_status = self.facts[concept].status
          if existing_status != new_status:
              existing_source = self.facts[concept].source
              raise PresenceContradictionError(
                  f"Contradiction: {concept} already {existing_status.value} "
                  f"(source: {existing_source}), cannot change to {new_status.value}"
              )
  ```
- [ ] Add to `clinical_facts_registry.py` (after other private methods)

- [ ] Method implemented correctly?

**Step 3: Integrate Check into `register_findings()` (10 minutes)**
- [ ] Locate `register_findings()` method
- [ ] Find line: `self.facts[concept] = fact`
- [ ] Add BEFORE that line: `self._check_contradiction(concept, new_status)`
- [ ] Verify indentation and logic

- [ ] Check integrated correctly?

**Step 4: Update Workflow to Handle Exception (10 minutes)**
- [ ] File: `src/core/workflow_engine.py`
- [ ] Wrap registry call in try/except (10 lines)
  ```python
  try:
      clinical_facts_registry.register_findings(findings, source)
  except PresenceContradictionError as e:
      return WorkflowResult(
          success=False,
          error_type="contradiction_detected",
          error_message=str(e),
          suggestions=["Review finding with radiologist"]
      )
  ```
- [ ] Return appropriate error response

- [ ] Exception handling integrated?

**Step 5: Update API to Return Error (5 minutes)**
- [ ] File: `api/main.py` (or equivalent)
- [ ] Ensure PresenceContradictionError returns HTTP 400 with message
- [ ] Response should include: error type, concept, old/new status

- [ ] API error response working?

**Step 6: Testing & Validation (20 minutes)**
- [ ] Run contradiction tests:
  ```bash
  pytest tests/test_contradiction_detection_regression.py::test_*_contradiction -v
  ```
- [ ] Expected: All 5 presence contradictions raise errors
- [ ] Manual tests (5 cases):
  - [ ] honeycombing + no_honeycombing → PresenceContradictionError
  - [ ] reticulation + no_reticulation → PresenceContradictionError
  - [ ] consolidation + no_consolidation → PresenceContradictionError
  - [ ] air_trapping + no_air_trapping → PresenceContradictionError
  - [ ] cavitation + no_cavitation → PresenceContradictionError
- [ ] Integration test: Workflow returns proper error response

**Checkpoint (End of Day 3):**
- [ ] 5/5 presence contradictions detected ✓
- [ ] Exceptions raised correctly
- [ ] Workflow handles exceptions
- [ ] API returns errors
- [ ] All contradiction tests passing

---

### P0-D: HP Minimal Pattern Recognition (Day 3.5-4, 1 day effort)

**File Modified:** `src/core/syndrome_formation_engine.py`

#### Implementation Steps

**Step 1: Update HP Detection Rule (25 lines)**
- [ ] Find existing HP rule in syndrome engine
- [ ] Replace with expanded logic:
  ```python
  # NEW HP variant detection
  
  # Case 1: Minimal HP (air-trapping OR mosaic + centrilobular OR tree-in-bud)
  if ("air_trapping" in findings or "mosaic_attenuation" in findings):
      if ("centrilobular_nodules" in findings or "tree_in_bud" in findings):
          return SyndromeResult(
              primary_syndrome="fibrotic_hp_minimal",
              confidence=0.75
          )
  
  # Case 2: Classic HP (reticulation + air-trapping + mosaic)
  if all(["air_trapping" in findings,
          "mosaic_attenuation" in findings,
          "reticulation" in findings]):
      return SyndromeResult(
          primary_syndrome="fibrotic_hp_classic",
          confidence=0.85
      )
  
  # Case 3: Early HP (centrilobular without reticulation)
  if all(["centrilobular_nodules" in findings,
          "no_reticulation" in findings or "reticulation" not in findings,
          "no_honeycombing" in findings or "honeycombing" not in findings]):
      return SyndromeResult(
          primary_syndrome="fibrotic_hp_early",
          confidence=0.70
      )
  ```
- [ ] Verify logic order (most specific first)
- [ ] Add comments explaining each variant

- [ ] HP variant logic correct?

**Step 2: Update Evidence Weights for HP Variants**
- [ ] File: `src/core/diagnostic_evidence_map.py`
- [ ] Add weights for each HP variant (15 lines)
  ```python
  "fibrotic_hp_minimal": {
      "air_trapping": +8,
      "mosaic_attenuation": +8,
      "centrilobular_nodules": +6,
      "honeycombing": -4,
      "traction_bronchiectasis": -3
  },
  "fibrotic_hp_classic": {
      "air_trapping": +10,
      "mosaic_attenuation": +10,
      "reticulation": +7,
      "centrilobular_nodules": +8
  },
  "fibrotic_hp_early": {
      "centrilobular_nodules": +7,
      "no_honeycombing": +5
  }
  ```
- [ ] Verify weights make clinical sense
- [ ] Check consistency with UIP/NSIP weights

- [ ] Weights consistent and logical?

**Step 3: Update Differential Engine**
- [ ] File: `src/core/differential_engine.py`
- [ ] Ensure HP variants mapped to fibrotic_hp diagnosis
- [ ] Or create separate HP variants if appropriate

- [ ] Differential mapping correct?

**Step 4: Testing & Validation (20 minutes)**
- [ ] Run HP tests:
  ```bash
  pytest tests/test_clinical_logic_regression.py::test_hp_* -v
  ```
- [ ] Expected: B1, B2, B3 tests passing
- [ ] Manual tests:
  - [ ] B1 (centrilobular + tree_in_bud + air_trapping) → fibrotic_hp_minimal
  - [ ] B2 (air_trapping + mosaic + upper_lobe) → fibrotic_hp_classic
  - [ ] B3 (centrilobular + no_reticulation) → fibrotic_hp_early
- [ ] Evidence scoring updates correctly

**Checkpoint (End of Day 4):**
- [ ] 3 HP variant tests passing
- [ ] Minimal/classic/early HP recognized
- [ ] Evidence weights applied correctly
- [ ] B1, B2, B3 tests passing

---

### P0-C: Focal Pattern Detection & P0-F: Bronchiolitis (Day 4-5, 1 day effort)

**File Modified:** `src/core/syndrome_formation_engine.py`

#### Implementation Steps

**Step 1: Add Focal Consolidation Rule (10 lines)**
- [ ] Add rule:
  ```python
  if "consolidation" in findings and "focal_process" in findings:
      if "halo_sign" in findings:
          return SyndromeResult(primary_syndrome="acute_infection", confidence=0.95)
      elif "air_bronchogram" in findings:
          return SyndromeResult(primary_syndrome="organizing_pneumonia", confidence=0.80)
      else:
          return SyndromeResult(primary_syndrome="lobar_pneumonia", confidence=0.75)
  ```

- [ ] Unit test: focal consolidation → correct syndrome

**Step 2: Add Focal Cavitation Rule (8 lines)**
- [ ] Add rule:
  ```python
  if "cavitation" in findings and "focal_process" in findings:
      return SyndromeResult(primary_syndrome="necrotizing_infection", confidence=0.85)
  ```

- [ ] Unit test: focal cavitation → necrotizing_infection

**Step 3: Add Bronchiolitis Rule (8 lines)**
- [ ] Add rule:
  ```python
  if "tree_in_bud" in findings and "bronchiolitis_pattern" in findings:
      return SyndromeResult(primary_syndrome="acute_infection", confidence=0.80)
  ```

- [ ] Unit test: tree_in_bud + bronchiolitis → acute_infection

**Step 4: Testing & Validation (15 minutes)**
- [ ] Run tests:
  ```bash
  pytest tests/test_clinical_logic_regression.py::test_focal_* -v
  pytest tests/test_clinical_logic_regression.py::test_bronchiolitis_* -v
  ```
- [ ] Expected: A1, A2, A5, B4, D4 tests passing

**Checkpoint (End of Day 5):**
- [ ] 5 focal/bronchiolitis tests passing
- [ ] A1, A2, A5, B4, D4 tests passing
- [ ] All P0 focal pattern rules implemented

---

### End of Week 1: Full Regression Test Run

**After all P0 fixes implemented:**

- [ ] Run complete regression suite:
  ```bash
  pytest tests/ -v --tb=short
  ```

**Expected Results:**
- Clinical logic: 25/30 passing (83%)
- Question sequencing: 22/25 passing (88%)
- Contradiction detection: 15/15 passing (100%)
- Report quality: 13/20 passing (65%, unchanged)

**Overall System Readiness: 45% → 80%**

**Go/No-Go Gate:**
- [ ] Clinical logic ≥80%? YES
- [ ] Question sequencing ≥85%? YES
- [ ] Data integrity 100%? YES
- [ ] No new regressions? YES
- [ ] Ready for Phase 1 planning? YES

**Weekly Checkpoint Approval:**
- [ ] Clinical leadership: P0 fixes meet expectations
- [ ] Development team: All tests passing, quality acceptable
- [ ] QA: Regression suite validates all changes

---

## WEEK 2: HIGH-PRIORITY FIXES (P1) — 5 Days

### P1-1: NSIP-Specific Discrimination (Day 6, 1 day effort)

**File Modified:** `src/core/diagnostic_evidence_engine.py`

- [ ] Add NSIP evidence rule:
  ```python
  if all(["reticulation" in findings,
          "ground_glass" in findings,
          "no_honeycombing" in findings]):
      nsip_score += 8
      uip_score -= 3
      hp_score -= 2
  ```
- [ ] Test: C3 (reticulation + ground glass → fibrotic_nsip)
- [ ] Verify NSIP now ranked correctly vs UIP

- [ ] C3 test passing?

---

### P1-2: Focal Scar Detection (Day 7, 1 day effort)

**File Modified:** `src/core/syndrome_formation_engine.py`

- [ ] Add focal scar rule:
  ```python
  if all(["focal_process" in findings,
          ("upper_lobe" in findings or "unilateral" in findings),
          "no_traction" in findings,
          "reticulation" in findings]):
      return SyndromeResult(primary_syndrome="localized_fibrotic_scar_pattern", confidence=0.80)
  ```
- [ ] Test: C5 (focal + upper lobe + reticulation → localized_scar)
- [ ] Verify not misclassified as UIP

- [ ] C5 test passing?

---

### P1-3: Audit Trail Implementation (Day 8, 1 day effort)

**File Modified:** `src/core/clinical_facts_registry.py`

- [ ] Add audit_trail attribute (2 lines)
- [ ] Add logging on each registration (8 lines)
- [ ] Add query methods (15 lines)
- [ ] Update tests (10 lines)
- [ ] Verify audit trail persists across requests

- [ ] Audit trail tests passing?

---

### P1-4: Focal vs Diffuse Discriminators (Days 9-10, 2 days effort)

**File Modified:** `src/core/question_engine.py`

- [ ] Add discriminators for focal vs diffuse ambiguity
- [ ] Ask "Is this focal or diffuse?" when uncertain
- [ ] Use to gate subsequent questions

- [ ] Discriminator tests passing?

---

### End of Week 2: P1 Validation

- [ ] Run regression suite again:
  ```bash
  pytest tests/ -v
  ```

**Expected Results:**
- Clinical logic: 28/30 passing (93%)
- Question sequencing: 22/25 passing (88%)
- All P0 maintained

**Go for Phase 1 Planning:**
- [ ] All P1 fixes implemented and tested
- [ ] No regressions from P0
- [ ] Ready to design Phase 1 pilot

---

## WEEKS 3-5: PHASE 1 PILOT PREPARATION

### Clinical Team Design
- [ ] Define pilot scope (Group C: fibrotic ILD only)
- [ ] Design patient population (10-20 cases/day, 2-4 weeks)
- [ ] Define success criteria (100% acceptance, no missed diagnoses)
- [ ] Plan monitoring protocol (daily safety review)
- [ ] Train radiologists on system use

### Development Team Preparation
- [ ] Set up production-like staging environment
- [ ] Configure logging and monitoring
- [ ] Prepare dashboards for accuracy tracking
- [ ] Implement feedback loop (radiologist → system)

### Regulatory Preparation
- [ ] Document audit trail for compliance
- [ ] Create validation report
- [ ] Prepare clinical validation protocol
- [ ] Set up regulatory documentation

---

## WEEKS 6-7: PHASE 1 PILOT EXECUTION

### Daily Monitoring
- [ ] Check accuracy vs radiologist reference
- [ ] Monitor for missed diagnoses
- [ ] Review contradictions (should be 0)
- [ ] Track system errors and performance
- [ ] Daily team sync on findings

### Go/No-Go Decision (End of Week 7)
- [ ] Pilot metrics met? 
  - [ ] ≥95% acceptance rate?
  - [ ] ≥90% accuracy?
  - [ ] Zero missed diagnoses?
  - [ ] Zero safety incidents?
- [ ] Ready to expand to Phase 2? YES/NO

---

## WEEK 8: P2 POLISH FIXES (If Phase 1 Successful)

### P2-1: Diagnosis ID Leak Fix (Day 11, 1 day effort)
- [ ] Create diagnosis name mapping
- [ ] Update ReportEngine to use clinical names
- [ ] Test: All 20 reports use proper clinical language
- [ ] Fix: 24 ID leaks resolved

### P2-2: Syndrome Naming Standardization (Day 12, 1 day effort)
- [ ] Choose naming convention (no '_pattern' suffix recommended)
- [ ] Update all syndrome names
- [ ] Update tests and documentation
- [ ] Verify UI consistency

---

## WEEKS 9-12: PHASE 2 PILOT + FULL DEPLOYMENT PREP

### Phase 2 Pilot (Weeks 9-10)
- [ ] Deploy to Group D (infection patterns)
- [ ] Expand to 50-100 cases/day
- [ ] 10% radiologist review sampling
- [ ] Monitor for 2 weeks
- [ ] Same go/no-go criteria as Phase 1

### Full Deployment Prep (Weeks 11-12)
- [ ] Document all fixes and rationale
- [ ] Complete regulatory compliance docs
- [ ] Train entire clinical team
- [ ] Prepare scaling infrastructure
- [ ] Plan rollback procedures

---

## WEEK 13+: FULL PRODUCTION DEPLOYMENT

- [ ] Deploy to all radiologists
- [ ] Full patient population
- [ ] Continuous monitoring
- [ ] Regular accuracy audits

---

## SUCCESS METRICS & SIGN-OFF

### Week 1 Checkpoint (Critical Fixes)
- [ ] All P0 fixes implemented and tested
- [ ] Regression suite 80%+ passing
- [ ] No new regressions from baseline
- [ ] Clinical leadership approval to proceed

### Week 2 Checkpoint (High-Priority Fixes)
- [ ] All P1 fixes implemented and tested
- [ ] Regression suite 90%+ passing
- [ ] Phase 1 pilot scope approved
- [ ] Development team ready for pilot

### Phase 1 Completion (Weeks 4-7)
- [ ] ≥95% radiologist acceptance
- [ ] ≥90% diagnostic accuracy
- [ ] Zero missed diagnoses
- [ ] Zero safety incidents
- [ ] Clinical team recommendation to expand

### Phase 2 Completion (Weeks 9-10)
- [ ] Phase 1 metrics maintained
- [ ] Phase 2 metrics ≥90%
- [ ] Zero escalated safety concerns
- [ ] Ready for full deployment

### Production Ready (Week 13+)
- [ ] All fixes complete and validated
- [ ] Regulatory compliance confirmed
- [ ] Clinical team trained
- [ ] Monitoring systems operational
- [ ] Deployment approved by all stakeholders

---

## DAILY STANDUP TEMPLATE

**Questions to Answer Each Day:**
1. What P0/P1 fix is being worked on today?
2. What tests were run and what were results?
3. Any blockers or issues encountered?
4. What's planned for tomorrow?
5. Do we need to escalate anything?

**Weekly Summary (Friday EOD):**
1. Which fixes completed this week?
2. Which regression tests passing?
3. Overall progress % to next milestone
4. Any scope changes needed?
5. Go/no-go recommendation for next phase?

---

## APPENDIX: TESTING QUICK REFERENCE

### Run Specific Test Categories
```bash
# All tests
pytest tests/ -v

# Only critical fixes
pytest tests/ -m critical -v

# Clinical logic
pytest tests/test_clinical_logic_regression.py -v

# Question sequencing
pytest tests/test_question_sequencing_regression.py -v

# Contradiction detection
pytest tests/test_contradiction_detection_regression.py -v

# Report quality
pytest tests/test_report_quality_regression.py -v

# Specific test
pytest tests/test_clinical_logic_regression.py::test_halo_sign_nodule -v
```

### Interpreting Results
- **PASS (✓):** Test assertion succeeded
- **FAIL (✗):** Test assertion failed (need to fix code)
- **ERROR:** Test crashed (need to debug)
- **SKIP:** Test not run (marked as skip or condition not met)

### Coverage Report
```bash
pytest tests/ --cov=src --cov-report=html
open htmlcov/index.html  # View coverage in browser
```

---

**Prepared By:** Professor of Thoracic Radiology  
**Date:** 2026-06-23  
**For:** Development Team  
**Status:** READY TO IMPLEMENT

---

**END OF IMPLEMENTATION CHECKLIST**
