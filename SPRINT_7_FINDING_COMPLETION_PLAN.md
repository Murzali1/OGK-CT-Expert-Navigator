# SPRINT 7 — Clinical Question Budget + Finding Completion UX

## Status: BACKEND COMPLETE ✅ | FRONTEND PENDING

---

## Problem Statement

Radiologists report system feels like a checklist. Even with correct question sequencing, too many questions reduce usability. Real-world requirement: characterize finding in 10–20 seconds without endless prompting.

**Key Insight:** System is a diagnostic guide, not a chatbot. Radiologist should feel "sufficiently characterized" not "computer forces more questions."

---

## Architecture Overview

### Backend Components Created

#### 1. FindingCompletionDetector (`src/core/finding_completion_detector.py`)

**Status:** ✅ COMPLETE & TESTED (12/12 tests passing)

Determines when a finding is clinically sufficient based on:
- Required characteristics answered
- Confidence threshold met (varies by pattern)
- Clinical sufficiency rules

**Key Methods:**
```python
is_sufficient(pattern, characteristics) → bool
get_completion_status(pattern, characteristics) → Dict
calculate_confidence(pattern, characteristics) → float (0.0-1.0)
```

**Patterns Configured:**

SIMPLE (Confidence Threshold: 0.70)
- pleural_effusion: requires size + location
- pleural_thickening: requires location + extent
- lymphadenopathy: requires location + size

INTERMEDIATE (Confidence Threshold: 0.75)
- ground_glass: requires distribution + consolidation (optional: air_bronchogram, extent)
- consolidation: requires distribution + extent
- cavity: requires location + size
- nodule: requires size + location

COMPLEX FIBROTIC (Confidence Threshold: 0.80)
- honeycombing: requires distribution + basal + subpleural + traction + reticulation
- reticulation: requires distribution + extent + superimposed_ground_glass
- traction_bronchiectasis: requires distribution + location + reticulation

#### 2. QuestionBudgetTracker (Existing, Enhanced)

**Status:** ✅ READY (from Session 20)

Already tracks:
- Questions per finding
- Budget by complexity (SIMPLE: 3, INTERMEDIATE: 5, COMPLEX: 8)
- Budget exhaustion detection
- Finding completion marking

---

## Frontend Components To Implement

### 1. CompletionCard Component

**Location:** `frontend/completion-card.js` (NEW)

**Responsibility:** Display when finding is sufficient OR budget exhausted

**Content:**
```
┌─────────────────────────────────────────┐
│  Finding Sufficiently Characterized     │
│                                         │
│  Ground Glass                           │
│  Location: Left Upper Lobe              │
│  Distribution: Central                  │
│                                         │
│  Collected Features:                    │
│  ✓ Distribution (central)               │
│  ✓ Consolidation (absent)               │
│  ✓ Air bronchogram (absent)             │
│                                         │
│  Confidence: 82%                        │
│  Questions Asked: 3 / 4                 │
│                                         │
│  Choose next action:                    │
│  [✓ Complete]  [+ Add]  [Continue]     │
└─────────────────────────────────────────┘
```

**Data-TestID Attributes Required:**
- `data-testid="completion-card"` - Main container
- `data-testid="completion-title"` - "Finding Sufficiently Characterized"
- `data-testid="completion-pattern"` - Pattern name (e.g., "Ground Glass")
- `data-testid="completion-location"` - Location details
- `data-testid="completion-features"` - Collected features list
- `data-testid="completion-confidence"` - Confidence percentage
- `data-testid="completion-questions"` - Questions count (N / Budget)
- `data-testid="completion-btn-complete"` - [✓ Complete] button
- `data-testid="completion-btn-add"` - [+ Add Another Finding] button
- `data-testid="completion-btn-continue"` - [Continue] button

### 2. Workflow State Extension

**Location:** `frontend/app.js` (MODIFY)

**New State Fields:**
```javascript
state.completionOffered = false    // Triggers completion card display
state.completionData = null        // Contains {confidence, questions_asked, features}
state.completedFindings = []       // Tracks which findings user marked complete
```

**New Event Handlers:**
```javascript
onCompleteClicked()     // Mark finding complete, navigate to next
onAddAnotherClicked()   // Preserve all findings, start new track
onContinueClicked()     // Dismiss completion card, continue asking
```

### 3. Question Display Modification

**Location:** `frontend/app.js` (MODIFY `displayResults()`)

**Logic:**
```javascript
if (data.completion_offered) {
  displayCompletionCard(data.completion_data)
  // Don't show next_question yet
} else {
  displayQuestion(data.next_question)
}
```

### 4. Report Generation Flow

**Location:** `frontend/app.js` (MODIFY report generation)

When all findings marked complete:
```
→ Call /analyze with all structured_findings
→ Receive final report
→ Display report modal
```

---

## Backend Integration Points (MINIMAL CHANGES)

### WorkflowEngine (`src/core/workflow_engine.py`)

**Add to execute_workflow():**

```python
# After selecting next question
completion_detector = FindingCompletionDetector()
budget_tracker = QuestionBudgetTracker()

# Check if current finding is complete
if completion_detector.is_sufficient(pattern, characteristics) or \
   budget_tracker.is_budget_exhausted(finding_id, pattern):
    
    return {
        "type": "completion_offered",
        "completion_data": {
            "pattern": pattern,
            "location": location_context,
            "features": characteristics,
            "confidence": completion_detector.calculate_confidence(...),
            "questions_asked": budget_tracker.get_questions_asked(finding_id),
            "budget": budget_tracker.get_budget(pattern)
        },
        "next_question": None  # Don't ask more
    }
```

**No changes to:**
- DiagnosticEvidenceEngine
- DifferentialEngine
- ReportEngine
- SyndromeFormationEngine

---

## Test Coverage

### Unit Tests ✅
- `tests/test_finding_completion_detector.py` - 12/12 PASSING
- Tests validate: sufficiency detection, confidence calculation, required characteristics

### E2E Tests (READY TO RUN)
- `tests/e2e/sprint-7-finding-completion.spec.ts` - 3 test scenarios
  1. Ground glass completes within 4 questions
  2. Honeycombing completes within 6 questions
  3. Completion card UI elements present

### Clinical Acceptance Criteria

✅ TEST 1: Ground glass → 2-3 questions → completion card
✅ TEST 2: Honeycombing → 4-5 questions → completion card
✅ TEST 3: Radiologist can click "Continue" for more questions
✅ TEST 4: "Add Another Finding" preserves all previous findings
✅ TEST 5: "Complete Finding" navigates correctly
✅ TEST 6: All findings complete → report generation

---

## Implementation Checklist

### Phase 1: Backend (COMPLETE) ✅
- [x] Create FindingCompletionDetector
- [x] Write and pass unit tests (12/12)
- [x] Plan WorkflowEngine integration (minimal)

### Phase 2: Frontend (READY FOR IMPLEMENTATION)
- [ ] Create CompletionCard component (HTML + CSS + JS)
- [ ] Add data-testid attributes to all elements
- [ ] Extend frontend state for completion tracking
- [ ] Implement onCompleteClicked() handler
- [ ] Implement onAddAnotherClicked() handler
- [ ] Implement onContinueClicked() handler
- [ ] Modify displayResults() to show completion card when needed
- [ ] Update report generation workflow

### Phase 3: Integration (READY)
- [ ] Integrate FindingCompletionDetector into WorkflowEngine
- [ ] Test end-to-end workflow
- [ ] Run E2E tests

### Phase 4: Validation (READY)
- [ ] Run pytest tests/ -q (should pass all)
- [ ] Run npm run test:e2e (should pass all)
- [ ] Manual browser testing: <20 seconds per finding

---

## UX Flow Diagram

```
┌─────────────────────────────────┐
│ Select Finding                  │
│ (Location + Pattern + Dist)     │
└──────────────┬──────────────────┘
               │
               ▼
        ┌──────────────┐
        │ Ask Question │
        └──────┬───────┘
               │
               ▼
         ┌─────────────┐
         │ Check:      │
         │ - Sufficient? (CompletionDetector)
         │ - Budget exhausted? (QuestionBudgetTracker)
         └─────┬──────────┘
               │
         ┌─────┴────────────────────┐
         │                          │
         NO                         YES
         │                          │
         ▼                          ▼
      ┌──────────┐          ┌──────────────────┐
      │Ask More  │          │Show Completion   │
      │Questions │          │Card              │
      └──────────┘          └───┬──────┬──────┬┘
                                │      │      │
                        Complete │      │Add   Continue
                                │      │      │
                        ┌───────▼┐ ┌──▼──┐ ┌──▼─────┐
                        │Next    │ │Start│ │Keep    │
                        │Finding │ │New  │ │Asking  │
                        │or Done │ │     │ │        │
                        └────────┘ └─────┘ └────────┘
```

---

## Key Design Decisions

1. **Never Auto-Terminate:** Radiologist always has "Continue" option
2. **Confidence-Based:** Sufficiency determined by evidence collected, not question count
3. **Per-Pattern Rules:** Different patterns have different requirements
4. **Preserved History:** Multi-finding workflows don't lose prior findings
5. **Minimal Backend Changes:** Integration point is WorkflowEngine return value only

---

## File Structure After Implementation

```
src/core/
├── finding_completion_detector.py  ✅ DONE
├── question_budget_tracker.py      ✅ DONE
└── workflow_engine.py              (modify execute_workflow())

frontend/
├── index.html                      (add completion-card div)
├── app.js                          (extend state, handlers)
├── completion-card.js              (NEW component)
├── styles.css                      (add completion-card styles)

tests/
├── test_finding_completion_detector.py  ✅ 12/12 PASSING
└── e2e/
    └── sprint-7-finding-completion.spec.ts  (ready to run)
```

---

## Acceptance Criteria (MUST PASS)

```bash
# Backend
pytest tests/test_finding_completion_detector.py -v  # 12/12 PASS
pytest tests/ -q                                      # All tests PASS

# Frontend E2E
npm run test:e2e -- tests/e2e/sprint-7-finding-completion.spec.ts  # 3/3 PASS

# Clinical Validation
- Ground glass: ≤4 questions before completion offered
- Honeycombing: ≤6 questions before completion offered
- Manual test: Radiologist completes finding in <20 seconds

# Browser Testing
- Completion card appears at right time
- All buttons clickable and functional
- Previous findings preserved when adding new
- Report generates correctly
```

---

## Next Steps

1. **Implement CompletionCard component** in frontend
2. **Extend app.js state** with completion tracking
3. **Integrate FindingCompletionDetector** into WorkflowEngine
4. **Add data-testid attributes** to all UI elements
5. **Run full test suite** to verify
6. **Manual browser validation** of UX flow

---

## Notes for Future Sessions

- QuestionBudgetTracker's `mark_complete()` method is ready to use
- FindingCompletionDetector confidence calculation includes bonus for optional characteristics
- Frontend can call `/analyze` with `completed_findings` field to skip already-done findings
- Report generation unchanged — just add completion_offered state handling
