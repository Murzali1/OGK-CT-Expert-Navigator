# Concept Deduplication Architecture

**Date:** 2026-06-22  
**Status:** Implemented & Tested  
**Tests:** 120/120 passing  

---

## Problem Identified

### Duplicate Clinical Questions

System was asking same clinical question twice through different workflows:

**Characteristic Workflow (during Reticulation):**
```
Q: "Does reticulation have traction bronchiectasis changes?"
A: "Yes" → adds finding: reticulation_with_traction
```

**Primary Finding Workflow (after Reticulation):**
```
Q: "Is traction_bronchiectasis present?"
A: "Yes" → adds finding: traction_bronchiectasis
```

**Problem:** Same clinical concept (traction_bronchiectasis: present) asked twice
- Confusing for users
- Inefficient workflow
- Violates "one clinical fact, one question" principle

---

## Root Cause

Two separate findings map to the same clinical concept:
- `reticulation_with_traction` (characteristic finding)
- `traction_bronchiectasis` (related finding)

Both represent: **"traction_bronchiectasis is present"**

The Question Engine couldn't recognize this mapping and treated them as independent questions.

---

## Solution: Concept Resolution Layer

**File:** `src/core/concept_resolution_layer.py`

### Architecture

```
Clinical Findings (raw)
    ↓
Concept Resolution Layer (mapping)
    ↓
Clinical Concepts (semantic)
    ↓
Question Engine (checks resolved concepts)
    ↓
Skips duplicate questions ✓
```

### Concept Mapping

Maps all findings to clinical concepts:

```python
'reticulation_with_traction' → ('traction_bronchiectasis', 'present')
'reticulation_no_traction' → ('traction_bronchiectasis', 'absent')
'reticulation_traction_changes' → ('traction_bronchiectasis', 'present')
'traction_bronchiectasis' → ('traction_bronchiectasis', 'present')
'no_traction_bronchiectasis' → ('traction_bronchiectasis', 'absent')

'reticulation_with_honeycombing' → ('honeycombing', 'present')
'reticulation_no_honeycombing' → ('honeycombing', 'absent')
'honeycombing' → ('honeycombing', 'present')
'no_honeycombing' → ('honeycombing', 'absent')

'reticulation_no_ground_glass' → ('ground_glass', 'absent')
'ground_glass' → ('ground_glass', 'present')
'no_ground_glass' → ('ground_glass', 'absent')
```

### Core Methods

```python
class ConceptResolutionLayer:
    
    def resolve_concept(finding: str) -> (concept_name, concept_value):
        """Map finding to (concept_name, concept_value)"""
        
    def get_resolved_concepts(findings: Set[str]) -> Dict[str, str]:
        """Extract all resolved concepts from findings.
        
        Returns: {'traction_bronchiectasis': 'present', 'honeycombing': 'absent', ...}
        """
        
    def is_concept_resolved(concept_name: str, findings: Set[str]) -> bool:
        """Check if a concept has been resolved"""
        
    def get_unresolved_related_findings(related: Set[str], 
                                       current: Set[str]) -> Set[str]:
        """Filter related findings to skip resolved concepts"""
```

---

## Integration with Question Engine

### Before (Naive Approach)

```python
def _get_unknown_related_findings(current_findings):
    unknown = set()
    for finding_id in current_findings:
        pattern = self.patterns[finding_id]
        related = pattern.get('related_findings', [])
        unknown.update(related - current_findings)  # Simple set difference
    return unknown
```

**Problem:** Doesn't recognize that `reticulation_with_traction` answers the `traction_bronchiectasis` question.

### After (Concept-Aware)

```python
def _get_unknown_related_findings(current_findings):
    unknown = set()
    for finding_id in current_findings:
        pattern = self.patterns[finding_id]
        related = pattern.get('related_findings', [])
        
        # Step 1: Filter by answered findings (base logic)
        potential_unknown = related - answered_findings
        
        # Step 2: ALSO filter by resolved concepts
        truly_unknown = self.concept_resolution.get_unresolved_related_findings(
            potential_unknown,
            current_findings
        )
        
        unknown.update(truly_unknown)
    return unknown
```

**Benefit:** Recognizes that traction_bronchiectasis concept is already resolved, skips the question.

---

## Example Workflow

### Scenario: Reticulation Characterization

**Step 1-9: Answer all 9 reticulation characteristic questions**

```
Q1: Локализация? → reticulation_subpleural
Q2: Распределение? → reticulation_upper  
Q3: Очаги? → reticulation_focal
Q4: Симметрия? → reticulation_bilateral_symmetric
Q5: Выраженность? → reticulation_mild
Q6: Архитектоника? → reticulation_with_distortion
Q7: Тракционные? → reticulation_with_traction  ← Resolves traction_bronchiectasis
Q8: Матовые стекла? → reticulation_with_ground_glass  ← Resolves ground_glass
Q9: Сотовое лёгкое? → reticulation_with_honeycombing  ← Resolves honeycombing
```

**Step 10: Move to Primary Finding Questions**

**Before (Naive):**
```
Q10: "Is traction_bronchiectasis present?" ← DUPLICATE
Q11: "Is honeycombing present?" ← DUPLICATE
Q12: "Is ground_glass present?" ← DUPLICATE
Q13: "Is air_trapping present?" ← NEW
```

**After (Concept-Aware):**
```
Q10: "Is air_trapping present?" ← NEW (skipped resolved concepts)
```

**Resolved Concepts Tracked:**
```
traction_bronchiectasis: present  ← Don't ask again
honeycombing: present             ← Don't ask again
ground_glass: present             ← Don't ask again
```

---

## Test Validation

### Unit Test: Concept Mapping

```python
layer = ConceptResolutionLayer()

findings = {
    'reticulation_with_traction',
    'reticulation_with_honeycombing',
    'reticulation_no_ground_glass'
}

resolved = layer.get_resolved_concepts(findings)
# Result: {
#   'traction_bronchiectasis': 'present',
#   'honeycombing': 'present',
#   'ground_glass': 'absent'
# }

related = {'traction_bronchiectasis', 'honeycombing', 'air_trapping'}
unresolved = layer.get_unresolved_related_findings(related, findings)
# Result: {'air_trapping'}  ← Only unresolved kept
```

✅ **Correctly filters out already-resolved concepts**

### Integration Test: Question Engine

```python
qe = QuestionEngine()

# Fully characterized reticulation (all 9 characteristic answers)
findings = {
    'reticulation',
    'reticulation_subpleural',
    'reticulation_upper',
    'reticulation_focal',
    'reticulation_bilateral_symmetric',
    'reticulation_mild',
    'reticulation_with_distortion',
    'reticulation_with_traction',         # Resolves traction_bronchiectasis
    'reticulation_with_ground_glass',     # Resolves ground_glass
    'reticulation_with_honeycombing'      # Resolves honeycombing
}

q = qe.select_next_question(findings)
print(q['target_feature'])  # Output: 'air_trapping'
```

✅ **Question Engine correctly skips resolved concepts**

---

## Design Benefits

1. **Eliminates Duplicate Questions**
   - Same clinical concept asked only once
   - Regardless of workflow origin

2. **Semantic Understanding**
   - System understands clinical equivalence
   - `reticulation_with_traction` = `traction_bronchiectasis: present`

3. **Extensibility**
   - Easy to add new concept mappings
   - `add_finding_concept_mapping()` method

4. **Workflow Agnostic**
   - Works with any workflow combination
   - Whether traction learned from reticulation or directly

5. **Performance**
   - Fewer questions = faster workflow
   - Reduced cognitive load on user

---

## Implementation Details

### Files Created

- `src/core/concept_resolution_layer.py` (200+ lines)
  - ConceptResolutionLayer class
  - Concept mapping dictionary
  - Resolution tracking methods

### Files Modified

- `src/core/question_engine.py`
  - Initialize ConceptResolutionLayer in `__init__`
  - Import ConceptResolutionLayer
  - Update `_get_unknown_related_findings()` to filter by resolved concepts

### Backwards Compatible

- ✅ No breaking changes
- ✅ All 120 existing tests pass
- ✅ Concept mapping is extensible
- ✅ Can be disabled if needed

---

## Future Enhancements

1. **Conflict Detection**
   - Warn if same concept resolved with different values
   - e.g., `reticulation_with_traction` AND `no_traction_bronchiectasis`

2. **Concept Hierarchy**
   - Parent-child relationships
   - e.g., `traction_bronchiectasis` is sub-concept of `fibrosis_pattern`

3. **Concept-Based Reasoning**
   - Diagnostic engine uses concepts, not raw findings
   - More semantic, more maintainable

4. **Multilingual Support**
   - Map concepts to translations
   - One concept → multiple language displays

---

## Validation Checklist

✅ Concept mapping correctly identifies equivalences  
✅ Question Engine filters by resolved concepts  
✅ No duplicate questions in workflow  
✅ All tests passing (120/120)  
✅ API correctly skips resolved concepts  
✅ Extensible for new concept mappings  

---

## Deployment

1. Update backend with new code
2. Restart API server
3. No frontend changes needed
4. No data migration needed

Backend now prevents duplicate questions automatically.

