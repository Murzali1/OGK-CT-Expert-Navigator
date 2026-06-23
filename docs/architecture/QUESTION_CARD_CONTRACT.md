# Question Card Contract: Question Engine ↔ API ↔ Frontend

**Version:** 1.0  
**Date:** 2026-06-21  
**Status:** Active  

---

## Executive Summary

This document defines the architectural contract for diagnostic question-and-answer flow between backend (Question Engine + API) and frontend (UI layer).

**Core Principle:** Frontend has no medical logic. All diagnostic knowledge lives in the backend Knowledge Base.

---

## Architectural Constraints

### 1. Frontend Must NOT Contain Medical Logic
❌ **Prohibited:**
```javascript
if (target_feature === 'traction_bronchiectasis') {
  answers = [{label: "Нет"}, {label: "Есть"}, {label: "Лёгкие"}];
}
if (target_feature === 'honeycombing') {
  answers = [{label: "Нет"}, {label: "Есть"}, {label: "Limited"}];
}
```

✅ **Required:**
Frontend receives answer options from API and renders them as-is, without interpretation.

---

### 2. Frontend Must NOT Decide Answer Variants
❌ **Prohibited:**
```javascript
// Universal YES/NO/SKIP if API doesn't provide answers
const fallback_answers = [
  {label: "Нет", value: "no"},
  {label: "Есть", value: "yes"},
  {label: "Сомневаюсь", value: "uncertain"}
];
```

✅ **Required:**
Use fallback ONLY if API response lacks `allowed_answers`. Fallback is a safety net, not a design choice.

---

### 3. Frontend Must NOT Know Characteristic Labels
❌ **Prohibited:**
```javascript
// Frontend hardcodes severity levels
const severity_map = {
  'traction_bronchiectasis': ['Лёгкие', 'Умеренные', 'Выраженные'],
  'honeycombing': ['Limited', 'Typical', 'Advanced']
};
```

✅ **Required:**
All labels come from API in `allowed_answers[].label`.

---

### 4. All Answer Options Come From Knowledge Base
**Flow:**
```
Pattern JSON (report_phrases + characteristic_labels)
    ↓
Question Engine (_get_allowed_answers)
    ↓
API (/analyze response)
    ↓
Frontend (render only)
```

No shortcuts. No guessing.

---

### 5. Frontend Only Displays Question Card
**Responsibility:**
- Render question text
- Render answer buttons
- Handle click events
- Send selected answer back to API
- Update UI state

**NOT responsibility:**
- Validate answer
- Interpret medical meaning
- Branch logic based on answer
- Store diagnostic state

---

### 6. "Сомневаюсь" (Uncertain) is Mandatory
For all diagnostically significant questions, uncertain answer MUST be present in `allowed_answers`.

**Rationale:** Radiologists should not be forced to choose between positive/negative when they're genuinely uncertain.

---

### 7. Answer Must Be Structured Data
❌ **Prohibited:**
```
User input: arbitrary text string "possibly mild traction"
```

✅ **Required:**
```json
{
  "label": "Лёгкие",
  "value": "traction_bronchiectasis_mild",
  "type": "characteristic"
}
```

Answer value is an ID that backend can process deterministically.

---

## API Contract

### Request
```json
POST /analyze
{
  "findings": [
    "reticulation",
    "traction_bronchiectasis_moderate",
    "uncertain_honeycombing"
  ]
}
```

### Response: Next Question Card

```json
{
  "next_question": {
    "question": "Is сотовое лёгкое present?",
    "target_feature": "honeycombing",
    "reason": "сотовое лёгкое directly relates to ретикулярные изменения and тракционные бронхоэктазы",
    "priority": "high",
    "answer_mode": "severity",
    "allowed_answers": [
      {
        "label": "Нет",
        "value": "no_honeycombing",
        "type": "negative",
        "adds_findings": [],
        "adds_characteristics": [],
        "excludes_findings": ["honeycombing_limited", "honeycombing_typical", "honeycombing_advanced"]
      },
      {
        "label": "Есть",
        "value": "honeycombing",
        "type": "positive",
        "adds_findings": ["honeycombing"],
        "adds_characteristics": [],
        "excludes_findings": ["no_honeycombing"]
      },
      {
        "label": "Limited",
        "value": "honeycombing_limited",
        "type": "characteristic",
        "adds_findings": ["honeycombing_limited"],
        "adds_characteristics": ["severity"],
        "excludes_findings": ["no_honeycombing", "honeycombing_typical", "honeycombing_advanced"]
      },
      {
        "label": "Typical",
        "value": "honeycombing_typical",
        "type": "characteristic",
        "adds_findings": ["honeycombing_typical"],
        "adds_characteristics": ["severity"],
        "excludes_findings": ["no_honeycombing", "honeycombing_limited", "honeycombing_advanced"]
      },
      {
        "label": "Advanced",
        "value": "honeycombing_advanced",
        "type": "characteristic",
        "adds_findings": ["honeycombing_advanced"],
        "adds_characteristics": ["severity"],
        "excludes_findings": ["no_honeycombing", "honeycombing_limited", "honeycombing_typical"]
      },
      {
        "label": "Сомневаюсь",
        "value": "uncertain_honeycombing",
        "type": "uncertain",
        "adds_findings": ["uncertain_honeycombing"],
        "adds_characteristics": [],
        "excludes_findings": []
      }
    ]
  },
  "syndromes": [...],
  "differential": {...},
  "report": {...},
  "workflow_status": {...}
}
```

### Field Descriptions

#### `next_question` Object

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `question` | string | ✓ | Natural language question for radiologist |
| `target_feature` | string | ✓ | Pattern ID being asked about |
| `reason` | string | ✓ | Why this question matters clinically |
| `priority` | string | ✓ | `critical` \| `high` \| `medium` \| `low` |
| `answer_mode` | string | ✗ | Answer structure hint: `binary` \| `severity` \| `distribution` \| `pattern_choice` \| `custom` (informational only) |
| `allowed_answers` | array | ✓ | List of selectable answer options |

#### `allowed_answers[].AnswerOption` Object

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `label` | string | ✓ | Display text for button (e.g., "Есть", "Лёгкие", "Сомневаюсь") |
| `value` | string | ✓ | Identifier to add to findings when selected (e.g., "traction_bronchiectasis_mild") |
| `type` | string | ✓ | `positive` \| `negative` \| `characteristic` \| `uncertain` |
| `adds_findings` | string[] | ✗ | Findings to add when this answer is selected (implicit in value, but explicit here for frontend) |
| `adds_characteristics` | string[] | ✗ | Characteristic categories being specified (e.g., ["severity"]) |
| `excludes_findings` | string[] | ✗ | Findings to remove if conflicting (frontend can use for UX validation) |

---

## Frontend Behavior Contract

### Required Behavior

#### 1. Render Question Card
```javascript
// From API response: next_question
if (data.next_question && data.next_question.question) {
  display(data.next_question.question);
  display(`Focus: ${data.next_question.target_feature}`);
  display(`Reason: ${data.next_question.reason}`);
}
```

#### 2. Render Answer Buttons
```javascript
// From API response: allowed_answers
if (data.next_question.allowed_answers) {
  for (const answer of data.next_question.allowed_answers) {
    create_button(
      label: answer.label,
      value: answer.value,
      css_class: `answer-btn answer-btn-${answer.type}`
    );
  }
}
```

#### 3. Handle Answer Selection
```javascript
button.onclick = () => {
  // Step 1: Add answer value to findings
  selectedFindings.add(answer.value);
  
  // Step 2: Update UI to show selection
  updateSelectedList();
  
  // Step 3: Re-analyze with updated findings
  analyzeFindings();
};
```

#### 4. Send Structured Answer
```javascript
// Selected answer is a structured object, not arbitrary text
const user_answer = {
  label: "Лёгкие",
  value: "traction_bronchiectasis_mild",
  type: "characteristic"
};

// Send to API:
selectedFindings.add(user_answer.value);
POST /analyze { findings: Array.from(selectedFindings) }
```

### Prohibited Behavior

❌ **DO NOT interpret answer locally:**
```javascript
// WRONG:
if (answer.value === "traction_bronchiectasis_mild") {
  // Frontend decides what "mild" means
  display_severity_indicator("low");
}
```

❌ **DO NOT branch on target_feature:**
```javascript
// WRONG:
if (target_feature === "traction_bronchiectasis") {
  // Frontend has hardcoded logic for this feature
  show_severity_options();
}
```

❌ **DO NOT use fallback unless API fails:**
```javascript
// WRONG:
const answers = data.next_question.allowed_answers 
  || DEFAULT_ANSWERS; // Using defaults when API provides answers

// RIGHT:
const answers = data.next_question.allowed_answers || FALLBACK;
// Fallback only if API didn't provide allowed_answers
```

❌ **DO NOT assume answer types:**
```javascript
// WRONG:
const answers = [
  {label: "Нет", value: "no"},      // Frontend assumes this will be negative
  {label: "Есть", value: "yes"},    // Frontend assumes this will be positive
];

// RIGHT:
const answers = data.next_question.allowed_answers;
// API provides type field, use it
```

---

## Examples

### Example 1: Traction Bronchiectasis Question (Severity Mode)

**Backend Context:**
- Pattern: `traction_bronchiectasis`
- Knowledge Base has `report_phrases`: `{mild, moderate, severe}`
- Knowledge Base has `characteristic_labels`: `{mild: "Лёгкие", moderate: "Умеренные", severe: "Выраженные"}`

**API Response:**
```json
{
  "next_question": {
    "question": "Is тракционные бронхоэктазы present?",
    "target_feature": "traction_bronchiectasis",
    "reason": "тракционные бронхоэктазы directly relates to ретикулярные изменения",
    "priority": "high",
    "answer_mode": "severity",
    "allowed_answers": [
      {
        "label": "Нет",
        "value": "no_traction_bronchiectasis",
        "type": "negative"
      },
      {
        "label": "Есть",
        "value": "traction_bronchiectasis",
        "type": "positive"
      },
      {
        "label": "Лёгкие",
        "value": "traction_bronchiectasis_mild",
        "type": "characteristic"
      },
      {
        "label": "Умеренные",
        "value": "traction_bronchiectasis_moderate",
        "type": "characteristic"
      },
      {
        "label": "Выраженные",
        "value": "traction_bronchiectasis_severe",
        "type": "characteristic"
      },
      {
        "label": "Сомневаюсь",
        "value": "uncertain_traction_bronchiectasis",
        "type": "uncertain"
      }
    ]
  }
}
```

**Frontend Display:**
```
┌────────────────────────────────────────────┐
│ NEXT QUESTION                              │
├────────────────────────────────────────────┤
│ Q: Is тракционные бронхоэктазы present?   │
│ 🎯 Focus: traction_bronchiectasis         │
│ Priority: high                             │
│ Reason: directly relates to ретикулярные  │
│                                            │
│ [Нет] [Есть] [Лёгкие] [Умеренные]         │
│ [Выраженные] [Сомневаюсь]                 │
└────────────────────────────────────────────┘
```

**User Action:**
Clicks "Умеренные" → Frontend adds "traction_bronchiectasis_moderate" to findings → Calls /analyze again

---

### Example 2: Honeycombing Question (Limited/Typical/Advanced Mode)

**Backend Context:**
- Pattern: `honeycombing`
- Knowledge Base has `report_phrases`: `{limited, typical, advanced}`
- Knowledge Base has `characteristic_labels`: `{limited: "Limited", typical: "Typical", advanced: "Advanced"}`

**API Response:**
```json
{
  "next_question": {
    "question": "Is сотовое лёгкое present?",
    "target_feature": "honeycombing",
    "reason": "сотовое лёгкое is critical for UIP vs NSIP differentiation",
    "priority": "critical",
    "answer_mode": "severity",
    "allowed_answers": [
      {
        "label": "Нет",
        "value": "no_honeycombing",
        "type": "negative"
      },
      {
        "label": "Есть",
        "value": "honeycombing",
        "type": "positive"
      },
      {
        "label": "Limited",
        "value": "honeycombing_limited",
        "type": "characteristic"
      },
      {
        "label": "Typical",
        "value": "honeycombing_typical",
        "type": "characteristic"
      },
      {
        "label": "Advanced",
        "value": "honeycombing_advanced",
        "type": "characteristic"
      },
      {
        "label": "Сомневаюсь",
        "value": "uncertain_honeycombing",
        "type": "uncertain"
      }
    ]
  }
}
```

**Frontend Display:**
Similar to Example 1, but with different labels reflecting the pattern's specific characteristics.

---

### Example 3: Distribution Question (Custom Mode)

**Hypothetical Future Example:**

**API Response:**
```json
{
  "next_question": {
    "question": "What is the distribution pattern?",
    "target_feature": "distribution_pattern",
    "reason": "Distribution helps distinguish UIP from HP",
    "priority": "high",
    "answer_mode": "pattern_choice",
    "allowed_answers": [
      {
        "label": "Subpleural & Basilar",
        "value": "subpleural_basilar",
        "type": "characteristic"
      },
      {
        "label": "Diffuse",
        "value": "diffuse",
        "type": "characteristic"
      },
      {
        "label": "Peribronchovascular",
        "value": "peribronchovascular",
        "type": "characteristic"
      },
      {
        "label": "Сомневаюсь",
        "value": "uncertain_distribution",
        "type": "uncertain"
      }
    ]
  }
}
```

**Key Difference:**
- No "positive" or "negative" option (it's a choice between three options, not yes/no)
- All meaningful options are `type: characteristic`
- Uncertain is still available

---

### Example 4: Uncertain Answer Handling

**User Scenario:**
Radiologist is genuinely unsure if traction bronchiectasis is present.

**Frontend Action:**
```javascript
// User clicks "Сомневаюсь"
const answer = {
  label: "Сомневаюсь",
  value: "uncertain_traction_bronchiectasis",
  type: "uncertain"
};

selectedFindings.add("uncertain_traction_bronchiectasis");
analyzeFindings();
```

**Backend Processing:**
- `uncertain_traction_bronchiectasis` is a valid finding ID
- Syndrome/Differential engines handle uncertainty differently than positive/negative
- Next question is generated considering this uncertainty
- Workflow continues with partial information (more realistic scenario)

---

## Knowledge Base Requirements

### Pattern JSON Structure

Each pattern must include:

```json
{
  "id": "finding_id",
  "name": "English Name",
  "russian_name": "Русское название",
  
  "report_phrases": {
    "key1": "Description for key1",
    "key2": "Description for key2",
    "key3": "Description for key3"
  },
  
  "characteristic_labels": {
    "key1": "Label 1",
    "key2": "Label 2",
    "key3": "Label 3"
  },
  
  "supports": ["diagnosis1", "diagnosis2"],
  "related_findings": ["related1", "related2"],
  "negative_findings": ["no_finding"]
}
```

### Constraints

1. **report_phrases keys must be mapped in characteristic_labels**
   - If `report_phrases` has keys: `[mild, moderate, severe]`
   - Then `characteristic_labels` must map all three

2. **At least negative_findings should exist**
   - Used to generate "Нет" answer

3. **Label values must be human-readable**
   - Not IDs
   - Suitable for display on UI button
   - Localized (Russian for current deployment)

---

## Question Engine Requirements

### select_next_question() Must Return

```python
{
    "question": str,              # Human-readable question
    "target_feature": str,        # Pattern ID
    "reason": str,                # Why this question matters
    "priority": str,              # critical | high | medium | low
    "allowed_answers": [          # ← REQUIRED (never omit)
        {
            "label": str,
            "value": str,
            "type": str
        },
        ...
    ]
}
```

### Fallback Answers (if pattern not found)

```python
[
    {"label": "Нет", "value": "no_{feature}", "type": "negative"},
    {"label": "Есть", "value": "{feature}", "type": "positive"},
    {"label": "Сомневаюсь", "value": "uncertain_{feature}", "type": "uncertain"}
]
```

---

## Testing Checklist

### Question Engine Tests
- ✓ `allowed_answers` is always present in response
- ✓ `allowed_answers` is non-empty list
- ✓ Each answer has `label`, `value`, `type`
- ✓ Answer types are valid: `positive`, `negative`, `characteristic`, `uncertain`
- ✓ Characteristic answers match pattern's `report_phrases` keys
- ✓ Labels match pattern's `characteristic_labels` mappings
- ✓ Uncertain answer is present for significant questions

### API Tests
- ✓ `/analyze` response includes `next_question.allowed_answers`
- ✓ `allowed_answers` is valid JSON list
- ✓ All fields properly serialized (no None values where not allowed)
- ✓ Response validates against Pydantic models

### Frontend Tests
- ✓ No hardcoded answer variants in `app.js`
- ✓ No medical logic in `displayResults()` function
- ✓ Answer buttons created from API `allowed_answers` (not local data)
- ✓ No branching on `target_feature` value
- ✓ Selected answer value sent back to API correctly
- ✓ Fallback only used when API response lacks `allowed_answers`

### Integration Tests
- ✓ E2E workflow: select finding → get question → click answer → next question appears
- ✓ Answer values are added to findings correctly
- ✓ Multiple questions answered sequentially
- ✓ Uncertain answers handled correctly

---

## Violation Penalties

### If Frontend Contains Medical Logic:
- **Maintenance Burden:** Adding new finding requires frontend code change
- **Consistency Risk:** Frontend answers may diverge from backend Knowledge Base
- **Testing Complexity:** Each feature needs frontend-specific tests
- **Scalability Issue:** Difficult to add new answer modes without code refactor

### If Fallback Used Inappropriately:
- **Silent Failures:** Frontend silently ignores API answer options
- **Unexpected Behavior:** Radiologist sees different answers than backend intended
- **Bugs Hard to Debug:** Behavior depends on whether API responds, not on logic

### If Answer is Not Structured:
- **Backend Cannot Process:** Raw text doesn't map to diagnostic rules
- **Ambiguity:** "mild" vs "Mild" vs "мягкий" all treated differently
- **Internationalization Impossible:** Hardcoded text in multiple languages

---

## Future Extensibility

### Answer Modes (informational field)
Current implementation: `binary` (all questions follow this)

Future modes (for consideration):
- `severity`: Yes/No + severity levels
- `distribution`: Choose one from multiple patterns
- `range`: Slider or percentage
- `multi_select`: Multiple selection possible
- `free_form`: Constrained text input (with enum values)

**Implementation Note:** `answer_mode` is provided for frontend reference but does NOT change frontend behavior. Frontend behavior is always: render the buttons from `allowed_answers` as provided.

---

## Version History

| Version | Date | Changes |
|---------|------|---------|
| 1.0 | 2026-06-21 | Initial contract definition after KB-driven architecture refactor |

---

## References

- [[KB_DRIVEN_ANSWER_OPTIONS]](../../memory/architecture_kb_driven_answers.md) — Architecture implementation notes
- [Question Engine](../../../src/core/question_engine.py) — Implementation
- [API Response Models](../../../src/api/main.py) — Pydantic models
- [Frontend Question Card](../../../frontend/app.js) — displayResults() and attachAnswerButtonListeners()
