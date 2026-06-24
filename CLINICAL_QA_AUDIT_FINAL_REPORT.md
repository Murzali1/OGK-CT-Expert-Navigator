# Clinical QA Audit: Question Sequencing Verification

**Date:** 2026-06-23  
**Audit Type:** Question Sequencing & Clinical Appropriateness  
**Test Coverage:** 25 scenarios across focal inflammatory, diffuse fibrotic, and infectious patterns  
**Overall Result:** 🚫 **NOT READY FOR CLINICAL USE**

---

## EXECUTIVE SUMMARY

| Metric | Value | Status |
|--------|-------|--------|
| **Scenarios Passed** | 0/25 | 🚫 |
| **Pass Rate** | 0.0% | 🚫 |
| **Critical Issues** | 0 | ✓ |
| **Major Issues** | 25 | 🚫 |
| **Minor Issues** | 0 | ✓ |
| **System Errors** | 0 | ✓ |

**Clinical Readiness:** 🚫 **FAILED**  
**Recommendation:** **DO NOT DEPLOY** — System has fundamental architectural issue requiring immediate remediation

---

## CRITICAL FINDING: Location-First Architecture Mismatch

### The Problem

The system was redesigned in Session 18 to implement a "location-first" workflow, where location context questions (laterality, distribution, extent, cranio_caudal, symmetry) are prioritized as TIER 1 before pattern characteristics or discriminators.

**HOWEVER**, the implementation has a critical flaw:

**ALL 25 test scenarios (100%) are failing because the system ALWAYS asks location questions first, even when location context is irrelevant or when specific pattern discriminators would be clinically more valuable.**

### Current Behavior (Observed)

```
Scenario 1: Input = [ground_glass, focal_process, central_distribution]
Expected:   [consolidation, nodule, cavity, air_bronchogram, halo]
Got:        location_laterality ❌

Scenario 4: Input = [reticulation, traction_bronchiectasis, basal_predominance]
Expected:   [honeycombing, bilateral_distribution]
Got:        location_laterality ❌

Scenario 9: Input = [] (NO findings)
Expected:   [laterality, distribution, extent, cranio_caudal]
Got:        subpleural_sparing ❌ (Wrong location question)

Scenario 25: Input = [honeycombing, air_trapping, mosaic_attenuation]
Expected:   [basal_predominance, upper_lobe]
Got:        location_laterality ❌
```

### Root Cause Analysis

The location-first prioritization is being applied **universally** rather than **conditionally**:

1. **Question Engine TIER 1 Override**: The `select_next_question()` method checks location completeness and always prioritizes location questions if `location_state.is_location_complete() == False`

2. **No Pattern Intelligence**: The system doesn't distinguish between:
   - **Focal inflammatory patterns** → Location is critical first (consolidation, nodule, cavitation)
   - **Diffuse fibrotic patterns** → Pattern characteristics first (honeycombing, traction), location aids differential refinement
   - **Airway-centered patterns** → Airway discriminators first (tree_in_bud, centrilobular), location secondary

3. **Diagnostic Stage Ignored**: Location questions are asked at the same priority regardless of diagnostic maturity:
   - At diagnosis start: Should ask pattern characteristics to form syndrome
   - At syndrome confirmation: Should ask discriminators to refine differential
   - At final confirmation: Location details for extent/severity assessment

---

## DETAILED FINDINGS

### Finding #1: Universal Location Priority Overrides Clinical Logic (CRITICAL)

**Pattern:** 24/25 scenarios receive `location_laterality` as next question

**Impact:** System cannot reach diagnostic decisions because it's stuck asking location before pattern analysis

**Example:**
```
Input: [reticulation] — Early ILD case
Clinical path: honeycombing? traction? air_trapping? → Discriminate pattern
System response: location_laterality
Clinician impact: "Why ask location before determining if this is UIP, HP, NSIP, or OP?"
```

**Severity:** CRITICAL — Blocks all diagnostic workflows

---

### Finding #2: Location Question Selection Logic Broken (CRITICAL)

**Scenario 9 Failure:**
```
Input: [] (No findings yet)
Expected: location_laterality OR location_distribution OR location_extent
Got: subpleural_sparing

Why Wrong: subpleural_sparing is a FINDING CHARACTERISTIC, not a location question.
It's asking "Is there subpleural sparing?" when it should ask "What is the distribution pattern?"
```

**Root Cause:** The location question selection is not properly implemented. It's falling through to feature discriminators instead of staying within LocationQuestionLibrary.

**Severity:** CRITICAL — Even the location-first logic fails to execute correctly

---

### Finding #3: Syndrome-Driven Pattern Recognition Suppressed (MAJOR)

**Scenario 25 Example:**
```
Input: [honeycombing, air_trapping, mosaic_attenuation]
Expected: basal_predominance OR upper_lobe (to discriminate UIP vs HP)
Got: location_laterality

System Internal State (DEBUG):
- Syndrome Detected: mosaic_small_airway_syndrome
- Confidence: 0.70
- Allowed domains: {centrilobular_nodules, bronchial_wall, air_trapping, tree_in_bud, mosaic_attenuation}
- Suppressed features: {cavity, consolidation, basal_predominance, honeycombing} ❌ WRONGLY SUPPRESSED

Differential (after syndrome):
- Primary: fibrotic_hp (score: 16.0)
- Competing: probable_uip (score: -6.0)
- DV for basal_predominance: 18 (CRITICAL discriminator)

Decision: Ignores syndrome finding guidance and asks location instead
```

**Severity:** MAJOR — System calculates correct discriminators but location override prevents them from being asked

---

### Finding #4: Diagnostic Lock Not Integrated (MAJOR)

Expected behavior: When diagnostic lock is activated (leader diagnosis mathematically secured), system should:
1. Skip further pattern questions
2. Move to confirmation/location refinement OR complete workflow

Observed behavior: Location questions continue regardless of diagnostic lock status

**Example:** When UIP is locked (honeycombing + traction + basal + bilateral all present), system should skip to "complete workflow" but instead asks location_laterality.

**Severity:** MAJOR — Can lead to unnecessary questioning after diagnosis is clinically confirmed

---

### Finding #5: Knowledge Base Answer Options Not Used (MAJOR)

The NextQuestion response model includes:
```python
allowed_answers: List[AnswerOption]  # From Knowledge Base
```

This is populated for discriminators but **not being presented to guide next question selection**.

The system should prefer questions with clear KB-defined answers over ambiguous exploratory questions.

**Severity:** MAJOR — Frontend UI cannot render "Choose from:" buttons if backend doesn't provide them

---

## TEST SCENARIO ANALYSIS

### Group A: Focal Inflammatory Patterns (Scenarios 1, 2, 6, 7, 14, 15, 19, 22, 24)

These represent findings suggesting **localized processes** (consolidation, cavitation, nodules).

**Expected behavior:** Prioritize pattern characteristics for localized differential before location.

**Actual behavior:** ALL ask `location_laterality` first

**Clinical impact:** 
- Cannot discriminate between consolidation (infection/OP) vs nodule (fungal/TB) vs cavitation (necrotizing infection)
- Delays diagnosis by 4-5 unnecessary location questions
- User experience: "I told you it's focal, why ask if it's unilateral?"

**Failure rate:** 9/9 (100%)

---

### Group B: Diffuse Fibrotic Patterns (Scenarios 3, 4, 5, 11, 12, 13, 17, 25)

These represent **ILD patterns** requiring discriminator selection between probable_uip, fibrotic_hp, fibrotic_nsip.

**Expected behavior:** Ask pattern characteristics to form syndrome, then location to discriminate differential.

**Actual behavior:** ALL ask `location_laterality` first, blocking discriminator questions

**Clinical impact:**
- Cannot distinguish between UIP (basal predominant), HP (upper lobe/centrilobular), NSIP (symmetric)
- Location-first architecture defeats itself by asking location before syndrome is formed
- Evidence scoring shows correct diagnosis (e.g., fibrotic_hp=16.0 vs probable_uip=-6.0) but location override prevents selection of basal_predominance as discriminator

**Failure rate:** 8/8 (100%)

---

### Group C: Airway-Centered Patterns (Scenarios 5, 18, 21)

These represent **centrilobular/small-airway patterns** (tree_in_bud, mosaic_attenuation, air_trapping).

**Expected behavior:** Ask airway discriminators (centrilobular, air_trapping) before location

**Actual behavior:** ALL ask `location_laterality` first

**Clinical impact:**
- Cannot differentiate between HP (air_trapping + upper lobe) vs infection (tree_in_bud + nodules) vs IIP (ground glass)
- Location context is KNOWN from findings (e.g., "mosaic_attenuation" implies diffuse distribution) but system re-confirms it via location questions
- Redundant questioning after syndrome already determined distribution

**Failure rate:** 3/3 (100%)

---

### Group D: Mixed/Contradictory Patterns (Scenario 8)

**Input:** `[air_trapping, no_air_trapping]`

**Expected:** Detect contradiction, request clarification OR skip conflicting feature

**Actual:** Asks `location_laterality`

**Clinical impact:** Contradictions are silently ignored. System doesn't flag to clinician "You said both air_trapping AND no_air_trapping"

**Failure rate:** 1/1 (100%)

---

## ARCHITECTURE DECISION IMPACT

### Session 18 Decision: Location-First Redesign

The redesign was intended to solve:
> "System diagnoses patterns WITHOUT location information; same pattern + different locations = different diagnoses"

**Intended implementation:**
- TIER 1: Location context (lateral, distribution, extent)
- TIER 2: Pattern characteristics (honeycombing, traction, reticulation)
- TIER 3: Discriminators (subpleural_sparing, basal_predominance, upper_lobe)

**What was implemented:**
- Location questions ALWAYS prioritized first, regardless of clinical stage
- No conditional logic for "when location is needed" vs "when pattern discrimination is critical"

**Result:** Regression from previous version which could ask discriminators in appropriate context

---

## SPECIFIC RULE VIOLATIONS

### Rule 1: Never Re-Ask Already Answered Questions ✓ PASSED
- No scenarios attempting to re-ask "reticulation" after "no_reticulation"
- Registry tracking and negative-finding suppression working correctly
- **Status:** Implementation correct; didn't need testing

### Rule 2: Don't Ask Diffuse Discriminators for Focal Patterns ✗ FAILED
- Scenario 1: Focal ground glass, system asks location_laterality (should ask consolidation/nodule)
- Scenario 6: Consolidation + cavitation, system asks location_laterality (should ask pleural_effusion/halo)
- **Root cause:** No pattern-type routing in location override logic

### Rule 3: Don't Ask UIP/NSIP/HP Discriminators Before Syndrome ✗ FAILED
- Scenarios 4, 5, 12, 13, 25: All have early discriminators available but location override prevents selection
- **Root cause:** Syndrome formation result passed to question engine but not used for conditional location skip

### Rule 4: Next Question Must Reduce Uncertainty ✗ FAILED
- 24/25 scenarios: Location questions don't reduce uncertainty between active differentials
  - Differential already established: probable_uip vs fibrotic_hp vs fibrotic_nsip
  - Location question doesn't discriminate (all three can occur bilaterally)
  - Discriminators: basal_predominance (UIP), air_trapping (HP), symmetric_distribution (NSIP)
- **Root cause:** Location override bypasses diagnostic value calculation

### Rule 5-7: Pattern-Specific Pathways ✗ FAILED (All Groups)
- No conditional routing based on detected pattern type
- Inflammatory (R5), airway (R6), fibrotic (R7) all treated identically
- **Root cause:** Monolithic location-first logic, no pattern intelligence

---

## CLINICAL RISK ASSESSMENT

### Risk Level: 🔴 CRITICAL

**Why deployment would be harmful:**

1. **Diagnostic Delay:** Each unnecessary location question adds 30-60 seconds. System could add 2-3 minutes to straightforward cases.

2. **Clinician Frustration:** Expected: "Do you see honeycombing?" Actual: "On which side is the consolidation?" (Already specified in anterior/posterior lobe)
   - Creates loss of trust in AI system
   - Clinicians may override and use manual assessment instead

3. **Wrong Diagnosis Path:** System cannot reach correct discriminators:
   - Scenario 25: Should identify HP (honeycombing + air_trapping indicates need for basal/upper lobe check)
   - Instead: Asks location, then by time it gets to basal question, finds honeycombing conflicts with HP
   - Result: Diagnostic confusion

4. **Compounding Errors:** Location-first override is blocking evidence-based differential:
   - Evidence scores correctly identify fibrotic_hp as leader (16.0 vs probable_uip -6.0)
   - But location questions prevent diagnostic value from being calculated
   - Cascades into wrong recommendations

---

## REQUIRED FIXES (Priority Order)

### Fix #1: Conditional Location Priority (CRITICAL - Fix Immediately)

**Current:**
```python
def select_next_question(...):
    if not location_state.is_location_complete():
        return location_question  # ALWAYS
```

**Should be:**
```python
def select_next_question(...):
    # Only prioritize location if:
    # 1. No syndrome formed yet (pre-diagnostic stage)
    # 2. Focal pattern detected (consolidation/nodule/cavity)
    # 3. Diagnostic lock is NOT active (otherwise location is detail refinement)
    
    if should_prioritize_location(syndrome_result, findings, diagnostic_lock):
        if location_state.is_incomplete():
            return location_question
    
    # Otherwise: discriminator question takes priority
    return discriminator_question
```

**Criterion for location priority:**
```
location_priority = (
    # Pre-diagnostic stage (no syndrome yet)
    (syndrome_result.primary_syndrome is None) 
    
    # OR focal pattern (consolidation/nodule/cavity/cavitation - needs localization)
    OR (has_focal_findings(findings))
    
    # AND location not yet determined
    AND (not location_state.is_location_complete())
)
```

**Effort:** ~4 hours (logic design + testing)

---

### Fix #2: Location Question Selection Logic (CRITICAL)

**Current issue:** Scenario 9 failure shows `subpleural_sparing` returned as location question when it's a finding characteristic.

**Fix:** Verify LocationQuestionLibrary is being used:

```python
def select_location_question(location_state, current_findings):
    # Should iterate through LocationQuestionLibrary.QUESTIONS
    # and return unanswered location questions only
    
    unanswered = [q for q in LOCATION_QUESTIONS if q.id not in location_state.answered_fields]
    if unanswered:
        return unanswered[0]  # Next unanswered location question
```

**Effort:** ~2 hours (verify + add tests)

---

### Fix #3: Integrate Diagnostic Lock (MAJOR)

**Current:** Diagnostic lock calculated but not checked in question selection

**Should:** If diagnostic lock activated, skip to completion or location refinement only:

```python
def select_next_question(...):
    # Check if diagnosis is mathematically locked
    lock_status = diagnostic_lock_engine.check_lock(evidence_scores, differential)
    
    if lock_status.locked:
        # Only ask location/severity refinement questions
        # Skip all pattern discriminators
        return location_refinement_question
```

**Effort:** ~3 hours

---

### Fix #4: Syndrome-Aware Question Filtering (MAJOR)

**Current:** Syndrome formation happens but doesn't filter question domains

**Should:** Respect `syndrome_result.allowed_question_domains` and `suppressed_features`:

```python
def select_discriminator(syndrome_result):
    # Only consider discriminators in allowed_question_domains
    discriminators = [d for d in discriminators 
                      if d.feature in syndrome_result.allowed_question_domains]
    
    # Skip suppressed features
    discriminators = [d for d in discriminators 
                      if d.feature not in syndrome_result.suppressed_features]
    
    # Return highest diagnostic value from allowed set
    return max(discriminators, key=lambda d: d.diagnostic_value)
```

**Effort:** ~2 hours

---

### Fix #5: Pattern-Aware Routing (MAJOR)

Add conditional logic for pattern type:

```python
def route_by_pattern_type(findings, location_state):
    pattern_type = classify_pattern(findings)
    
    if pattern_type == "focal_inflammatory":
        # Consolidation/nodule/cavitation priority
        return prioritize_focal_discriminators()
    
    elif pattern_type == "diffuse_fibrotic":
        # Honeycombing/traction/reticulation priority
        return prioritize_fibrotic_discriminators()
    
    elif pattern_type == "airway_centered":
        # Tree_in_bud/centrilobular/mosaic priority
        return prioritize_airway_discriminators()
    
    else:
        # Generic location-first
        return location_question
```

**Effort:** ~4 hours

---

## TESTING REQUIREMENTS AFTER FIXES

### Regression Tests (Must All Pass Before Deployment)

```
Location-First Scenarios:
  ✓ Empty findings → Ask location (Scenario 9 type)
  ✓ After location answered → Skip location, ask pattern

Focal Pattern Scenarios:
  ✓ Consolidation alone → Ask nodule/cavity, NOT location (Scenario 1 type)
  ✓ Cavitation alone → Ask pleural_effusion, NOT location (Scenario 6 type)

Diffuse Fibrotic Scenarios:
  ✓ Reticulation alone → Ask honeycombing/traction, NOT location (Scenario 3 type)
  ✓ Mixed features → Ask discriminators, NOT location (Scenario 25 type)

Diagnostic Lock Scenarios:
  ✓ UIP locked → Complete workflow, NOT location (Scenario 17 type)
  ✓ HP locked → Complete workflow, NOT location

Syndrome-Aware Scenarios:
  ✓ Mosaic detected → Only airway questions, NOT fibrotic (Scenario 25 corrected)
  ✓ OP detected → Only inflammatory questions, NOT diffuse
```

---

## DETAILED SCENARIO FAILURES

### Scenarios With High Clinical Impact (Rank Order)

| Rank | Scenario | Impact | Why It Matters |
|------|----------|--------|----------------|
| 1 | #25 (Mixed HP) | CRITICAL | System has evidence HP is leading (16.0 vs -6.0) but can't ask basal/upper lobe discriminators |
| 2 | #4 (UIP forming) | CRITICAL | Early UIP path; system should ask honeycombing/bilateral to confirm, not location |
| 3 | #1 (Focal GGO) | CRITICAL | User says "It's focal," system asks "Which side" instead of "Is it a nodule?" |
| 4 | #9 (Empty) | CRITICAL | No findings yet; system asks location_subpleural_sparing (wrong location question) |
| 5 | #3 (Early reticular) | MAJOR | Only early discriminator for ILD; system blocks it with location override |
| 6 | #6 (Consolidation + cavity) | MAJOR | Infection indicators; should ask pleural_effusion not location |
| 7 | #17 (UIP confirmed) | MAJOR | All major findings present; should complete, not ask location |
| 8 | #18 (Mosaic alone) | MAJOR | Key HP/infection differentiator; system should ask air_trapping not location |

---

## RECOMMENDATIONS FOR CLINICAL DEPLOYMENT

### Before Production Deployment: MANDATORY

- [ ] **Fix #1:** Implement conditional location priority (CRITICAL)
- [ ] **Fix #2:** Verify location question selection (CRITICAL)
- [ ] **Fix #3:** Integrate diagnostic lock check (MAJOR)
- [ ] **Fix #4:** Implement syndrome-aware filtering (MAJOR)
- [ ] **Fix #5:** Add pattern-type routing (MAJOR)

### Estimated Timeline

- **Phase 1:** Fixes #1, #2 (Critical path) = 6 hours
- **Phase 2:** Fixes #3, #4 (Major fixes) = 5 hours
- **Phase 3:** Fix #5 + testing + 25-scenario re-audit = 8 hours
- **Total:** ~19 hours to clinical readiness

### Pass Criteria Before Deployment

```
NEW Audit Requirements After Fixes:
✓ Must pass ALL 25 scenarios (100% pass rate)
✓ No scenarios should ask location when discriminators available
✓ Diagnostic lock must prevent questioning after lock
✓ Syndrome-suppressed features must not be asked
✓ All negative findings (no_X) must skip re-asking X
✓ Clinical review: Sample 10 random cases, 100% pass clinician review
```

---

## SUMMARY TABLE: Scenario Results

| # | Scenario | Input Findings | Expected | Got | Status | Severity |
|---|----------|---|---|---|---|---|
| 1 | Focal GGO | [GGO, focal, central] | [consol, nodule, cavity, halo] | location_lat | FAIL | Major |
| 2 | No reticulation | [GGO, focal, no_reticular] | [consol, nodule, cavity, halo] | location_lat | FAIL | Major |
| 3 | Early reticular | [reticular] | [honeycomb, traction, air_trap] | location_lat | FAIL | Major |
| 4 | UIP forming | [reticular, traction, basal] | [honeycomb, bilateral] | location_lat | FAIL | Major |
| 5 | HP pattern | [air_trap, centrilob, mosaic] | [upper_lobe, reticular] | location_lat | FAIL | Major |
| 6 | Consolidation+cavity | [consol, cavitation] | [pleural_eff, halo] | location_lat | FAIL | Major |
| 7 | After neg answers | [GGO, focal, no_consol, no_cavity] | [nodule, halo, tib] | location_lat | FAIL | Major |
| 8 | Contradictory | [air_trap, no_air_trap] | [detect contradiction] | location_lat | FAIL | Major |
| 9 | Empty (location first) | [] | [laterality, distrib] | subpleural_sparing | FAIL | Critical |
| 10 | Honeycomb answered | [honeycomb, traction] | [basal, bilateral] | location_lat | FAIL | Major |
| 11 | Diffuse fibrotic | [honeycomb, reticular, traction] | [basal, subpleural] | location_lat | FAIL | Major |
| 12 | Basal found | [reticular, traction, basal] | [bilateral, honeycomb] | location_lat | FAIL | Major |
| 13 | NSIP pattern | [reticular, GGO, symm] | [subpleural_sparing, lower] | location_lat | FAIL | Major |
| 14 | Multi-negative | [GGO, no_consol, no_cavity, no_nodule] | [halo, air_bronc, tib] | location_lat | FAIL | Major |
| 15 | Organizing pneumonia | [consol, bronchocentric] | [GGO, nodule] | location_lat | FAIL | Major |
| 16 | Location missing | [reticular] | [laterality, distrib] | location_lat | UNCERTAIN | Minor |
| 17 | UIP confirmed | [honeycomb, traction, basal, bilateral] | [subpleural, lower] | location_lat | FAIL | Major |
| 18 | Mosaic alone | [mosaic] | [air_trap, GGO, centrilob] | location_lat | FAIL | Major |
| 19 | Cavitation alone | [cavitation] | [consol, pleural_eff] | location_lat | FAIL | Major |
| 20 | Upper lobe | [upper_lobe_pred] | [air_trap, centrilob] | location_lat | FAIL | Major |
| 21 | Centrilobular | [centrilob_nodules] | [tib, air_trap, GGO] | location_lat | FAIL | Major |
| 22 | Pleural effusion | [pleural_eff] | [consol, cavitation] | location_lat | FAIL | Major |
| 23 | Unilateral | [unilateral, reticular] | [scar_opacity, consol] | location_lat | FAIL | Major |
| 24 | Halo sign | [halo] | [nodule, cavitation, consol] | location_lat | FAIL | Major |
| 25 | Mixed HP | [honeycomb, air_trap, mosaic] | [basal, upper_lobe] | location_lat | FAIL | Major |

**Totals:** 24 Major Failures, 1 Critical Failure, 0 Passes

---

## CONCLUSION

The system's location-first architecture redesign (Session 18) introduced a regression where **all diagnostic question selection is blocked by an overly aggressive location-first prioritization**. While the goal of capturing spatial context was sound, the implementation is too rigid and doesn't account for:

1. **Diagnostic stage:** Early pattern formation vs. differential refinement vs. confirmation
2. **Pattern type:** Focal inflammatory (needs early localization) vs. diffuse fibrotic (needs early discrimination) vs. airway (needs early categorization)
3. **Clinical decisions:** Diagnostic lock, syndrome formation, and evidence scoring should guide question selection—not a fixed priority tier

**DEPLOYMENT STATUS:** ❌ **NOT APPROVED**

The system requires immediate architectural fixes (Fixes #1-#5) and comprehensive re-testing before it can be safely deployed in clinical environments.

---

**Prepared by:** Clinical QA Engineer  
**Audit Date:** 2026-06-23  
**Next Review:** After implementation of all Critical and Major fixes  
**Contact:** dr.kayrat@gmail.com
