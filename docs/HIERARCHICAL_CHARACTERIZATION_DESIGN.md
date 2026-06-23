# Hierarchical Pattern Characterization Design

**Date:** 2026-06-22  
**Version:** 1.0  
**Status:** Implementation Starting  

---

## Problem Statement

Current system workflow is **breadth-first**:
```
Find: reticulation
    ↓
Ask: about traction_bronchiectasis (related finding)
    ↓
Ask: about honeycombing (related finding)
    ↓
Ask: about air_trapping (related finding)
```

**Issue:** Primary pattern (reticulation) remains undercharacterized. A radiologist's report requires systematic characterization of EACH pattern before moving to related patterns.

---

## Solution: Hierarchical Characterization

**Depth-first approach:**
```
Find: reticulation
    ↓
Characterize reticulation:
  Q1: Localization? (subpleural, peribronchovascular, diffuse, central)
  Q2: Distribution? (upper, middle, lower, bilateral)
  Q3: Extent? (focal, multifocal, diffuse)
  Q4: Symmetry? (symmetric bilateral, asymmetric)
  Q5: Severity? (mild, moderate, severe)
  Q6: Architectural distortion? (yes/no)
  Q7: Traction changes? (yes/no)
  Q8: Ground glass association? (yes/no)
  Q9: Honeycombing association? (yes/no)
    ↓
[reticulation is now FULLY CHARACTERIZED]
    ↓
Characterize next pattern:
  Q10: Is traction_bronchiectasis present? (yes/no)
  Q11: If yes - type? (cylindrical, varicose, cystic)
  Q12: Localization? (subpleural, central, peribronchovascular)
  Q13: Extent? (focal, multifocal, diffuse)
```

---

## Architecture Changes Required

### 1. Pattern JSON Structure Extension

Each pattern now includes `characteristic_questions`:

```json
{
  "id": "reticulation",
  "name": "Reticulation",
  "russian_name": "Ретикуляция",
  
  "related_findings": [...],  // Still exists for reference
  "supports": [...],
  
  "characteristic_questions": [
    {
      "id": "reticulation_localization",
      "question": "What is the localization of reticulation?",
      "question_ru": "Какова локализация ретикуляции?",
      "type": "single_select",
      "priority": 1,
      "options": [
        {"value": "subpleural", "label_ru": "Субплевральная", "adds_finding": "reticulation_subpleural"},
        {"value": "peribronchovascular", "label_ru": "Перибронховаскулярная", "adds_finding": "reticulation_peribronchovascular"},
        {"value": "diffuse", "label_ru": "Диффузная", "adds_finding": "reticulation_diffuse"},
        {"value": "central", "label_ru": "Центральная", "adds_finding": "reticulation_central"}
      ]
    },
    {
      "id": "reticulation_distribution",
      "question": "Distribution pattern?",
      "question_ru": "Распределение ретикуляции?",
      "type": "single_select",
      "priority": 2,
      "options": [
        {"value": "upper", "label_ru": "Верхние отделы", "adds_finding": "reticulation_upper"},
        {"value": "middle", "label_ru": "Средние отделы", "adds_finding": "reticulation_middle"},
        {"value": "lower", "label_ru": "Нижние отделы", "adds_finding": "reticulation_lower"},
        {"value": "diffuse", "label_ru": "Диффузно", "adds_finding": "reticulation_diffuse_distribution"}
      ]
    },
    // ... more characteristic questions
  ]
}
```

### 2. Workflow State Tracking

Track characterization status per pattern:

```python
class PatternCharacterization:
    pattern_id: str
    presence_confirmed: bool  # Is the pattern present?
    characteristics: Dict[str, str]  # {question_id: answer_value}
    is_complete: bool  # All characteristics answered?
    
# Example:
{
  "reticulation": {
    "presence_confirmed": True,
    "characteristics": {
      "reticulation_localization": "subpleural",
      "reticulation_distribution": "lower",
      "reticulation_extent": "multifocal",
      // ... other characteristics
    },
    "is_complete": False  // Still more characteristics needed
  }
}
```

### 3. Question Engine Logic Change

**Old logic:**
```python
def select_next_question(current_findings):
    unknown_related = _get_unknown_related_findings(current_findings)
    scored = _score_findings(unknown_related, current_findings)
    target = highest_score(scored)
    return next_question_about(target)
```

**New logic:**
```python
def select_next_question(current_findings, pattern_state):
    # Step 1: Check if any pattern needs characterization
    incomplete_pattern = _get_incomplete_pattern(pattern_state)
    
    if incomplete_pattern:
        # First priority: Complete characterization of known pattern
        next_char_question = _get_next_characteristic_question(
            incomplete_pattern, 
            pattern_state
        )
        return next_characteristic_question(next_char_question)
    
    # Step 2: Only after all patterns are fully characterized,
    # ask about new/related patterns
    unknown_related = _get_unknown_related_findings(current_findings)
    scored = _score_findings(unknown_related, current_findings)
    target = highest_score(scored)
    return next_question_about(target)
```

---

## Implementation Steps

### Phase 1: Pattern JSON Enhancement

**Task:** Add `characteristic_questions` to all 18 pattern files

**For each pattern, define:**
1. Localization options (subpleural, peribronchovascular, diffuse, central, etc.)
2. Distribution options (upper/middle/lower, bilateral)
3. Extent options (focal, multifocal, diffuse)
4. Morphology-specific options (severity, type, etc.)
5. Association questions (relationship to other patterns)

**Example for reticulation:**
- 9 characteristic questions
- ~40 total options

### Phase 2: Question Engine Modification

**Files to change:**
- `src/core/question_engine.py`

**New methods needed:**
- `_load_characteristic_questions()` — Load from patterns
- `_is_pattern_complete()` — Check if pattern fully characterized
- `_get_incomplete_patterns()` — Find patterns needing more characteristics
- `_get_next_characteristic_question()` — Select next characteristic to ask
- `_score_characteristic_importance()` — Prioritize characteristic questions

**Logic change:**
```python
def select_next_question(self, current_findings, pattern_state=None):
    """Select next question with hierarchical characterization priority."""
    
    # Initialize pattern_state if needed
    if pattern_state is None:
        pattern_state = self._initialize_pattern_state(current_findings)
    
    # Priority 1: Complete incomplete patterns
    incomplete = self._get_incomplete_patterns(pattern_state)
    if incomplete:
        pattern = incomplete[0]  # Most critical first
        next_char = self._get_next_characteristic_question(
            pattern, 
            pattern_state[pattern]
        )
        return {
            "question": next_char["question_ru"],
            "target_feature": next_char["id"],
            "type": "characteristic",
            "parent_pattern": pattern,
            "allowed_answers": next_char["options"],
            "reason": f"Characterizing {pattern}",
            "priority": next_char.get("priority", "medium")
        }
    
    # Priority 2: Ask about new related patterns
    unknown_related = self._get_unknown_related_findings(current_findings)
    if unknown_related:
        scored = self._score_findings(unknown_related, current_findings)
        target, score, reason = scored[0]
        return self._get_allowed_answers(target)
    
    return {
        "question": "Diagnosis complete",
        "target_feature": None,
        "type": "complete"
    }
```

### Phase 3: Workflow State Management

**Files to change:**
- `src/core/workflow_engine.py`

**New tracking:**
```python
def execute_workflow(self, findings):
    # Initialize pattern characterization state
    pattern_state = self._initialize_pattern_state(findings)
    
    # Track which patterns need characterization
    # Update pattern_state as answers come in
    
    # Question Engine now receives pattern_state
    next_question = self.question_engine.select_next_question(
        findings, 
        pattern_state  # ← NEW
    )
    
    return {
        "next_question": next_question,
        "syndromes": detected_syndromes,
        "differential": differential_result,
        "report": report_result,
        "workflow_status": {
            ...
            "pattern_characterization": pattern_state,  # ← NEW
            "patterns_complete": [p for p, v in pattern_state.items() if v.is_complete]
        }
    }
```

### Phase 4: API Contract Update

**Response now includes:**
```json
{
  "next_question": {
    "question": "...",
    "target_feature": "...",
    "type": "characteristic|primary",  // NEW: what type of question
    "parent_pattern": "reticulation",  // NEW: which pattern is being characterized
    "priority": "high",
    "reason": "Completing characterization of reticulation",
    "allowed_answers": [...]
  },
  "workflow_status": {
    ...
    "pattern_characterization": {  // NEW: tracks characterization progress
      "reticulation": {
        "is_complete": false,
        "characteristics_answered": 3,
        "characteristics_total": 9
      },
      "traction_bronchiectasis": {
        "is_complete": false,
        "characteristics_answered": 0,
        "characteristics_total": 5
      }
    }
  }
}
```

---

## Data Flow Example: Reticulation Workflow

```
Step 1: User selects "reticulation"
  Input: findings = ["reticulation"]
  
Step 2: Question Engine
  - Recognizes: reticulation is a new pattern
  - Creates: pattern_state["reticulation"] = {is_complete: false, characteristics: {}}
  - Queries: characteristic_questions for reticulation
  - Selects: FIRST characteristic by priority (localization)
  
  Output: {
    question: "Какова локализация ретикуляции?",
    target_feature: "reticulation_localization",
    type: "characteristic",
    parent_pattern: "reticulation",
    allowed_answers: [
      {label: "Субплевральная", value: "subpleural"},
      {label: "Перибронховаскулярная", value: "peribronchovascular"},
      ...
    ]
  }

Step 3: User selects "Субплевральная"
  Input: answer = "subpleural"
  Updates: findings = ["reticulation", "reticulation_subpleural"]
  Updates: pattern_state["reticulation"]["characteristics"]["reticulation_localization"] = "subpleural"
  
Step 4: Question Engine
  - Checks: Is reticulation complete? NO
  - Gets: Next unanswered characteristic (distribution by priority)
  
  Output: {
    question: "Распределение ретикуляции?",
    target_feature: "reticulation_distribution",
    type: "characteristic",
    parent_pattern: "reticulation",
    allowed_answers: [...]
  }

... (repeat for all 9 characteristics of reticulation)

Step 13: User answers last characteristic of reticulation
  Updates: pattern_state["reticulation"]["is_complete"] = true
  
Step 14: Question Engine
  - Checks: Is reticulation complete? YES ✓
  - Checks: Any other incomplete patterns? NO
  - Gets: Unknown related findings (traction_bronchiectasis, honeycombing, etc.)
  - Selects: Most clinically important
  
  Output: {
    question: "Is traction_bronchiectasis present?",
    target_feature: "traction_bronchiectasis",
    type: "primary",  // Not a characteristic, a new pattern
    priority: "high",
    allowed_answers: [{Нет}, {Есть}, {Сомневаюсь}]
  }

Step 15: User selects "Есть" (yes, traction_bronchiectasis present)
  - Question Engine starts characterizing traction_bronchiectasis
  - Asks: type, localization, extent, etc.
  - Only after full characterization moves to next pattern
```

---

## Key Design Decisions

### 1. Characteristic Questions in Patterns

**Why in JSON?**
- Patterns already define medical knowledge (report_phrases, supports, etc.)
- Characteristics are part of pattern definition
- Keeps all pattern knowledge in one place
- Easy to extend without code changes

### 2. Priority Ordering

Each characteristic_question has `priority: N`:
- Priority 1: Most critical (localization, presence confirmation)
- Priority 2: Important attributes (severity, distribution)
- Priority 3: Secondary attributes (associations, morphology details)

### 3. Pattern State Tracking

Why track characterization in workflow?
- Need to know: "Is this pattern fully characterized?"
- Need to know: "What characteristics have been answered?"
- Allows resuming: If connection drops, can see progress
- Enables frontend: Can show "75% done with reticulation characterization"

### 4. Response Type Field

New `type` field in next_question:
- `type: "characteristic"` — Asking about attributes of known pattern
- `type: "primary"` — Asking if new pattern is present
- Helps frontend distinguish UI rendering
- Helps track workflow stage

---

## Implementation Order

1. **Day 1 - Pattern JSON Enhancement**
   - Add characteristic_questions to all 18 patterns
   - Define 5-10 characteristics per pattern
   - Set priorities

2. **Day 1 - Question Engine Changes**
   - Implement `_get_incomplete_patterns()`
   - Implement `_get_next_characteristic_question()`
   - Implement new select_next_question() logic

3. **Day 2 - Workflow State**
   - Add pattern_state tracking
   - Update execute_workflow()
   - Ensure state passes through to API

4. **Day 2 - Testing**
   - Test full characteristic workflow
   - Test transition from characteristics to related findings
   - Verify pattern completion tracking

---

## Backward Compatibility

**Not backward compatible:**
- API response structure changes (`type`, `parent_pattern` fields)
- Pattern JSON structure extends (but old fields remain)
- Workflow state object new

**Frontend impact:**
- Needs to render `type: "characteristic"` differently
- Can show progress toward pattern completion
- May need to adjust question card layout

---

## Testing Strategy

### Unit Tests
- `_get_incomplete_patterns()` returns correct patterns
- `_get_next_characteristic_question()` returns by priority
- Characteristic scoring works correctly

### Integration Tests
- Full workflow: reticulation → 9 characteristics → traction → 5 characteristics
- State tracking: pattern_state updates correctly
- Transition: After pattern complete, moves to related findings

### End-to-End Tests
- User selects pattern
- System asks all characteristics in order
- System transitions to related patterns
- Final report includes all characterizations

---

## Future Enhancements

1. **Multi-select characteristics**
   - Some questions may allow multiple answers
   - "Which lobes affected?" → can select multiple lobes

2. **Conditional characteristics**
   - "If traction_bronchiectasis present, ask about type"
   - Skip questions based on previous answers

3. **Confidence scoring**
   - Radiologist indicates uncertainty: "probably mild"
   - Affects diagnostic reasoning

4. **Export structured report**
   - Export findings with full characterization
   - Machine-readable diagnostic report

---

## Success Criteria

✅ After selecting a pattern, system asks 5-10 specific characteristics before moving to related patterns

✅ Each pattern is "fully characterized" before next pattern begins

✅ API tracks which patterns are complete

✅ Frontend can show characterization progress

✅ Final diagnostic summary includes full pattern attributes, not just presence/absence

✅ No regression in existing diagnostic accuracy
