# Question Engine Refactor - Unified Diagnostic Reasoning Architecture

**Date:** 2026-06-22  
**Status:** ARCHITECTURAL PLAN (NOT IMPLEMENTED)  
**Scope:** Complete refactor of question selection logic

---

## Problem Statement

Current architecture uses **related-finding traversal** (TIER 3b) as fallback:
```
pattern → related_findings → score by position/relation_count → ask
```

This creates **checklist behavior**: questions are asked because they're "related" to current patterns, NOT because they discriminate the current differential.

### Current Flow (WRONG)

```
TIER 1: Location
  ↓
TIER 2: Characteristics
  ↓
TIER 3a: Discriminating (if differential)
  ↓
TIER 3b: RELATED FINDINGS ❌
         └─ NO filter on differential value
         └─ NO explanation of diagnostic purpose
         └─ Causes centrilobular_nodules to be asked even when HP=0.03
```

### Problem Example

```
Case: honeycombing + traction + reticulation + architectural_distortion + basal_predominance
Differential: UIP=0.85, NSIP=0.12, HP=0.03

Current behavior:
1. ground_glass → related_findings → returns [centrilobular_nodules, consolidation, ...]
2. All are scored (even though HP=0.03)
3. centrilobular_nodules asked (wastes time on <1% diagnosis)

Correct behavior:
1. Identify which features discriminate UIP (0.85) vs NSIP (0.12)
2. Ask those ONLY (basal_predominance, subpleural_sparing, etc.)
3. Ignore centrilobular_nodules (helps HP, which is marginal)
```

---

## New Unified Architecture

### Single Principle: Diagnostic Value Ranking

**All questions MUST satisfy:**
1. **Have a defined role** (location, characteristic, discriminating, safety_check)
2. **Explain diagnostic purpose** (which diagnoses they discriminate)
3. **Have non-zero diagnostic value** for current differential

**Forbidden:**
- Asking because "it's related to current pattern"
- Asking without explanation of diagnostic purpose
- Asking when feature doesn't discriminate current hypotheses

### New Question Selection Flow

```
select_next_question()
  │
  ├─ STAGE 1: Ensure location_context complete
  │   └─ If missing: return location question
  │
  ├─ STAGE 2: Ensure characteristics complete
  │   └─ If incomplete: return characteristic question
  │
  ├─ STAGE 3: Get current differential
  │   └─ Call DifferentialEngine.generate_differential_with_confidence()
  │
  └─ STAGE 4: Rank ALL unknown features by diagnostic value
      ├─ For each unknown feature in [all_possible_features - current_findings]:
      │   ├─ If DV_for_current_differential > 0:
      │   │   └─ Add to candidate_questions
      │   └─ Else:
      │       └─ Skip (not discriminating)
      │
      ├─ Add safety_checks if required
      │   └─ E.g., cavitation (pathognomonic for infection)
      │
      └─ Return top candidate by DV
```

### Key Changes

#### 1. ELIMINATE _get_unknown_related_findings()

**Current (line 352-418):**
```python
def _get_unknown_related_findings():
    """Get all related findings for current patterns (NO differential filtering)"""
```

**Replace with:** Direct calculation from all_possible_features

#### 2. REPLACE _score_findings() with _rank_by_diagnostic_value()

**Current (line 420-448):**
```python
def _score_findings(unknown_findings):
    """Score by pattern relationships, position in related_findings"""
    # Scores by: relation_count, position_weight, clinical_heuristics
    # Returns ALL findings (no filtering)
```

**New (single source of truth):**
```python
def _rank_by_diagnostic_value(
    current_differential: List[Dict],
    current_findings: Set[str],
    location_context: LocationContext
) -> List[Tuple[str, float, str]]:
    """
    Rank ALL unknown features by diagnostic value for current differential.
    
    For each unknown feature:
        dv = calculate_diagnostic_value(
            feature,
            current_differential,
            current_findings,
            location_context
        )
    
    Filter: Only return features where dv > 0
    Sort: By diagnostic_value descending
    
    Returns: [(feature, dv, diagnostic_reason), ...]
    
    Example output:
    [
        ('subpleural_sparing', 15.2, 'Distinguishes UIP (P=0.85) from HP (P=0.03)'),
        ('air_trapping', 14.8, 'Distinguishes UIP (P=0.85) from HP (P=0.03)'),
        ('basal_predominance', 12.1, 'Distinguishes UIP (P=0.85) from NSIP (P=0.12)')
    ]
    
    NOT returned (DV=0):
    - centrilobular_nodules (helps HP, but P=0.03)
    - pleural_effusion (marginal for all)
    - pleural_thickening (not discriminating)
    """
```

#### 3. NEW: DiagnosticValueCalculator

**Calculate DV using actual probabilities:**
```python
def calculate_diagnostic_value(
    feature: str,
    current_differential: List[DifferentialHypothesis],
    current_findings: Set[str],
    location_context: LocationContext
) -> float:
    """
    DV = Σ over all hypothesis pairs (h1, h2) where P(h1), P(h2) > threshold:
        | P(feature | h1) - P(feature | h2) | × | P(h1) - P(h2) |
    
    Algorithm:
    1. For each pair of hypotheses with meaningful confidence:
    2. Get likelihood of feature for each hypothesis
    3. Calculate absolute difference (how much it discriminates)
    4. Weight by confidence difference (how important is this distinction)
    5. Sum across all relevant pairs
    
    Returns:
    - 0-20 scale (0 = not discriminating, 20+ = pathognomonic)
    - 0 if feature doesn't discriminate current differential
    """
```

#### 4. Replace _calculate_discriminating_value()

**Current (line 470-521):**
```python
def _calculate_discriminating_value(finding_id, current_findings):
    """Heuristics: relation_count, position, clinical_heuristics"""
    # Returns score based on pattern relationships, NOT differential
```

**Replace with:** DiagnosticValueCalculator using actual probabilities

#### 5. Update _generate_reason()

**Must explain diagnostic purpose:**
```python
def _generate_reason(
    feature: str,
    current_differential: List[DifferentialHypothesis],
    diagnostic_value: float
) -> str:
    """
    Generate reason explaining diagnostic purpose.
    
    Examples:
    'Distinguishes UIP (P=0.85) from HP (P=0.03)' ✓
    'Distinguishes UIP (P=0.85) from NSIP (P=0.12)' ✓
    'Helps confirm fibrotic ILD pattern' ✓ (safety_check)
    
    NOT:
    'directly relates to ground_glass' ❌
    'appears in related_findings list' ❌
    """
```

---

## Implementation Strategy

### Phase 1: Data Preparation
1. [ ] Populate DiagnosticFeatureMap with P(feature | diagnosis) values
2. [ ] Define DV thresholds (when to ask, when to skip)
3. [ ] Define all_possible_features set for ranking

### Phase 2: Core Refactor

#### Step 1: Create DiagnosticValueCalculator
- NEW file: `src/core/diagnostic_value_calculator.py`
- Implements probability-based DV calculation
- Uses DiagnosticFeatureMap likelihoods

#### Step 2: Refactor select_next_question()

**BEFORE (line 164-225):**
```python
# TIER 3a: Discriminating
if differential:
    q = _select_discriminating_question()
    if q: return q

# TIER 3b: Related findings (WRONG)
unknown = _get_unknown_related_findings()
scored = _score_findings(unknown)
if scored:
    return top_scored_question
```

**AFTER (UNIFIED):**
```python
# STAGE 4: Rank all unknown features by DV
current_differential = self.differential_engine.generate_differential_with_confidence(...)

ranked_questions = self._rank_by_diagnostic_value(
    current_differential,
    current_findings,
    location_state.location_context
)

if ranked_questions:
    feature, dv, reason = ranked_questions[0]
    return {
        "question": f"Is {self._humanize_feature(feature)} present?",
        "target_feature": feature,
        "type": "discriminating",
        "reason": reason,
        "diagnostic_value": dv,
        "priority": self._priority_from_dv(dv),
        "allowed_answers": self._get_allowed_answers(feature)
    }
```

#### Step 3: Remove TIER 3b Code
- [ ] Remove `_get_unknown_related_findings()` (line 352-418)
- [ ] Remove `_score_findings()` (line 420-448)
- [ ] Remove `_calculate_discriminating_value()` (line 470-521)
- [ ] Remove `_get_position_weight()` (line 450-468)
- [ ] Simplify `_generate_reason()` (line 523-562)

### Phase 3: Integration

1. [ ] Integrate DiagnosticValueCalculator
2. [ ] Update DifferentialEngine to return confidence scores
3. [ ] Populate P(feature | diagnosis) in DiagnosticFeatureMap
4. [ ] Add safety_check logic for critical findings
5. [ ] Test question reasons for diagnostic explanations

### Phase 4: Testing
- [ ] Unit tests for diagnostic_value calculation
- [ ] Integration tests for new selection flow
- [ ] Validation that no related-findings fallback exists
- [ ] All 120 tests passing

---

## Data Structures

### DifferentialHypothesis (updated)
```python
@dataclass
class DifferentialHypothesis:
    diagnosis: str
    confidence: float  # 0-1, posterior probability
    supporting_findings: List[str]
    conflicting_findings: List[str]
```

### Question (enhanced)
```python
{
    "question": "Is subpleural_sparing present?",
    "target_feature": "subpleural_sparing",
    "type": "discriminating",  # location | characteristic | discriminating | safety_check
    "role": "discriminating",
    "diagnostic_value": 15.2,  # Quantified diagnostic importance
    "reason": "Distinguishes UIP (P=0.85) from HP (P=0.03)",
    "priority": "critical",  # Derived from DV
    "allowed_answers": [...]
}
```

---

## Success Criteria

✅ **No "related findings" fallback** - All questions explain diagnostic purpose  
✅ **DV-based ranking** - Questions selected purely by diagnostic value  
✅ **Never ask irrelevant features** - centrilobular_nodules not asked when HP=0.03  
✅ **Explain WHY** - Every question reason shows which diagnoses it discriminates  
✅ **Clear role** - Every question has defined role (discriminating/characteristic/etc.)  
✅ **All 120 tests passing**  

---

## Example: Validation

**BEFORE:**
```
Differential: UIP=0.85, NSIP=0.12, HP=0.03
Current findings: {honeycombing, traction, reticulation, architectural_distortion, basal_predominance}

Questions asked (wrong priorities):
1. centrilobular_nodules (DV ~0, wastes time on HP)
2. pleural_effusion (DV ~0, marginal)
3. consolidation (DV ~2, low priority)
```

**AFTER:**
```
Differential: UIP=0.85, NSIP=0.12, HP=0.03
Current findings: {honeycombing, traction, reticulation, architectural_distortion, basal_predominance}

Questions asked (correct priorities):
1. subpleural_sparing (DV=15.2, distinguishes UIP vs HP)
2. air_trapping (DV=14.8, distinguishes UIP vs HP)
3. pleural_effusion (NOT asked, DV=0 for current differential)
4. centrilobular_nodules (NOT asked, DV≈0 when HP marginal)
```

---

## Risk Mitigation

| Risk | Mitigation |
|------|-----------|
| Breaking existing tests | Comprehensive unit tests before refactor |
| Incorrect DV calculations | Validate against clinical literature |
| Missing safety_checks | Define critical findings that must be checked |
| Performance impact | Cache DV calculations, limit to top-N features |

---

## Backward Compatibility

- **API unchanged** - Same request/response format
- **Location layer compatible** - Already integrated
- **DifferentialEngine compatible** - Just adds confidence scores
- **Additive change** - No deletion of core functionality, only reorganization

---

**Status:** READY FOR PHASE 1 - Data Preparation

**Next Step:** Populate DiagnosticFeatureMap with P(feature | diagnosis) values
