# Focal Pattern Question Selection Fix - Design Document

**Status:** DESIGN PHASE (NOT YET IMPLEMENTED)  
**Date:** June 23, 2026  
**Mission:** Fix next_question selection for focal/localized patterns to ask appropriate inflammatory pathway questions

---

## PROBLEM STATEMENT

### Current Broken Behavior
**Input:** ground_glass + focal_process + central_distribution + no_reticulation  
**Current output:** location_laterality OR reticulation question (WRONG)  
**Expected output:** consolidation OR nodule OR cavity OR air_bronchogram OR halo

### Root Cause Analysis

The question engine has **FIVE architectural failures** preventing correct focal pattern routing:

#### 1. NO FOCAL VS. DIFFUSE PATTERN DETECTION
- Current code treats all patterns identically
- `location_state.location_context.extent` = "focal" is ignored
- LocationEvidenceAdapter creates `focal_process` finding but QuestionEngine doesn't route based on it
- **Result:** Diffuse ILD questions (reticulation characteristics) asked for focal patterns

#### 2. CHARACTERISTIC LOOP DOESN'T SKIP AFTER NEGATIVE ANSWER
- TIER 2 (line 207-251): Loops through characteristics `for next_char in characteristics:`
- When answer is "no_reticulation", loop skips this characteristic with `continue`
- **PROBLEM:** After exhausting diffuse characteristics with negative answers, pattern stays incomplete
- **BUG:** Pattern marked complete (line 251) even though no appropriate inflammatory characteristics were asked
- **Effect:** System jumps to discriminators without characterizing focal inflammatory features

#### 3. LOCATION-FIRST OVERRIDE BLOCKS DISCRIMINATORS
- Lines 187-205: Location questions ALWAYS asked first if location_state incomplete
- For focal patterns: location is complete (extent=focal confirmed), but discriminators are suppressed
- **Pattern:** Location questions prevent focus on inflammatory pathway questions
- **Why it matters:** Focal GGO needs consolidation/nodule/cavity, NOT air_trapping/mosaic_attenuation

#### 4. NO ROUTING FOR LOCALIZED INFLAMMATORY PATHWAY
- System recognizes "localized_inflammatory_syndrome" in SyndromeFormationEngine (line 63-104)
- BUT: QuestionEngine has NO code path that routes to inflammatory questions for focal patterns
- Suppressed features (honeycombing, traction) prevent diffuse questions ✓
- Allowed features (consolidation, cavity, air_bronchogram) are NOT being selected ✗
- **Gap:** Syndrome engine constrains questions but question engine doesn't implement corresponding pathway

#### 5. PATTERN STATE TRACKING IS INCOMPLETE
- `_initialize_pattern_state()` (line 947-1000) builds state from "characteristic_questions" key
- BUT: reticulation.json uses "characteristic_questions" with 9 detailed questions
- For focal ground_glass: We need a DIFFERENT set of questions (not reticulation characteristics)
- Current design assumes one characteristic set per pattern
- **Reality:** Focal vs. diffuse patterns need separate characteristic hierarchies

---

## CLINICAL CONTEXT

### Focal Pattern Clinical Pathway
```
FINDING: ground_glass + focal_process + central_distribution
    ↓
LOCATION: focal=yes, asymmetric=yes
    ↓
SYNDROME: localized_inflammatory_syndrome
    ↓
QUESTIONS (IN ORDER):
  1. Consolidation present? (YES → organizing pneumonia vs. acute infection)
  2. If consolidation: air_bronchogram? (YES → pathognomonic for inflammation)
  3. Cavity present? (YES → infection risk, necrosis)
  4. Nodule present? (YES → infection, aspiration)
  5. Halo sign present? (YES → hemorrhage/infection)
  6. Pleural effusion? (context)
    ↓
DIAGNOSIS: Organizing pneumonia / Acute infection / Aspiration pneumonia
```

### Diffuse Pattern Clinical Pathway (UNCHANGED)
```
FINDING: ground_glass + reticulation + bilateral_symmetric
    ↓
LOCATION: diffuse=yes, symmetric=yes
    ↓
SYNDROME: diffuse_fibrotic_syndrome
    ↓
QUESTIONS (IN ORDER):
  1. Severity of reticulation? (mild/moderate/severe)
  2. Localization of reticulation? (subpleural/peribronchovascular/central/diffuse)
  3. Distribution? (upper/middle/lower/diffuse)
  4. Traction bronchiectasis? (YES → fibrosis)
  5. Honeycombing? (YES → UIP pattern)
  6. Air trapping? (YES → HP vs. UIP differentiation)
    ↓
DIAGNOSIS: UIP vs. NSIP vs. HP
```

---

## ARCHITECTURE ANALYSIS

### Current Flow (BROKEN for focal)
```
select_next_question()
├─ TIER 1: Location questions (BLOCKS focal pattern pathway)
│  └─ If location_complete → continue
├─ TIER 2: Pattern characteristics (WRONG questions asked)
│  └─ Loops through reticulation characteristics (for diffuse)
│  └─ negative answers ("no_reticulation") skip but don't route
├─ TIER 2.5: High-value discriminators (suppressed by syndrome)
│  └─ Blocked for focal patterns (allowed_question_domains doesn't include)
├─ TIER 3: Discriminating questions (wrong path)
├─ TIER 3b: Related findings (FALLBACK PATH - used for focal)
└─ Complete workflow (marked done prematurely)
```

### Proposed Flow (FIXED for focal)
```
select_next_question()
├─ TIER 1: Location questions
│  └─ If location_complete → continue
│
├─ TIER 2: Pattern characteristics
│  │
│  ├─ CHECK: Is this a FOCAL pattern?
│  │  └─ location_state.location_context.extent == "focal"
│  │
│  ├─ IF FOCAL:
│  │  └─ FOCAL INFLAMMATORY PATHWAY (NEW)
│  │     ├─ Current findings: {ground_glass, focal_process, ...}
│  │     ├─ Get inflammatory characteristic questions for pattern
│  │     │  └─ consolidation, cavity, nodule, air_bronchogram, halo
│  │     ├─ Filter by already answered (no_consolidation → skip)
│  │     ├─ Filter by syndrome allowed_domains
│  │     └─ Select first unanswered → return question
│  │
│  ├─ ELSE (DIFFUSE):
│  │  └─ DIFFUSE FIBROTIC PATHWAY (EXISTING)
│  │     ├─ Current: reticulation characteristics
│  │     ├─ Priority: localization → distribution → severity
│  │     └─ Select first unanswered → return question
│  │
│  └─ Pattern marked complete only when ALL appropriate characteristics answered
│
├─ TIER 2.5: High-value discriminators
├─ TIER 3: Discriminating questions
├─ TIER 3b: Related findings
└─ Complete workflow
```

---

## DESIGN FIX (BEFORE CODING)

### Solution Architecture

#### 1. ADD FOCAL PATTERN DETECTION METHOD
```python
def _is_focal_pattern(self, location_state: LocationState) -> bool:
    """
    Detect if current pattern is focal/localized.
    
    Returns True if:
    - location_context.extent == "focal" OR
    - location_context.laterality == "unilateral" OR  
    - location_context.symmetry == "asymmetric" OR
    - "focal_process" in current_findings
    """
    # Check location context
    if location_state and location_state.location_context:
        loc = location_state.location_context
        if loc.extent == "focal":
            return True
        if loc.laterality == "unilateral":
            return True
        if loc.symmetry == "asymmetric":
            return True
    return False
```

#### 2. ADD FOCAL CHARACTERISTIC QUESTION SELECTION
```python
def _select_focal_inflammatory_characteristic(
    self,
    pattern_id: str,
    current_findings: Set[str],
    location_state: LocationState,
    syndrome_result: "SyndromeDetectionResult"
) -> Optional[Dict]:
    """
    Select characteristic question for FOCAL inflammatory patterns.
    
    For focal patterns, ask about inflammatory features:
    - consolidation (alveolar filling)
    - cavity (necrosis)
    - nodule (infiltrate)
    - air_bronchogram (pathognomonic)
    - halo sign (hemorrhage context)
    
    Priority order (by diagnostic value):
    1. Consolidation (separates focal from diffuse GGO)
    2. Air bronchogram (pathognomonic for alveolar filling)
    3. Cavity (infection indicator)
    4. Nodule (defines process type)
    5. Halo effect (hemorrhage/infection context)
    
    Skip already answered and syndrome-forbidden features.
    """
    # Define FOCAL inflammatory features in priority order
    focal_characteristics = [
        "consolidation",
        "air_bronchogram",
        "cavity",
        "mass",
        "halo_sign"
    ]
    
    for target_feature in focal_characteristics:
        # Already answered?
        if target_feature in current_findings:
            continue
        if self._is_question_already_answered_as_negative(target_feature, current_findings):
            continue
            
        # Allowed by syndrome?
        if not self._is_question_allowed_by_syndrome(target_feature, syndrome_result):
            continue
            
        # Return question for this feature
        return {
            "question": f"Is {self._humanize_feature(target_feature)} present?",
            "target_feature": target_feature,
            "type": "characteristic_focal_inflammatory",
            "parent_pattern": pattern_id,
            "reason": "Characterizing focal inflammatory process",
            "priority": "high",
            "allowed_answers": self._get_allowed_answers(target_feature)
        }
    
    return None
```

#### 3. MODIFY TIER 2 PATTERN CHARACTERISTICS LOGIC
Replace lines 207-251 with:

```python
# ========== TIER 2: PATTERN CHARACTERISTICS ==========
incomplete_patterns = self._get_incomplete_patterns(pattern_state)

if incomplete_patterns:
    pattern_id = incomplete_patterns[0]
    
    # NEW: FOCAL PATTERN DETECTION
    if self._is_focal_pattern(location_state):
        # FOCAL INFLAMMATORY PATHWAY
        focal_q = self._select_focal_inflammatory_characteristic(
            pattern_id,
            current_findings,
            location_state,
            syndrome_result
        )
        if focal_q:
            return focal_q
        # Focal characteristics exhausted, mark complete
        pattern_state[pattern_id]["is_complete"] = True
    else:
        # DIFFUSE FIBROTIC PATHWAY (EXISTING CODE)
        characteristics = self.patterns.get(pattern_id, {}).get("characteristics", [])
        
        for next_char in characteristics:
            target_feature = next_char["id"]
            
            # Skip if already answered
            if target_feature in current_findings:
                continue
                
            # Check if already answered as negative
            if self._is_question_already_answered_as_negative(target_feature, current_findings):
                print(f"[SKIPPING QUESTION] {target_feature}, reason = already answered as no_{target_feature}")
                continue
                
            # Check if allowed by syndrome
            if not self._is_question_allowed_by_syndrome(target_feature, syndrome_result):
                print(f"[SYNDROME FILTER] Skipping {target_feature}")
                continue
                
            # Return characteristic question
            priority_val = next_char.get("priority", "high")
            if isinstance(priority_val, int):
                priority_val = ["low", "medium", "high", "critical"][min(priority_val - 1, 3)]
                
            return {
                "question": next_char.get("question_ru", next_char.get("question", "")),
                "target_feature": next_char["id"],
                "type": "characteristic",
                "parent_pattern": pattern_id,
                "reason": f"Characterizing {self._humanize_feature(pattern_id)}",
                "priority": str(priority_val),
                "allowed_answers": self._format_characteristic_answers(next_char.get("options", []))
            }
        
        # All diffuse characteristics exhausted, mark complete
        pattern_state[pattern_id]["is_complete"] = True
```

#### 4. UPDATE PATTERN STATE COMPLETION LOGIC
- Mark patterns complete ONLY when:
  - ALL characteristics appropriate for pattern type have been answered
  - OR all characteristics returned negative answers AND were skipped correctly
- Currently: Marked complete when loop exhausts all items (WRONG for focal)

---

## KEY DESIGN DECISIONS

### 1. Focal Detection Strategy
**Decision:** Use location_state.extent == "focal" as PRIMARY signal  
**Rationale:** LocationContext is architectural foundation; extent is already captured  
**Fallback:** Check laterality and symmetry if extent not explicitly set  
**Advantage:** Leverages existing location questions; doesn't add new questions

### 2. Separate Focal Question Pathway
**Decision:** Create `_select_focal_inflammatory_characteristic()` separate method  
**Rationale:** Keeps focal and diffuse logic isolated; easier to test and modify  
**Alternative rejected:** Modify characteristic loop to handle both (would create 300+ line complex logic)

### 3. Minimal Pattern JSON Changes
**Decision:** Do NOT modify pattern JSON files  
**Rationale:** Focal questions come from existing pattern.related_findings or new list in code  
**Alternative rejected:** Add "focal_characteristics" key to pattern JSON (requires data migration)

### 4. Syndrome Integration
**Decision:** Use SyndromeFormationEngine constraints to filter focal questions  
**Rationale:** Syndrome already defines allowed_question_domains for localized_inflammatory_syndrome  
**Already works:** Syndrome forbids diffuse questions (traction, honeycombing, air_trapping)

### 5. No Negative Answer Blocking
**Decision:** Keep existing `_is_question_already_answered_as_negative()` logic  
**Rationale:** System already correctly blocks re-asking answered questions  
**Example:** "no_reticulation" correctly prevents asking reticulation again  
**New handling:** Also blocks focal questions (no_consolidation → skip consolidation)

---

## IMPLEMENTATION SCOPE

### Files Modified: 1
1. `/src/core/question_engine.py`

### Methods Added/Modified
- **ADD:** `_is_focal_pattern()` (15-20 lines)
- **ADD:** `_select_focal_inflammatory_characteristic()` (50-60 lines)
- **MODIFY:** TIER 2 section in `select_next_question()` (lines 207-251) → 80 lines total

### Total Code Changes: ~150 lines
- 50 lines new methods
- 100 lines modified TIER 2 logic
- NO changes to other tiers
- NO changes to pattern JSON
- NO changes to tests (before verification)

### Backward Compatibility
- **Fully backward compatible** for diffuse patterns
- Existing code path unchanged when location_state.extent != "focal"
- No changes to API contracts or response formats
- No changes to question types returned

---

## TESTS NEEDED (Design Specification)

### Test 1: Focal GGO with No Reticulation
```
Input:
  - findings: {ground_glass, focal_process, central_distribution}
  - location_state: extent="focal", symmetry="asymmetric", laterality="left"
  - pattern_state: ground_glass incomplete

Expected:
  - Should NOT ask about reticulation (diffuse pathway)
  - Should ask: "Is consolidation present?" (focal inflammatory pathway)
  - Type: characteristic_focal_inflammatory
  
Failure mode (current):
  - System asks "Is reticulation present?" (WRONG)
  - Or asks location_laterality (already complete)
```

### Test 2: Focal GGO Progression
```
Input sequence:
  T1: {ground_glass, focal_process}
      Expected: consolidation question
  T2: answer "no_consolidation"
      Expected: Skip consolidation, ask air_bronchogram
  T3: answer "air_bronchogram"
      Expected: Next is cavity
  T4: answer "no_cavity"
      Expected: Skip cavity, ask nodule
  T5: answer "no_nodule"
      Expected: Next is halo
  T6: answer "no_halo"
      Expected: Pattern complete, move to discriminators

Failure mode (current):
  - T2: System re-asks consolidation OR asks reticulation
  - Pattern never marked complete
```

### Test 3: Focal Cavity With Nodule
```
Input:
  - findings: {ground_glass, focal_process, cavity}
  - location_state: extent="focal"
  
Expected:
  - Should ask about nodule presence (next focal question)
  - Should ask about infection features (necrotizing_infection pathway)
  
Failure mode (current):
  - System asks about honeycombing or air_trapping (wrong syndrome)
```

### Test 4: Diffuse Pattern Control Check
```
Input:
  - findings: {reticulation, bilateral_symmetric, diffuse_process}
  - location_state: extent="diffuse", symmetry="symmetric"
  - pattern_state: reticulation incomplete
  
Expected:
  - Should follow DIFFUSE pathway unchanged
  - Ask reticulation characteristics (localization, distribution, etc.)
  - Should NOT ask focal inflammatory questions
  
Verification:
  - Ensures fix doesn't break existing diffuse logic
```

### Test 5: Negative Finding Blocking
```
Input:
  - findings: {ground_glass, focal_process, no_consolidation}
  - location_state: extent="focal"
  
Expected:
  - Should skip consolidation question
  - Should move directly to air_bronchogram
  - Confirm _is_question_already_answered_as_negative() works correctly
```

### Test 6: Syndrome Constraint Enforcement
```
Input:
  - findings: {ground_glass, focal_process}
  - syndrome_result: localized_inflammatory_syndrome active
    - allowed_question_domains: {consolidation, cavity, air_bronchogram, ...}
    - suppressed_features: {honeycombing, traction_bronchiectasis}
  
Expected:
  - System asks only from allowed_question_domains
  - Blocks any attempt to ask suppressed_features
  - Confirms syndrome integration working
```

---

## RISKS & MITIGATION

### Risk 1: Breaks Existing Diffuse Pattern Tests (HIGH)
**Mitigation:** 
- Run full regression suite on diffuse patterns first
- Implement focal logic in separate method, don't modify diffuse loop initially
- Gradual integration: test focal separately, then merge

### Risk 2: Focal Pattern State Tracking Fails (MEDIUM)
**Mitigation:**
- Ensure pattern_state is properly initialized with focal metadata
- Verify focal pattern marked complete only after inflammatory characteristics exhausted
- Debug pattern_state lifecycle throughout workflow

### Risk 3: Syndrome Constraints Misaligned (MEDIUM)
**Mitigation:**
- Verify SyndromeFormationEngine correctly detects localized_inflammatory_syndrome
- Confirm syndrome allowed_question_domains includes all focal features
- Test syndrome filtering in isolation before integration

### Risk 4: Negative Answers Not Blocking Correctly (MEDIUM)
**Mitigation:**
- Verify "no_consolidation" blocks consolidation re-asking
- Test both formats: "no_feature" and "pattern_no_feature"
- Check concept_resolution_layer compatibility

### Risk 5: Location State Not Complete (LOW)
**Mitigation:**
- Ensure location context fully captured before focal pathway
- Test location-first architecture still enforced
- Verify structured_finding bypass doesn't interfere

---

## APPROVAL REQUIREMENTS

### Clinical Review Needed From
1. **Medical Domain Expert / Clinical Professor**
   - Verify focal inflammatory question sequence is clinically correct
   - Confirm that skipping reticulation questions for focal patterns doesn't miss findings
   - Approve diagnostic value ordering: consolidation → air_bronchogram → cavity → nodule → halo

### QA / Engineering Review Needed From
1. **Backend QA Engineer**
   - Verify all focal test scenarios pass
   - Confirm no regression on diffuse patterns
   - Validate syndrome integration working correctly
   - Check edge cases: mixed focal/diffuse, multifocal, etc.

---

## NEXT STEPS AFTER APPROVAL

1. **Clinical Approval:** Clinical professor reviews question sequence and ordering
2. **QA Setup:** QA engineer designs full regression test suite
3. **Implementation:** Code changes (150 lines) + focal question routing
4. **Testing:** Execute 6 test scenarios + regression suite (should reach 235/235 passing)
5. **Verification:** Manual testing of focal GGO case in real workflow
6. **Deployment:** Merge to main branch with full test coverage

---

## REFERENCES

### Related Architecture Documents
- `/src/core/syndrome_formation_engine.py` (lines 63-104): localized_inflammatory_syndrome definition
- `/src/core/location_context.py` (line 30): LocationContext.extent field
- `/src/core/location_evidence_adapter.py` (line 44-76): focal_process derivation
- `/src/core/question_engine.py` (line 207-251): TIER 2 logic to be modified
- `/src/data/patterns/reticulation.json`: Example of characteristics structure

### Test Files
- `tests/test_question_engine.py`: Existing question engine tests
- `tests/test_question_sequencing_regression.py`: Regression test suite

### Related Issues
- "Focal patterns ask wrong questions" (Jira ticket reference if exists)
- "Diffuse ILD features asked for focal GGO" (root cause analysis)

---

**Document Status:** READY FOR CLINICAL & QA REVIEW  
**Target Implementation Date:** After approvals  
**Estimated Lines Changed:** ~150 (low risk, isolated change)
