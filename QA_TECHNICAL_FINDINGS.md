# Clinical QA Audit - Technical Findings & Implementation Guide

## Document Purpose

This document provides developers with detailed technical findings and step-by-step implementation guidance for fixing the question sequencing failures identified in the 25-scenario QA audit.

---

## FINDING #1: Location-First Override Is Unconditional

### Current Code Location
- **File:** `src/core/question_engine.py`
- **Method:** `select_next_question()`
- **Lines:** ~170-190 (approximate)

### Current Implementation Pattern

```python
def select_next_question(self, current_findings, ...):
    # ... initialize pattern_state, location_state ...
    
    # PROBLEM: This check is unconditional
    if not location_state.is_location_complete():
        # Ask location question regardless of clinical stage
        return self._select_location_question(location_state)
    
    # Rest of logic only reached AFTER location complete
    return self._select_high_value_discriminator(...)
```

### Why This Fails

This implementation assumes location context must ALWAYS be gathered before pattern analysis. But clinically:

1. **Early focal patterns** (consolidation, nodule, cavitation) need localization EARLY
2. **Early diffuse patterns** (reticulation, honeycombing) need pattern discrimination EARLY
   - Location is useful but secondary for syndrome formation
3. **Diagnostic lock** changes priority: if diagnosis locked, ask location for extent/severity ONLY
4. **Syndrome context** should gate location questions: if syndrome demands specific features, ask those first

### Test Case Demonstrating Failure

```python
# Scenario 4: Input = [reticulation, traction_bronchiectasis, basal_predominance]
# Clinical expectation: Ask "Do you see honeycombing?" (confirms UIP) or 
#                      "Is it bilateral?" (confirms extent)
# Current behavior: Asks "What is the laterality?" (already implied by basal)
# Why: location_state.is_location_complete() == False unconditionally triggers location question
```

### Required Fix

Replace unconditional check with conditional routing:

```python
def select_next_question(self, current_findings, pattern_state, clinical_facts_registry,
                        differential, location_state, evidence_scores, syndrome_result):
    """Select next question with CONDITIONAL location priority."""
    
    # NEW: Determine if location priority applies
    should_prioritize_location = self._should_prioritize_location_context(
        syndrome_result=syndrome_result,
        findings=current_findings,
        location_state=location_state,
        evidence_scores=evidence_scores
    )
    
    # TIER 1: Location (if appropriate to ask)
    if should_prioritize_location and not location_state.is_location_complete():
        return self._select_location_question(location_state)
    
    # TIER 2-4: Pattern characteristics, discriminators, safety checks
    # (existing logic below this point)
    return self._select_high_value_discriminator(...)
```

### Implementation of `_should_prioritize_location_context()`

```python
def _should_prioritize_location_context(self, syndrome_result, findings,
                                       location_state, evidence_scores):
    """Determine if location context should be prioritized.
    
    Location should be prioritized in these cases:
    1. No findings yet (pure setup stage)
    2. Focal pattern detected (consolidation/nodule/cavity - needs localization)
    3. Diagnostic lock not active (once locked, location is refinement only)
    4. No syndrome formed yet (location helps form syndrome)
    
    Location should NOT be prioritized when:
    1. Syndrome already formed (discriminators take precedence)
    2. Diagnostic lock is active (skip to completion)
    3. Early discriminators available (diffuse ILD)
    """
    
    # Case 1: No findings yet - START WITH LOCATION
    if not findings or len(findings) == 0:
        return True
    
    # Case 2: Focal pattern detected
    focal_indicators = {'consolidation', 'nodule', 'cavitation', 'halo_sign', 
                       'pleural_effusion', 'mediastinal_lymphadenopathy'}
    if any(finding in focal_indicators for finding in findings):
        return True
    
    # Case 3: Check diagnostic lock
    if evidence_scores and len(evidence_scores) > 0:
        lock_status = self.diagnostic_lock_engine.check_lock(evidence_scores)
        if lock_status and lock_status.get('locked'):
            # Diagnosis locked; location is detail refinement only
            return False
    
    # Case 4: Syndrome not yet formed
    if syndrome_result is None or syndrome_result.primary_syndrome is None:
        # Pre-diagnostic stage: might ask location if no focal pattern
        # but if diffuse pattern hints available, ask discriminators first
        diffuse_pattern_hints = {'reticulation', 'honeycombing', 'ground_glass',
                                'air_trapping', 'mosaic_attenuation'}
        if any(finding in diffuse_pattern_hints for finding in findings):
            # Diffuse pattern detected, ask discriminators NOT location
            return False
        # Otherwise (mixed or unclear), ask location
        return True
    
    # Case 5: Syndrome already formed - location is secondary
    if syndrome_result.primary_syndrome is not None:
        return False
    
    # Default: if unclear, ask location (safe path)
    return True
```

### Testing for Fix #1

```python
def test_location_priority_focal_pattern():
    """Focal pattern should prioritize consolidation/nodule, NOT location"""
    findings = {'consolidation'}
    location_state = LocationState()  # Incomplete
    
    next_q = engine.select_next_question(findings, ..., location_state)
    
    # Should ask about consolidation characteristics, NOT location
    assert next_q['target_feature'] in ['nodule', 'pleural_effusion', 'halo']
    assert next_q['target_feature'] != 'location_laterality'

def test_location_priority_empty():
    """Empty findings should ask location first"""
    findings = set()
    location_state = LocationState()
    
    next_q = engine.select_next_question(findings, ..., location_state)
    
    # Should ask location
    assert next_q['target_feature'].startswith('location_')

def test_location_priority_syndrome_formed():
    """After syndrome formed, discriminators take priority"""
    findings = {'air_trapping', 'centrilobular_nodules', 'mosaic_attenuation'}
    location_state = LocationState()  # Incomplete
    syndrome_result = SyndromeFormationResult(
        primary_syndrome='mosaic_small_airway_syndrome',
        confidence=0.70
    )
    
    next_q = engine.select_next_question(findings, ..., location_state, ..., syndrome_result)
    
    # Should ask discriminator (e.g., upper_lobe), NOT location
    assert next_q['target_feature'] in ['upper_lobe', 'reticulation']
    assert next_q['target_feature'] != 'location_laterality'
```

---

## FINDING #2: Location Question Selection Returns Wrong Type

### Test Case Demonstrating Failure

**Scenario 9:**
```
Input: [] (No findings)
Expected: location_laterality OR location_distribution OR location_extent
Got: subpleural_sparing
```

`subpleural_sparing` is NOT a location question—it's a finding characteristic.

### Root Cause

The `_select_location_question()` method is either:
1. Not using LocationQuestionLibrary correctly, OR
2. Falling through to discriminator selection instead of staying in location domain

### Code Investigation

Check `src/core/location_context.py`:

```python
class LocationQuestionLibrary:
    """Provides location context questions."""
    
    QUESTIONS = [
        LocationQuestion(
            id='location_laterality',
            question="What is the predominant laterality?",
            # ...
        ),
        LocationQuestion(
            id='location_distribution',
            question="What is the distribution pattern?",
            # ...
        ),
        # etc
    ]
```

### Required Fix

In `question_engine.py`:

```python
def _select_location_question(self, location_state):
    """Select next unanswered location context question.
    
    Returns:
        Dict with location question details (target_feature starts with 'location_')
    """
    # Get location questions from library
    location_questions = self.location_question_library.QUESTIONS
    
    # Filter to unanswered questions only
    unanswered_questions = [
        q for q in location_questions
        if q.id not in location_state.answered_fields
    ]
    
    # If all location questions answered, return None
    if not unanswered_questions:
        return None
    
    # Return first unanswered location question
    next_location_q = unanswered_questions[0]
    
    # Build response dict
    return {
        'type': 'location',
        'target_feature': next_location_q.id,  # MUST start with 'location_'
        'question': next_location_q.question,
        'reason': 'Establishing spatial context for accurate diagnosis',
        'parent_pattern': None
    }
```

### Validation Check

```python
def _validate_location_question(self, question_dict):
    """Verify returned question is actually a location question."""
    target = question_dict.get('target_feature', '')
    
    # Location questions MUST start with 'location_'
    if question_dict.get('type') == 'location':
        assert target.startswith('location_'), \
            f"Location question has wrong target: {target}"
    
    return True
```

### Testing for Fix #2

```python
def test_empty_findings_asks_location():
    """With no findings, should ask first location question"""
    findings = set()
    location_state = LocationState()
    
    next_q = engine.select_next_question(findings, ..., location_state)
    
    # Must be a location question
    assert next_q['type'] == 'location'
    assert next_q['target_feature'].startswith('location_')
    assert next_q['target_feature'] in [
        'location_laterality',
        'location_distribution',
        'location_extent',
        'location_cranio_caudal',
        'location_symmetry'
    ]

def test_location_questions_sequential():
    """Location questions should be asked in order"""
    findings = set()
    
    # First call - should ask laterality
    location_state1 = LocationState()
    q1 = engine.select_next_question(findings, ..., location_state1)
    assert q1['target_feature'] == 'location_laterality'
    
    # After answering laterality
    location_state1.answer_field('location_laterality', 'bilateral')
    
    # Second call - should ask distribution (next unanswered)
    q2 = engine.select_next_question(findings, ..., location_state1)
    assert q2['target_feature'] in [
        'location_distribution',
        'location_extent',
        'location_cranio_caudal',
        'location_symmetry'
    ]
```

---

## FINDING #3: Diagnostic Lock Not Integrated Into Question Selection

### Current State

**Diagnostic lock IS calculated:**
- File: `src/core/diagnostic_lock_engine.py`
- Called in: `workflow_engine.py` line ~230+
- Returns: `DiagnosticLock` with `locked`, `leader`, `gap_to_leader`, etc.

**BUT diagnostic lock is NOT checked in question selection:**
- File: `src/core/question_engine.py`
- `select_next_question()` doesn't receive or check lock status
- Result: Questions continue after diagnosis is mathematically secured

### Test Case Demonstrating Failure

**Scenario 17:**
```
Input: [honeycombing, traction_bronchiectasis, basal_predominance, bilateral_distribution]
Status: All major UIP findings present
Expected behavior: Diagnostic lock activated → return type='complete'
Actual behavior: Asks location_laterality

Why: QuestionEngine doesn't know diagnostic lock is active
```

### Required Fix

### Step 1: Pass lock status to question engine

In `workflow_engine.py`:

```python
def execute_workflow(self, findings, registry, location_state):
    # ... existing code ...
    
    # Calculate evidence scores
    evidence_scores = self.evidence_engine.recalculate(findings)
    
    # NEW: Calculate diagnostic lock status
    differential_early = self._convert_evidence_to_differential(evidence_scores)
    diagnostic_lock = self.diagnostic_lock_engine.check_lock(
        evidence_scores,
        differential_early
    )
    
    # Pass lock status to question engine
    next_question = self.question_engine.select_next_question(
        findings,
        pattern_state,
        clinical_facts_registry=registry,
        differential=differential_early,
        location_state=location_state,
        evidence_scores=evidence_scores,
        syndrome_result=syndrome_formation_result,
        diagnostic_lock=diagnostic_lock  # NEW PARAMETER
    )
```

### Step 2: Check lock in question engine

In `question_engine.py`:

```python
def select_next_question(self, current_findings, pattern_state, 
                        clinical_facts_registry, differential, location_state,
                        evidence_scores, syndrome_result,
                        diagnostic_lock=None):  # NEW PARAMETER
    """Select next question, respecting diagnostic lock status."""
    
    # NEW: If diagnostic lock is active, skip questioning
    if diagnostic_lock and diagnostic_lock.locked:
        return {
            'type': 'complete',
            'question': 'Analysis Complete',
            'target_feature': None,
            'reason': f"Diagnosis locked: {diagnostic_lock.leader} "
                     f"(gap to competitor: {diagnostic_lock.gap_to_leader:.1f})",
            'parent_pattern': None
        }
    
    # Otherwise: standard question selection
    return self._select_next_question_standard(...)
```

### Testing for Fix #3

```python
def test_diagnostic_lock_completes_workflow():
    """When diagnosis locked, should return type='complete'"""
    findings = {'honeycombing', 'traction_bronchiectasis', 'basal_predominance',
               'bilateral_distribution', 'subpleural_location'}
    
    # All UIP findings present - should lock
    diagnostic_lock = DiagnosticLock(
        locked=True,
        leader='probable_uip',
        gap_to_leader=15.0,  # Large gap to competitors
        reason='All required UIP features present'
    )
    
    next_q = engine.select_next_question(
        findings, ..., diagnostic_lock=diagnostic_lock
    )
    
    # Should return completion, not a question
    assert next_q['type'] == 'complete'
    assert next_q['target_feature'] is None

def test_diagnostic_lock_prevents_discriminators():
    """Once locked, should not ask discriminators"""
    findings = {'honeycombing', 'traction_bronchiectasis', 'basal_predominance'}
    
    diagnostic_lock = DiagnosticLock(
        locked=True,
        leader='probable_uip',
        gap_to_leader=12.0
    )
    
    next_q = engine.select_next_question(findings, ..., diagnostic_lock=diagnostic_lock)
    
    # Should not ask discriminators like "bilateral_distribution"
    assert next_q['type'] == 'complete'
```

---

## FINDING #4: Syndrome-Aware Feature Filtering Not Applied

### Current State

**Syndrome formation IS calculated:**
- File: `src/core/syndrome_formation_engine.py`
- Returns: `SyndromeFormationResult` with:
  - `allowed_question_domains`: Which feature types to ask
  - `suppressed_features`: Which features should NOT be asked
  
**BUT filtering IS NOT applied in question selection:**
- File: `src/core/question_engine.py`
- Discriminators selected without checking syndrome constraints
- Result: Wrong pattern questions can be asked

### Test Case Demonstrating Failure

**Scenario 25:**
```
Findings: [honeycombing, air_trapping, mosaic_attenuation]
Syndrome detected: mosaic_small_airway_syndrome
  - Allowed domains: {centrilobular_nodules, bronchial_wall, air_trapping, 
                      tree_in_bud, mosaic_attenuation}
  - Suppressed features: {cavity, consolidation, basal_predominance, honeycombing}

Problem: System should NOT ask "basal_predominance" (it's suppressed)
         But honeycombing is in findings, so basal would help differentiate
         UIP (basal + honeycombing) from HP (upper + air_trapping)

Current behavior: Asks location_laterality (location override)
Expected behavior: Asks "upper_lobe" to differentiate UIP vs HP
                  (upper_lobe IS in allowed_question_domains for HP pathway)
```

### Required Fix

In `question_engine.py`:

```python
def _select_high_value_discriminator(self, differential, current_findings,
                                    syndrome_result=None):
    """Select highest diagnostic value discriminator.
    
    NEW: Respect syndrome-allowed question domains.
    """
    
    # Build list of candidate discriminators
    candidates = []
    
    # Get discriminators for current differential pair
    if differential and differential.get('primary_candidate'):
        leader = differential['primary_candidate']
        alternatives = differential.get('alternative_candidates', [])
        
        for alt in alternatives:
            pair_discriminators = get_discriminators_for_pair(leader, alt)
            
            # FILTER: Only include discriminators in allowed domains
            for discriminator in pair_discriminators:
                feature = discriminator['feature']
                
                # NEW: Check syndrome filtering
                if syndrome_result:
                    # Skip if feature is suppressed by syndrome
                    if feature in syndrome_result.suppressed_features:
                        continue
                    
                    # Skip if feature not in allowed domains
                    if (syndrome_result.allowed_question_domains and
                        feature not in syndrome_result.allowed_question_domains):
                        continue
                
                # Skip if already answered
                if feature in current_findings or f'no_{feature}' in current_findings:
                    continue
                
                candidates.append(discriminator)
    
    # Return highest diagnostic value
    if candidates:
        best = max(candidates, key=lambda d: d.get('diagnostic_value', 0))
        return self._build_question_dict(best)
    
    return None
```

### Testing for Fix #4

```python
def test_syndrome_suppressed_features_skipped():
    """Should not ask features suppressed by syndrome"""
    findings = {'honeycombing', 'air_trapping', 'mosaic_attenuation'}
    
    syndrome_result = SyndromeFormationResult(
        primary_syndrome='mosaic_small_airway_syndrome',
        allowed_question_domains={'centrilobular_nodules', 'air_trapping', 'tree_in_bud'},
        suppressed_features={'basal_predominance', 'cavity', 'consolidation'}
    )
    
    next_q = engine.select_next_question(findings, ..., syndrome_result=syndrome_result)
    
    # Should NOT ask basal_predominance (it's suppressed)
    assert next_q['target_feature'] != 'basal_predominance'
    
    # Should ask something in allowed_question_domains
    assert next_q['target_feature'] in [
        'centrilobular_nodules', 'air_trapping', 'tree_in_bud'
    ] or next_q['target_feature'].startswith('location_')

def test_syndrome_allowed_domains_respected():
    """Should only ask features in allowed_question_domains"""
    findings = {'reticulation'}
    
    syndrome_result = SyndromeFormationResult(
        primary_syndrome='probable_uip_syndrome',
        allowed_question_domains={'honeycombing', 'traction_bronchiectasis', 
                                 'basal_predominance', 'bilateral_distribution'}
    )
    
    next_q = engine.select_next_question(findings, ..., syndrome_result=syndrome_result)
    
    # Should ask from allowed domains
    if next_q['type'] != 'complete':
        assert next_q['target_feature'] in syndrome_result.allowed_question_domains \
               or next_q['target_feature'].startswith('location_')
```

---

## FINDING #5: Pattern-Type Routing Not Implemented

### Current State

The question engine treats all pattern types uniformly. No distinction between:
- **Focal inflammatory:** Consolidation, nodule, cavitation
- **Diffuse fibrotic:** Honeycombing, traction, reticulation  
- **Airway-centered:** Tree-in-bud, centrilobular, mosaic

### Required Implementation

Add pattern classification and conditional routing:

```python
def _classify_pattern_type(self, findings):
    """Classify the current imaging pattern type.
    
    Returns:
        'focal_inflammatory' | 'diffuse_fibrotic' | 'airway_centered' | None
    """
    
    # Focal inflammatory indicators
    focal_indicators = {'consolidation', 'nodule', 'cavitation', 'halo_sign',
                       'pleural_effusion', 'mediastinal_lymphadenopathy'}
    
    # Diffuse fibrotic indicators
    fibrotic_indicators = {'honeycombing', 'reticulation', 'traction_bronchiectasis',
                          'subpleural_sparing', 'subpleural_distribution'}
    
    # Airway-centered indicators
    airway_indicators = {'tree_in_bud', 'centrilobular_nodules', 'mosaic_attenuation',
                        'bronchial_wall_thickening', 'bronchiectasis'}
    
    focal_count = sum(1 for f in findings if f in focal_indicators)
    fibrotic_count = sum(1 for f in findings if f in fibrotic_indicators)
    airway_count = sum(1 for f in findings if f in airway_indicators)
    
    # Determine dominant pattern
    max_count = max(focal_count, fibrotic_count, airway_count)
    
    if max_count == 0:
        return None  # No clear pattern yet
    
    if focal_count == max_count:
        return 'focal_inflammatory'
    elif fibrotic_count == max_count:
        return 'diffuse_fibrotic'
    else:
        return 'airway_centered'

def _get_pattern_priority_questions(self, pattern_type, current_findings):
    """Get next questions prioritized by pattern type."""
    
    if pattern_type == 'focal_inflammatory':
        # Priority: consolidation → nodule → cavitation → pleural_effusion → halo
        candidates = [
            'consolidation', 'nodule', 'cavitation', 'pleural_effusion',
            'halo_sign', 'air_bronchogram'
        ]
    
    elif pattern_type == 'diffuse_fibrotic':
        # Priority: honeycombing → traction → reticulation → basal/bilateral
        candidates = [
            'honeycombing', 'traction_bronchiectasis', 'reticulation',
            'basal_predominance', 'bilateral_distribution', 'subpleural_sparing'
        ]
    
    elif pattern_type == 'airway_centered':
        # Priority: air_trapping → centrilobular → tree_in_bud → mosaic
        candidates = [
            'air_trapping', 'centrilobular_nodules', 'tree_in_bud',
            'mosaic_attenuation', 'upper_lobe_predominance'
        ]
    
    else:
        return []
    
    # Filter to unanswered questions
    unanswered = [q for q in candidates
                 if q not in current_findings and f'no_{q}' not in current_findings]
    
    return unanswered
```

### Integration into Question Selection

```python
def select_next_question(self, ...):
    # ... existing location/lock checks ...
    
    # NEW: Pattern-aware routing
    pattern_type = self._classify_pattern_type(current_findings)
    
    if pattern_type and pattern_type != 'None':
        # Get pattern-prioritized questions
        priority_questions = self._get_pattern_priority_questions(pattern_type, current_findings)
        
        if priority_questions:
            # Build question for top-priority unanswered question
            target_feature = priority_questions[0]
            
            # Build question dict and return
            return {
                'type': 'primary',
                'target_feature': target_feature,
                'question': self._get_question_text(target_feature),
                'reason': f'Pattern-based priority: {pattern_type}',
                'parent_pattern': None
            }
    
    # Fall through to existing discriminator logic
    return self._select_high_value_discriminator(...)
```

### Testing for Fix #5

```python
def test_focal_pattern_asks_focal_questions():
    """Focal pattern should prioritize consolidation/nodule"""
    findings = {'consolidation'}
    
    next_q = engine.select_next_question(findings, ...)
    
    # Should ask focal discriminators
    assert next_q['target_feature'] in [
        'nodule', 'pleural_effusion', 'halo_sign', 'air_bronchogram'
    ]

def test_fibrotic_pattern_asks_fibrotic_questions():
    """Fibrotic pattern should prioritize honeycombing/traction"""
    findings = {'reticulation'}
    
    next_q = engine.select_next_question(findings, ...)
    
    # Should ask fibrotic discriminators
    assert next_q['target_feature'] in [
        'honeycombing', 'traction_bronchiectasis', 'basal_predominance',
        'bilateral_distribution', 'subpleural_sparing'
    ]

def test_airway_pattern_asks_airway_questions():
    """Airway pattern should prioritize air_trapping/centrilobular"""
    findings = {'mosaic_attenuation'}
    
    next_q = engine.select_next_question(findings, ...)
    
    # Should ask airway discriminators
    assert next_q['target_feature'] in [
        'air_trapping', 'centrilobular_nodules', 'tree_in_bud',
        'upper_lobe_predominance'
    ]
```

---

## Implementation Checklist

### Phase 1: Critical Path (Fixes #1-#2) - ~6 hours

- [ ] Read and understand current location_state logic
- [ ] Implement `_should_prioritize_location_context()`
- [ ] Update `select_next_question()` with conditional check
- [ ] Fix `_select_location_question()` to use LocationQuestionLibrary
- [ ] Add validation that location questions return `location_*` IDs
- [ ] Write unit tests for both fixes
- [ ] Run existing test suite to verify no regression
- [ ] Test Scenarios 1-25 (expect improvement in failures)

### Phase 2: Major Fixes (Fixes #3-#4) - ~5 hours

- [ ] Pass diagnostic_lock to question_engine.select_next_question()
- [ ] Check lock status and return 'complete' type if locked
- [ ] Filter discriminators by syndrome.allowed_question_domains
- [ ] Skip syndrome.suppressed_features in candidate selection
- [ ] Write unit tests for lock integration
- [ ] Write unit tests for syndrome filtering
- [ ] Run existing test suite
- [ ] Test Scenarios 4, 17, 25 (lock and syndrome scenarios)

### Phase 3: Pattern Routing (Fix #5) - ~4 hours

- [ ] Implement `_classify_pattern_type()`
- [ ] Implement `_get_pattern_priority_questions()`
- [ ] Integrate into `select_next_question()` flow
- [ ] Write unit tests for pattern classification
- [ ] Write unit tests for pattern routing
- [ ] Run existing test suite
- [ ] Test all 25 scenarios with pattern routing active

### Phase 4: Testing & Validation - ~5 hours

- [ ] Run full 25-scenario QA audit
- [ ] Verify 100% pass rate or document any remaining issues
- [ ] Clinical review: Have radiologist validate question sequences
- [ ] Regression testing: Ensure old tests still pass
- [ ] Document any limitations or known issues
- [ ] Update code comments explaining conditional logic

---

## Code Review Checklist

When reviewing fixes before deployment:

- [ ] All location questions have target_feature starting with 'location_'
- [ ] Conditional logic for location priority is clearly documented
- [ ] Diagnostic lock is always passed to question_engine
- [ ] Syndrome filtering respects both allowed_domains and suppressed_features
- [ ] Pattern classification correctly identifies focal/fibrotic/airway patterns
- [ ] All 25 scenarios pass with expected question sequences
- [ ] No regressions in existing diagnostic workflows
- [ ] Performance is acceptable (no N^2 loops in question selection)
- [ ] Error handling for missing/null syndrome results

---

## Risk Mitigation

**Risk:** Breaking existing diagnostic workflows

**Mitigation:** 
- Run full regression test suite after each fix
- Implement incrementally (Phase 1 → Phase 2 → etc)
- Get code review before each phase
- Test with real clinical cases (10+ sample cases)

**Risk:** Location priority is now too loose (regresses back to original problem)

**Mitigation:**
- `_should_prioritize_location_context()` has explicit decision criteria
- Code comments explain when location should be asked
- Unit tests verify each condition path
- Clinical review confirms locations are asked when appropriate

---

## Estimated Timeline

| Phase | Task | Effort | Blocker? |
|-------|------|--------|----------|
| 1 | Fix #1: Conditional location | 4h | No |
| 1 | Fix #2: Location question selection | 2h | No |
| 2 | Fix #3: Diagnostic lock integration | 3h | No |
| 2 | Fix #4: Syndrome filtering | 2h | No |
| 3 | Fix #5: Pattern routing | 4h | No |
| 4 | Testing, validation, review | 5h | Yes |
| **Total** | | **20h** | **Test phase** |

**Expected Deployment:** After phase 4 completion + clinical sign-off

---

## References

- Current memory index: `/Users/dr.murzalin/.claude/projects/[project]/memory/MEMORY.md`
- Architecture documentation: `LOCATION_CONTEXT_ARCHITECTURE.md`
- Syndrome documentation: `SESSION_17_COMPLETION.md`
- Lock documentation: `SESSION_16_COMPLETION.md`
