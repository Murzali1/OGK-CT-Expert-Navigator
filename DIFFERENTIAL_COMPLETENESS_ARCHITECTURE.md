# Differential Completeness Architecture - Critical Principle

**Date:** 2026-06-22  
**Status:** ARCHITECTURAL PLAN (NOT IMPLEMENTED)  
**Criticality:** CRITICAL - DIAGNOSTIC REASONING CORE  
**Scope:** Ensures all competing diagnoses are systematically ruled out

---

## Problem Statement

Current system exhibits **confirmation bias:**
- Asks questions that SUPPORT leading hypothesis
- Stops after sufficient support is gathered
- **NEVER checks if competing diagnoses are actually ruled out**

### Evidence

```
Differential:
1. probable_uip (confidence 0.85)
2. fibrotic_nsip (confidence 0.12)
3. fibrotic_hp (confidence 0.03)

Current workflow:
Q1: "Is honeycombing present?" → YES (supports UIP)
Q2: "Is traction_bronchiectasis present?" → YES (supports UIP)
Q3: "Is basal_predominance present?" → YES (supports UIP)
→ Workflow completes: "UIP confirmed!"

WRONG:
- Never asked about subpleural_sparing (discriminates UIP vs NSIP)
- Never asked about ground_glass_predominance (discriminates UIP vs NSIP)
- Never asked about air_trapping (discriminates UIP vs HP)
- NSIP still has 0.12 confidence - viable alternative!
- System didn't RULE OUT competitors, just confirmed leader
```

### Root Cause

No completion rule validates that competing diagnoses have been systematically addressed.

Workflow termination happens when:
```python
if len(differential) == 1 or confidence[0] > 0.90:
    return complete_workflow()
```

**WRONG:** Doesn't check if alternative diagnoses were actually ruled out.

---

## New Core Principle: "Rule Out Competitors"

### Principle Statement

**System MUST NOT complete workflow until:**

1. **Primary diagnosis is supported** (confidence > threshold)
2. **ALL viable competing diagnoses are systematically ruled out**

Viable competitor = confidence > 5% (or configurable threshold)

### Example: Correct Workflow

```
Differential:
1. probable_uip (0.85) - PRIMARY
2. fibrotic_nsip (0.12) - VIABLE COMPETITOR
3. fibrotic_hp (0.03) - WEAK COMPETITOR (not required to rule out)

REQUIRED DISCRIMINATORS:

For UIP vs NSIP:
- subpleural_sparing (UIP=0.05, NSIP=0.40)
- ground_glass_predominance (UIP=0.15, NSIP=0.60)
- symmetric_lower_lobe (UIP=0.90, NSIP=0.50)

For UIP vs HP:
- air_trapping (UIP=0.10, HP=0.85)
- mosaic_attenuation (UIP=0.05, HP=0.70)
- centrilobular_nodules (UIP=0.05, HP=0.75)
- upper_mid_lung (UIP=0.10, HP=0.75)

Workflow:

Q1: "Honeycombing?" → YES (supports all)
Q2: "Traction?" → YES (supports UIP/NSIP, against HP)
Q3: "Basal?" → YES (supports UIP, against HP/NSIP)
Q4: "Subpleural_sparing?" → NO (supports UIP, against NSIP)
   → Now NSIP confidence drops to 0.02 (no longer viable)
Q5: "Air_trapping?" → NO (supports UIP, confirms not HP)
   → Now HP confidence stays 0.03 (not viable, don't ask more)
→ Workflow completes: "UIP confirmed AND competitors ruled out"
```

---

## Architecture Components

### 1. Required Discriminators Mapping

**get_required_discriminators(differential) → Dict**

```python
def get_required_discriminators(
    differential: List[DifferentialHypothesis]
) -> Dict[str, List[str]]:
    """
    For each viable competitor in differential (confidence > 0.05),
    return the discriminating features that MUST be evaluated.
    
    Returns:
    {
        'primary_vs_nsip': [
            'subpleural_sparing',
            'ground_glass_predominance',
            'symmetric_lower_lobe_distribution'
        ],
        'primary_vs_hp': [
            'air_trapping',
            'mosaic_attenuation',
            'centrilobular_nodules',
            'upper_mid_lung_predominance'
        ]
    }
    
    Logic:
    1. Identify primary diagnosis (confidence[0])
    2. For each competitor with confidence > threshold:
       - Get discriminating features between primary and competitor
       - Return features that are unresolved
    """
```

### 2. Discriminator Resolution Tracking

**Track which required discriminators have been evaluated:**

```python
class DifferentialCompleteness:
    """Track evaluation status of required discriminators."""
    
    def __init__(self, differential: List[DifferentialHypothesis]):
        self.differential = differential
        self.required_discriminators = self._build_required_map()
        self.evaluated_discriminators: Set[str] = set()
    
    def mark_discriminator_evaluated(self, feature: str, finding: bool):
        """Mark a discriminator as evaluated (answer doesn't matter, just that it was asked)."""
        self.evaluated_discriminators.add(feature)
    
    def get_unevaluated_discriminators(self) -> Dict[str, List[str]]:
        """Return discriminators that still need evaluation."""
        unevaluated = {}
        for pair, features in self.required_discriminators.items():
            missing = [f for f in features if f not in self.evaluated_discriminators]
            if missing:
                unevaluated[pair] = missing
        return unevaluated
    
    def is_differential_complete(self) -> bool:
        """Check if all required discriminators have been evaluated."""
        return len(self.get_unevaluated_discriminators()) == 0
    
    def get_required_to_ask(self) -> List[str]:
        """Get list of discriminators that MUST be asked before completion."""
        all_required = []
        for features in self.required_discriminators.values():
            all_required.extend(features)
        return [f for f in all_required if f not in self.evaluated_discriminators]
```

### 3. Workflow Completion Rule

**BEFORE (WRONG):**
```python
if primary_confidence > 0.90:
    return complete_workflow()
```

**AFTER (CORRECT):**
```python
def can_complete_workflow(
    differential: List[DifferentialHypothesis],
    primary_fully_characterized: bool,
    location_complete: bool,
    discriminator_completeness: DifferentialCompleteness
) -> Tuple[bool, str]:
    """
    Check if workflow can be completed.
    
    Requirements:
    1. Primary diagnosis fully characterized (all characteristics answered)
    2. Location context complete
    3. All required discriminators evaluated
    4. No unresolved high-value discriminator remains
    
    Returns: (can_complete, reason)
    """
    
    # Requirement 1: Primary pattern fully characterized
    if not primary_fully_characterized:
        return False, "Primary pattern not fully characterized"
    
    # Requirement 2: Location context complete
    if not location_complete:
        return False, "Location context incomplete"
    
    # Requirement 3: All required discriminators evaluated
    unevaluated = discriminator_completeness.get_unevaluated_discriminators()
    if unevaluated:
        missing = []
        for pair, features in unevaluated.items():
            missing.extend(features)
        return False, f"Unresolved discriminators: {missing}"
    
    # Requirement 4: No unresolved high-value discriminator
    # (sanity check: ensure we didn't miss any)
    unresolved_high_dv = find_unanswered_high_dv_questions(
        differential,
        current_findings
    )
    if unresolved_high_dv:
        return False, f"Unresolved high-value discriminators: {unresolved_high_dv}"
    
    # All requirements met
    return True, "Differential complete - all competitors ruled out"
```

### 4. Diagnosis Pair Discriminators Map

**Define what discriminates each diagnosis pair:**

```python
DIAGNOSIS_PAIR_DISCRIMINATORS = {
    # UIP vs NSIP
    ('probable_uip', 'fibrotic_nsip'): {
        'pair': 'UIP_vs_NSIP',
        'threshold': 0.05,  # Ask if either > 5% confidence
        'required_features': [
            'subpleural_sparing',           # UIP=0.05, NSIP=0.40
            'ground_glass_predominance',    # UIP=0.15, NSIP=0.60
            'symmetric_lower_lobe',         # UIP=0.90, NSIP=0.50
            'traction_bronchiectasis',      # UIP=0.85, NSIP=0.50
        ]
    },
    
    # UIP vs HP
    ('probable_uip', 'fibrotic_hp'): {
        'pair': 'UIP_vs_HP',
        'threshold': 0.03,
        'required_features': [
            'air_trapping',                 # UIP=0.10, HP=0.85
            'mosaic_attenuation',           # UIP=0.05, HP=0.70
            'centrilobular_nodules',        # UIP=0.05, HP=0.75
            'upper_or_mid_lung',            # UIP=0.10, HP=0.75
            'subpleural_sparing',           # UIP=0.05, HP=0.95
        ]
    },
    
    # NSIP vs HP
    ('fibrotic_nsip', 'fibrotic_hp'): {
        'pair': 'NSIP_vs_HP',
        'threshold': 0.03,
        'required_features': [
            'air_trapping',                 # NSIP=0.20, HP=0.85
            'centrilobular_nodules',        # NSIP=0.05, HP=0.75
            'upper_or_mid_lung',            # NSIP=0.20, HP=0.75
        ]
    },
    
    # UIP vs OP
    ('probable_uip', 'organizing_pneumonia'): {
        'pair': 'UIP_vs_OP',
        'threshold': 0.05,
        'required_features': [
            'honeycombing',                 # UIP=0.80, OP=0.05
            'traction_bronchiectasis',      # UIP=0.85, OP=0.10
            'architectural_distortion',     # UIP=0.75, OP=0.05
            'bronchocentric_distribution',  # UIP=0.05, OP=0.70
        ]
    },
    
    # ... more pairs as needed
}
```

### 5. Integration with Question Engine

**Modify select_next_question() to enforce completion rule:**

```python
def select_next_question(
    current_findings: Set[str],
    location_state: LocationState,
    pattern_state: Dict,
    differential: List[DifferentialHypothesis],
    discriminator_completeness: DifferentialCompleteness
) -> Optional[Dict]:
    """
    Select next question with completion rule enforcement.
    
    If workflow would complete but discriminators not evaluated:
    - BLOCK completion
    - Force asking required discriminators
    """
    
    # STAGE 1-3: Normal question selection (location, characteristics, discriminating)
    next_question = normal_question_selection(...)
    if next_question:
        return next_question
    
    # STAGE 4: Check completion rule
    can_complete, reason = can_complete_workflow(
        differential,
        primary_fully_characterized=True,
        location_complete=location_state.is_location_complete(),
        discriminator_completeness=discriminator_completeness
    )
    
    if can_complete:
        # All requirements met - workflow complete
        return None
    
    # STAGE 5: Forced discriminator evaluation
    # If completion blocked due to unevaluated discriminators:
    unevaluated = discriminator_completeness.get_unevaluated_discriminators()
    if unevaluated:
        # Get highest-priority unevaluated discriminator
        top_discriminator = self._get_top_unevaluated(unevaluated, differential)
        return self._create_discriminating_question(top_discriminator)
    
    # Still can't complete - shouldn't reach here
    return None
```

---

## Implementation Strategy

### Phase 1: Define Discriminator Mappings

1. [ ] Create DIAGNOSIS_PAIR_DISCRIMINATORS mapping
2. [ ] Define confidence thresholds for "viable competitor"
3. [ ] Map all diagnosis pairs with discriminators

### Phase 2: Build Completeness Tracking

1. [ ] Create DifferentialCompleteness class
2. [ ] Implement required_discriminators calculation
3. [ ] Implement completion validation

### Phase 3: Enforce Completion Rule

1. [ ] Modify can_complete_workflow() logic
2. [ ] Block premature completion
3. [ ] Force required discriminator evaluation

### Phase 4: Integrate with Question Engine

1. [ ] Pass discriminator_completeness to select_next_question()
2. [ ] Mark discriminators as evaluated when asked
3. [ ] Block workflow completion if rule not satisfied

### Phase 5: Testing & Validation

1. [ ] Unit tests for discriminator mapping
2. [ ] Integration tests for completion rule
3. [ ] Verify all competitors systematically ruled out

---

## Success Criteria

✅ **Never complete workflow prematurely**
- Differential with NSIP + UIP: must evaluate subpleural_sparing, ground_glass
- Differential with HP + UIP: must evaluate air_trapping, centrilobular_nodules
- Differential with OP + UIP: must evaluate honeycombing, traction, bronchocentric

✅ **All viable competitors ruled out**
- Confidence thresholds respected
- Required discriminators identified and evaluated

✅ **Clear reasoning**
- Each completed differential explains why competitors were ruled out
- "UIP confirmed: NSIP ruled out (no subpleural_sparing), HP ruled out (no air_trapping)"

✅ **Test cases**
```
Case 1: UIP vs NSIP vs HP differential
  ✓ Must ask subpleural_sparing (discriminates UIP vs NSIP)
  ✓ Must ask air_trapping (discriminates UIP vs HP)
  ✓ Cannot complete until both are evaluated

Case 2: OP vs UIP differential
  ✓ Must ask honeycombing (discriminates)
  ✓ Cannot complete until asked

Case 3: Single diagnosis (UIP only)
  ✓ No competing diagnosis to rule out
  ✓ Can complete with primary characterization
```

---

## Data Structures

### DifferentialCompleteness

```python
@dataclass
class DifferentialCompleteness:
    differential: List[DifferentialHypothesis]
    required_discriminators: Dict[str, List[str]]
    evaluated_discriminators: Set[str]
    
    def is_differential_complete(self) -> bool:
        """All required discriminators evaluated?"""
    
    def get_unevaluated_discriminators(self) -> Dict[str, List[str]]:
        """What's still missing?"""
```

---

## Risks & Mitigation

| Risk | Mitigation |
|------|-----------|
| Too many questions if many competitors | Only require if confidence > threshold |
| Over-testing weak competitors | Adjust threshold (e.g., 5%) |
| Discriminator mapping incomplete | Build incrementally, validate clinically |
| Performance impact | Cache discriminator mappings |

---

## Backward Compatibility

- **Additive feature** - doesn't change existing question selection
- **New completion rule** - stricter than before (good)
- **API unchanged** - same question/answer format
- **Can be phased in** - start with high-confidence pairs

---

**Status:** Ready for implementation starting with Phase 1

**Critical Principle:** "Don't confirm the leader - rule out the competitors"
