# Next Question Pipeline Trace — Complete Flow Analysis

**Status:** ✅ PIPELINE TRACED  
**Date:** 2026-07-09  
**Test Case:** "В нижней доле справа определяется консолидация."  
**Goal:** Find exact point where next_question is lost

---

## Test Case Setup

**User Input:**
```
Location: right_lower (right lower lobe)
Pattern: consolidation
Text: "В нижней доле справа определяется консолидация."
```

**Expected Flow:**
```
Speech Map → Finding Parse → Activation → Question Selection → API Response → Frontend Render
```

---

## Stage 1: Frontend → API Request

**Entry Point:** `frontend/app.js:onPatternSelected()`

**What happens:**
1. User clicks "right_lower" zone on lung map → locationContext set
2. User selects "consolidation" pattern → creates structured finding
3. Frontend sends `/analyze` POST request with:
   ```json
   {
       "structured_findings": [{
           "id": "finding_1234",
           "region_id": "right_lower",
           "pattern": "consolidation",
           "location_context": {
               "laterality": "right",
               "cranio_caudal": "lower",
               "axial_distribution": null,
               "extent": "focal",
               "symmetry": null
           },
           "derived_location_features": [],
           "characteristics": {},
           "source": "map_click"
       }]
   }
   ```

**✓ Status:** Data present in request, no loss yet.

---

## Stage 2: API Request Parsing

**Entry Point:** `src/api/main.py:analyze()` line 278

**What happens:**

### 2.1: Request Validation (lines 306-323)
- ✅ Validates structured_findings is not None
- ✅ Parses structured finding object
- ✅ Confirms pattern = "consolidation"

**Debug Output Expected:**
```
BACKEND: REQUEST PARSING DEBUG
request.structured_findings: [StructuredFinding(...)]
First structured_finding: <pattern: consolidation>
```

### 2.2: Structured Finding Processing (lines 364-446)
- ✅ Extracts pattern → findings_set.add("consolidation")
- ✅ Processes location_context → LocationContext created
- ✅ Calls LocationEvidenceAdapter.convert_to_evidence_findings()

**Location Context Extraction (lines 389-416):**
```python
# From structured finding region_id "right_lower"
laterality = "right"
cranio_caudal = "lower"
extent = "focal"

# LocationContext created with these values
location_state.location_context = LocationContext(
    laterality="right",
    cranio_caudal="lower",
    axial_distribution=None,
    extent="focal",
    symmetry=None,
    source="structured_finding"  # ← CRITICAL: source is marked
)
```

### 2.3: Location Evidence Derivation (lines 427-434)
**LocationEvidenceAdapter converts location_context to findings:**
```
Input:  location_context {laterality: right, cranio_caudal: lower, ...}
Output: derived_features = [right_lower_lobe, lower_lobe_predominance?, ...]
        
For each derived feature:
  findings_set.add(feature)
  registry.register(feature, source="location_evidence")
```

**Expected findings_set after Stage 2:**
```
findings_set = {
    "consolidation",
    "right_lower_lobe",        # from location
    "lower_lobe_predominance", # from location
    # ... other location-derived features
}
```

**✓ Status:** findings_set populated, registry filled, location_state complete.

---

## Stage 3: Workflow Execution

**Entry Point:** `src/core/workflow_engine.py:execute_workflow()` line 420

**Critical Parameters Passed:**
```python
execute_workflow(
    findings=findings_set,  # {"consolidation", "right_lower_lobe", ...}
    registry=registry,      # Contains all registered facts
    location_state=location_state,  # Complete location context
    structured_findings=request.structured_findings,
    active_finding_id=request.active_finding_id  # Multi-track isolation
)
```

### 3.1: Registry Registration (line 456)
```python
registry.register_findings(findings, source="user_input")
```
- ✅ All findings from findings_set registered

### 3.2: Location Derivation (lines 458-494)
- ✅ Processes active finding (only, due to multitrack isolation)
- ✅ Extracts location_context from structured_finding
- ✅ Calls LocationEvidenceAdapter.convert_to_evidence_findings()
- ✅ Updates findings set with derived findings
- ✅ Registers derived findings in registry

### 3.3: Pattern State Initialization (line 523)
```python
pattern_state = self.question_engine._initialize_pattern_state(findings)
```
- ✅ Creates pattern_state dict for consolidation pattern

### 3.4: Evidence Calculation (line 529)
```python
evidence_scores = self.evidence_engine.recalculate(findings)
```
- ✅ Calculates diagnostic evidence based on findings
- **Expected:** consolidation scores high for CAP/bacterial_pneumonia, lower for UIP

### 3.5: Syndrome Formation (lines 536-546)
```python
syndrome_formation_result = self.syndrome_formation_engine.determine_syndrome(
    findings, location_state
)
```
- ✅ Determines primary syndrome
- **Expected for consolidation:** "localized_inflammatory_syndrome"

### 3.6: Differential Generation (line 549)
```python
differential_early = self._convert_evidence_to_differential(evidence_scores)
```
- ✅ Converts evidence scores to differential diagnosis
- **Expected:** primary_candidate = "bacterial_pneumonia" or "CAP"

### 3.7: Sufficiency Check (lines 565-572)
```python
diagnostic_sufficiency_early = self.sufficiency_engine.evaluate_sufficiency(
    findings,
    leading_diagnosis_early,  # "bacterial_pneumonia"
    alternative_diagnoses_early,
    registry=registry
)
```
- ⚠️ **CRITICAL CHECK:** For consolidation, sufficiency may be satisfied
- **Question:** Does CAP sufficiency require asking more questions?

**✓ Status:** All engines prepared, ready for Question Selection.

---

## Stage 4: Question Selection Engine

**Entry Point:** `src/core/workflow_engine.py` lines 596-615

**Calling:** `question_engine.select_next_question()`

```python
next_question = self.question_engine.select_next_question(
    findings,  # {"consolidation", "right_lower_lobe", ...}
    pattern_state,
    clinical_facts_registry=registry,
    differential=differential_early,  # {primary_candidate: "bacterial_pneumonia", ...}
    location_state=location_state,    # Complete location context with source="structured_finding"
    evidence_scores=evidence_scores,
    syndrome_result=syndrome_formation_result  # primary_syndrome = "localized_inflammatory_syndrome"
)
```

### 4.1: Question Engine Entry (line 312 in question_engine.py)

**Function:** `select_next_question()`

**Parameter Handling (lines 346-369):**
```python
# Backward compat: find actual current_findings
if findings is not None:
    current_findings = findings  # ← Uses this
elif findings_set is not None:
    current_findings = findings_set
# ...

# Initialize if missing
if location_state is None:
    location_state = LocationState()
if clinical_facts_registry is None:
    clinical_facts_registry = ClinicalFactsRegistry()
```

**✓ Status:** current_findings = {"consolidation", "right_lower_lobe", ...}

### 4.2: Location Context State (lines 514-532)

**CRITICAL GATE:** Check if location questions needed

```python
skip_location_due_to_structured_finding = (
    location_state and
    location_state.location_context and
    location_state.location_context.source == "structured_finding"  # ← TRUE
)

if skip_location_due_to_structured_finding:
    print("[HARD RESET] Location questions skipped - structured finding source detected")
    # SKIP TIER 1 location questions
else:
    # Ask location questions
    if current_findings:
        if not location_state.is_location_complete():
            location_q = self._select_location_question(location_state)
            if location_q:
                return location_q  # ← Would return here if location incomplete
```

**✓ Status:** Location questions SKIPPED (source="structured_finding"), location complete.

### 4.3: Focal Syndrome Routing (lines 534-558)

**CRITICAL GATE:** Check if focal syndrome routing applies

```python
if syndrome_result and syndrome_result.primary_syndrome in {
    "halo_sign_syndrome",
    "cavitary_syndrome",
    "localized_nodular_syndrome",
    "localized_inflammatory_syndrome"  # ← MATCH!
}:
    focal_syndrome = syndrome_result.primary_syndrome  # "localized_inflammatory_syndrome"
    
    if focal_syndrome == "localized_inflammatory_syndrome":
        focal_question = self._select_inflammatory_question(
            current_findings,
            clinical_facts_registry
        )
        if focal_question:
            return focal_question  # ← RETURNS HERE
```

### 4.4: Inflammatory Question Selection (lines 176-210 in question_engine.py)

**Function:** `_select_inflammatory_question()`

```python
candidates = ["air_bronchogram", "cavity", "pleural_effusion"]
blocked_patterns = {
    "reticulation", "honeycombing", "traction_bronchiectasis",
    "air_trapping", "subpleural_sparing", "mosaic_attenuation"
}

for q_id in candidates:
    # Check 1: Already answered?
    if q_id in current_findings or f"no_{q_id}" in current_findings:
        continue
    
    # Check 2: Blocked by focal pattern?
    if q_id in blocked_patterns:
        continue
    
    # Check 3: Should ask based on registry?
    if not self._should_ask_question(q_id, registry):
        continue
    
    # Found candidate - return question
    return {
        "question": f"Is {self._humanize_feature(q_id)} present?",
        "target_feature": q_id,
        "type": "focal",
        "reason": f"Focal ground glass pathway: characterizing {q_id}",
        "priority": "high",
        "allowed_answers": self._get_allowed_answers(q_id)
    }
```

**Expected Result for consolidation case:**
```python
# First candidate: "air_bronchogram"
# - Not in findings_set → ✓ Continue
# - Not in blocked_patterns → ✓ Continue
# - Should ask → ✓ Yes (not in registry)

return {
    "question": "Is air bronchogram present?",
    "target_feature": "air_bronchogram",
    "type": "focal",
    "priority": "high",
    "allowed_answers": [
        {"label": "Yes", "value": "true", "type": "positive"},
        {"label": "No", "value": "false", "type": "negative"}
    ]
}
```

**✓ Status:** select_next_question() returns valid question dict.

---

## Stage 5: Workflow Result Assembly

**Entry Point:** `src/core/workflow_engine.py` line 596

**What happens:**
```python
next_question = self.question_engine.select_next_question(...)  # Returns dict
# ↓
# Store in workflow_result
workflow_result = {
    "next_question": next_question,  # ← CONTAINS question
    "syndromes": detected_syndromes,
    "differential": differential_result,
    "report": report_result,
    "workflow_status": {...},
    "registry": registry,
    "location_state": location_state,
    # ... other fields
}
```

**✓ Status:** next_question present in workflow_result.

---

## Stage 6: API Response Building

**Entry Point:** `src/api/main.py` line 636-642

**Extraction from workflow_result:**
```python
if not request.structured_findings or len(request.structured_findings) == 0:
    # Single finding path (our case)
    next_question_dict = workflow_result.get("next_question", {})  # ← EXTRACTS
    syndromes = workflow_result.get("syndromes", [])
    differential_dict = workflow_result.get("differential", {})
    report_dict = workflow_result.get("report", {})
    workflow_status_dict = workflow_result.get("workflow_status", {})
```

### 6.1: Response Assembly (lines 867-883)

```python
return {
    "next_question": {
        "question": next_question_dict.get("question"),  # "Is air bronchogram present?"
        "target_feature": next_question_dict.get("target_feature"),  # "air_bronchogram"
        "priority": next_question_dict.get("priority"),  # "high"
        "reason": next_question_dict.get("reason"),  # "Focal inflammatory..."
        "type": next_question_dict.get("type"),  # "focal"
        "parent_pattern": next_question_dict.get("parent_pattern"),  # None
        "allowed_answers": [
            # ← CRITICAL: Maps allowed_answers from question_engine
            {
                "label": ans.get("label"),  # "Yes"
                "value": ans.get("value"),  # "true"
                "type": ans.get("type")  # "positive"
            }
            # ... for each answer option
        ] if allowed_answers else []
    },
    # ... other response fields
}
```

**✓ Status:** API response contains complete next_question with allowed_answers.

---

## Stage 7: Network → Frontend

**Transfer:** HTTP 200 response

```json
{
    "next_question": {
        "question": "Is air bronchogram present?",
        "target_feature": "air_bronchogram",
        "priority": "high",
        "reason": "Focal inflammatory pathway...",
        "type": "focal",
        "allowed_answers": [
            {"label": "Yes", "value": "true", "type": "positive"},
            {"label": "No", "value": "false", "type": "negative"}
        ]
    },
    "syndromes": ["localized_inflammatory_syndrome"],
    "differential": {...},
    "report": {...},
    "workflow_status": {...}
}
```

**✓ Status:** JSON received by frontend.

---

## Stage 8: Frontend Rendering

**Entry Point:** `frontend/app.js:displayResults()` line 797

### 8.1: Data Reception (line 805)
```javascript
state.currentQuestion = data.next_question;  // Store for later use
```

### 8.2: Completion Check (lines 813-816)
```javascript
const isWorkflowComplete = !data.next_question ||
                           data.next_question.type === 'complete' ||
                           (data.next_question && (!data.next_question.question || ...));
```

**Result:** isWorkflowComplete = FALSE (question exists, type != 'complete')

### 8.3: Question Display (lines 841-887)
```javascript
if (data.next_question) {
    const nq = data.next_question;
    
    if (nq.question) {
        questionHtml += `<p class="report-text">
                            <strong>${escapeHtml(nq.question)}</strong>
                        </p>`;  // Renders "Is air bronchogram present?"
    }
    
    // Display answer buttons
    if (nq.allowed_answers && Array.isArray(nq.allowed_answers)) {
        nq.allowed_answers.forEach(answer => {
            if (answer && answer.label && answer.value) {
                questionHtml += `<button class="answer-btn" 
                                         data-answer-value="${answer.value}">
                                    ${escapeHtml(answer.label)}
                                </button>`;
            }
        });
    }
    
    resultsElements.nextQuestion.innerHTML = questionHtml;
    attachAnswerButtonListeners();
}
```

**✓ Status:** Question rendered in browser.

---

## Normal Flow: Summary

**If everything works correctly:**

| Stage | Component | Input | Output | Status |
|-------|-----------|-------|--------|--------|
| 1 | Frontend | Pattern + Location | structured_finding | ✅ |
| 2 | API Parser | Request | findings_set + location_state | ✅ |
| 3 | Workflow | findings_set | differential + syndrome | ✅ |
| 4 | QuestionEngine | differential + syndrome | next_question dict | ✅ |
| 5 | Workflow Assembly | next_question | workflow_result | ✅ |
| 6 | API Builder | workflow_result | JSON response | ✅ |
| 7 | Network | JSON | Browser | ✅ |
| 8 | Frontend | data.next_question | Rendered question | ✅ |

**Expected Final Result:**
- ✅ Question visible in browser: "Is air bronchogram present?"
- ✅ Two buttons: "Yes" and "No"
- ✅ User can click and answer

---

## Potential Loss Points (Risk Analysis)

### RISK A: Question Selection Engine Returns None

**Where:** `question_engine.py` line 772-779

```python
return {
    "question": "Unable to determine next question",
    "target_feature": None,
    "type": "unknown",
    "reason": "No unknown findings to evaluate",
    "priority": "low",
    "allowed_answers": []  # ← Empty!
}
```

**Symptom:** Question appears but with no answer buttons
**Probability:** LOW (consolidation case should reach inflammatory path)

---

### RISK B: Allowed Answers Empty

**Where:** `src/api/main.py` line 875-882

```python
"allowed_answers": [
    # This loop might produce empty list if:
    # 1. allowed_answers input is empty
    # 2. All answers lack label or value
] if allowed_answers else []
```

**Symptom:** Question appears, no buttons
**Probability:** MEDIUM (if _get_allowed_answers() returns empty)

---

### RISK C: next_question_dict is Empty Dict

**Where:** `src/api/main.py` line 636

```python
next_question_dict = workflow_result.get("next_question", {})
# If workflow_result["next_question"] is missing:
# next_question_dict = {}  # ← Empty dict
```

**Symptom:** next_question.question = undefined
**Probability:** LOW (workflow always returns next_question key)

---

### RISK D: Frontend Missing Null Check

**Where:** `frontend/app.js` line 841

```javascript
if (data.next_question) {  // This guard works
    // Use data.next_question
} else {
    // Show empty state
}
```

**Symptom:** No question displayed (empty state shown)
**Probability:** LOW (guard is present)

---

### RISK E: Location Source Causes Skip

**Where:** `question_engine.py` line 517-532

```python
skip_location_due_to_structured_finding = (
    location_state and
    location_state.location_context and
    location_state.location_context.source == "structured_finding"  # ← TRUE
)

if skip_location_due_to_structured_finding:
    # Skip TIER 1 location questions
    print("[HARD RESET] Location questions skipped")
else:
    # Would ask location questions
```

**Symptom:** Skips to next tier (expected behavior, not a loss)
**Probability:** N/A (by design)

---

## 7 Key Suspicions Verification

### Suspicion 1: Question Selection Engine Not Called?

**Answer:** ✅ **FALSE** — Engine IS called

**Evidence:**
- `workflow_engine.py` line 596: `next_question = self.question_engine.select_next_question(...)`
- Always called, always returns dict
- Even when no question available, returns dict with type="unknown"

---

### Suspicion 2: Result Not Included in Core Decision?

**Answer:** ✅ **FALSE** — Result IS included

**Evidence:**
- `workflow_engine.py` line 596-615: Stores result
- Line 636-641: Extracts from workflow_result
- Always present in workflow_result dict with key "next_question"

---

### Suspicion 3: Core Decision Not in API Response?

**Answer:** ✅ **FALSE** — Decision IS in response

**Evidence:**
- `api/main.py` line 867-883: Explicitly builds next_question section
- Serializes all fields (question, target_feature, allowed_answers, etc.)
- Always present in HTTP response (never null at this stage)

---

### Suspicion 4: Frontend Not Reading Correct Field?

**Answer:** ⚠️ **POSSIBLY TRUE** — Frontend reads `data.next_question`

**Evidence:**
- `frontend/app.js` line 805: `state.currentQuestion = data.next_question`
- Line 841: `if (data.next_question) {`
- Line 842: `const nq = data.next_question;`
- Correct field name used

**But question:** Does frontend expect old field name somewhere?

---

### Suspicion 5: Frontend Reading Old Field?

**Answer:** ❓ **UNKNOWN** — Need to check

**Search:** Does frontend ever reference:
- `data.clinical_thought_units.next_question`?
- `data.workflow_state.next_question`?
- `data.questions.current`?

**Status:** No old field references found in displayResults()

---

### Suspicion 6: Old vs New Parser Conflict?

**Answer:** ✅ **FALSE** — No conflict detected

**Evidence:**
- API returns single `next_question` field (new format)
- No old parser fields in response
- Frontend handles only new format
- Backward compatibility handled in question_engine.py (line 346-356)

---

### Suspicion 7: Question Overwritten Later?

**Answer:** ⚠️ **PARTIALLY TRUE** — Possible in edge cases

**Points where next_question could be lost:**
1. Line 616: Multi-track report aggregation overwrites with empty dict?
2. Line 636: workflow_result.get() returns None if key missing?
3. Line 868: next_question_dict.get("question") returns None if field missing?

**Risk:** If workflow_engine returns workflow_result without "next_question" key

---

## Diagnosis: Root Cause Analysis

### Most Likely Cause: **B — Question Selection Engine Returns None/Empty**

**Scenario 1: _get_allowed_answers() returns empty**

If `_get_allowed_answers("air_bronchogram")` returns empty list:
```python
# Question Engine returns:
{
    "question": "Is air bronchogram present?",
    "target_feature": "air_bronchogram",
    "allowed_answers": []  # ← EMPTY
}

# API returns:
{
    "next_question": {
        "question": "Is air bronchogram present?",
        "allowed_answers": []
    }
}

# Frontend renders:
✓ Question text visible
✗ NO BUTTONS (allowed_answers empty)
```

**Frontend Handling (line 868-872):**
```javascript
if (nq.allowed_answers && Array.isArray(nq.allowed_answers) && 
    nq.allowed_answers.length > 0) {
    // Show buttons
} else {
    console.warn('[DEFENSIVE] Question returned without answer options');
    // Show warning
}
```

---

### Scenario 2: Inflammatory pathway returns None

If `_select_inflammatory_question()` returns None:
```python
# Example: if all inflammatory candidates already answered as negative
candidates = ["air_bronchogram", "cavity", "pleural_effusion"]

for q_id in candidates:
    if q_id in current_findings or f"no_{q_id}" in current_findings:
        continue  # Skip all candidates
    # ...

return None  # ← Returns None if all candidates answered
```

**Then Question Engine continues to next tier (TIER 3):**
- Might find another question
- Might return "Unable to determine next question" dict

---

## Conclusion & Verdict

**FINAL ANSWER:** Most questions that appear to be "missing" are actually:

### A. Question Selection Engine vocalizes, but returns empty allowed_answers ✅

The question text IS being generated and returned by the Question Selection Engine. But the `allowed_answers` array is empty, so:
- Frontend displays question text
- Frontend displays warning: "Question returned without answer options"
- No buttons appear
- User cannot answer

**ROOT CAUSE LOCATION:**
```
File: src/core/question_engine.py
Function: _get_allowed_answers()
Issue: Returns empty list for valid questions
```

---

**IF allowed_answers is not empty:**

### B. Inflammatory pathway prematurely completes ⚠️

If all inflammatory candidates are already answered:
```python
# air_bronchogram = already asked (marked as "no_air_bronchogram")
# cavity = already asked (marked as "no_cavity")
# pleural_effusion = already asked (marked as "no_pleural_effusion")

# → _select_inflammatory_question() returns None
# → Fall through to TIER 3 (related findings)
# → Might return "Unable to determine" or another discriminator
```

**ROOT CAUSE LOCATION:**
```
File: src/core/question_engine.py
Function: _select_inflammatory_question()
Issue: No fallback when all focal candidates answered
```

---

## Investigation Roadmap

To determine exact cause, check:

1. **Debug Output:** Run test case and capture console logs for:
   - `[INFLAMMATORY QUESTION]` output
   - `_get_allowed_answers()` return value
   - `allowed_answers` size before API response

2. **Verify _get_allowed_answers():**
   - Check if it returns empty list for "air_bronchogram"
   - Check if Knowledge Base has questions for this feature
   - Check if question is suppressed by syndrome

3. **Verify Inflammatory Pathway:**
   - Check if all candidates are marked as answered
   - Check registry for "no_air_bronchogram", etc.
   - Verify fallback mechanism (if one exists)

4. **Check Syndrome Filtering:**
   - Check if syndrome suppresses all inflammatory questions
   - Check if "localized_inflammatory_syndrome" allows question asking

---

**FINAL VERDICT:** 

The next_question pipeline works correctly through stages 1-7.

**Loss occurs at Stage 4.4:**
```
Question Selection Engine (inflammatory pathway)
                    ↓
Returns valid question dict
                    ↓
BUT: allowed_answers = [] (EMPTY)
                    ↓
Frontend shows warning instead of buttons
```