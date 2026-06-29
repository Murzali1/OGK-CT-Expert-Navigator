# OGK CT Expert Navigator — Architecture Map

**Status:** Active reference for all development  
**Updated:** 2026-06-29  
**Authority:** Chief/Doctor  

---

## 1. PROJECT PURPOSE

**OGK CT Expert Navigator** is a clinical diagnostic system for analyzing lung CT scan findings through guided workflows.

**User Journey:**
1. Radiologist selects anatomical location (e.g., left lower lobe, subpleural)
2. Radiologist selects pattern type (Reticulation, Honeycombing, Ground Glass, etc.)
3. System asks characteristic questions for that pattern
4. Radiologist answers questions with location details
5. System generates:
   - Evidence-based description
   - Syndrome detection (UIP, NSIP, HP, etc.)
   - Differential diagnosis ranking
   - Clinical impression/report

**Not a demo.** Patient safety is non-negotiable. Every change prioritizes diagnostic accuracy over convenience.

---

## 2. CURRENT STABLE BASELINES

### Clinical Verification Status

| Baseline | Status | Date | Evidence |
|----------|--------|------|----------|
| **MULTITRACK_WORKFLOW_STABLE** | ✅ VERIFIED | 2026-06-28 | LocationContextModel Pydantic fix + multitrack isolation patch applied |
| **RETICULATION_IN_PROGRESS** | 🔧 UNDER FIX | 2026-06-29 | Duplicate question bug fixed; semantic bridge applied; awaiting God Tester validation (tests A-F) |
| **GROUND_GLASS_VERIFIED** | ✅ VERIFIED | 2026-06-28 | Manual doctor verification: consolidation→air_bronchogram chain working |
| **HONEYCOMBING_VERIFIED** | ✅ VERIFIED | 2026-06-28 | Manual doctor verification: workflow operational |

### Active Branch

```bash
Branch: restore-from-sprint15b
Latest commits:
  - 0a1d028 DOCS: Add implementation complete summary
  - 5b073c0 AUTONOMOUS VALIDATION INFRASTRUCTURE — Complete framework
  - 4df4b86 STABLE BASELINE: Doctor-verified multitrack workflow working
  - 7ab5f6b MULTITRACK WORKFLOW: LocationContextModel Fix — Fully Operational
```

### Reticulation Question Baseline (APPROVED)

```json
{
  "characteristic_questions": [
    { "id": "reticulation_localization", "priority": 1 },
    { "id": "reticulation_distribution", "priority": 2 },
    { "id": "reticulation_symmetry", "priority": 3 },
    { "id": "reticulation_severity", "priority": 4 },
    { "id": "reticulation_architectural_distortion", "priority": 5 },
    { "id": "reticulation_traction_changes", "priority": 6 },
    { "id": "reticulation_ground_glass_association", "priority": 7 },
    { "id": "reticulation_honeycombing_association", "priority": 8 }
  ]
}
```

**Removed:** `reticulation_extent` (priority 3, 24 lines) — not clinically essential for initial diagnosis.

---

## 3. HIGH-LEVEL DATA FLOW

### Frontend → Backend

```
User Interface (frontend/app.js)
    ↓
onLocationSelected() → stores location choice
    ↓
onPatternSelected() → stores pattern choice
    ↓
distribution selection handler → stores location_context
    ↓
analyzeFindings() → calls /analyze
    ├── Request body:
    │   ├── structured_findings: [ { id, pattern, location_context, characteristics } ]
    │   ├── active_finding_id: "<finding_id>"
    │   ├── location_state: { ... }
    │   └── registry_state: { answered_facts: [...] }
    ↓
Backend API (src/api/main.py /analyze)
```

### Backend Processing

```
/analyze endpoint
    ↓
workflow_engine.execute_workflow(request)
    ├─ Step 1: Extract location_context from structured_findings[active_finding_id]
    ├─ Step 2: LocationEvidenceAdapter.convert_to_evidence_findings()
    │   ├── Generic findings: bilateral_process → bilateral_distribution
    │   ├── Generic findings: diffuse_process → diffuse_distribution
    │   └── Pattern-specific: reticulation + subpleural_distribution → reticulation_subpleural
    ├─ Step 3: Merge with existing evidence + answered facts
    ├─ Step 4: question_engine.get_next_question()
    │   ├── Select pattern-specific questions
    │   ├── Filter by answered_facts (Clinical Facts Registry)
    │   ├── Return next_question or completion_card
    ├─ Step 5: syndrome_engine.detect_syndromes()
    ├─ Step 6: differential_engine.rank_diagnoses()
    └─ Step 7: report_engine.generate_report()
    ↓
Response to Frontend
    ├── next_question: { id, question_ru, type, options, location_context }
    ├── location_context: inherited from request
    ├── structured_findings: updated with new characteristics
    └── (or completion_card if all questions answered)
```

---

## 4. FRONTEND MAP

**File:** `frontend/app.js`

### Key State Variables

```javascript
// Location selection (UI-driven)
let selectedLocation = null;          // User choice: e.g., "left_lower_lobe_subpleural"
let locationState = null;             // Full location object with context
let selectedDistribution = null;      // Multi-select: bilateral/unilateral, etc.

// Pattern selection (UI-driven)
let selectedPattern = null;           // User choice: "reticulation", "honeycombing", etc.

// Server communication
let activeServerPort = 8000;
let currentQuestion = null;           // Currently displayed question
let structuredFindings = [];          // Array of { id, pattern, location_context, characteristics }
let activeFindingId = null;           // Current finding being processed
let registryState = { answered_facts: [] };  // Tracks answered questions
```

### Key Functions

| Function | Role | State Read | State Written |
|----------|------|-----------|---------------|
| `onLocationSelected(location)` | Captures location choice | — | `selectedLocation`, `locationState` |
| `onPatternSelected(pattern)` | Captures pattern choice | `selectedLocation`, `locationState` | `selectedPattern` |
| `handleDistributionSelection(options)` | Captures laterality/distribution | `selectedLocation` | `selectedDistribution` |
| `analyzeFindings()` | Sends /analyze request | All above + `activeServerPort` | `currentQuestion`, `structuredFindings`, `activeFindingId` |
| `displayResults(response)` | Renders question or completion | `response` | DOM + `currentQuestion` |
| `attachAnswerButtonListeners()` | Attaches click handlers | `currentQuestion` | Event listeners |
| `handleAnswerButtonClick(value)` | Sends answer, calls /analyze | `activeFindingId`, `selectedPattern` | `registryState`, calls `analyzeFindings()` again |
| `displayCompletionCard(response)` | Shows final report | `response` | DOM |

### Critical Location Flow

```javascript
// Location selection MUST happen before pattern selection
1. onLocationSelected() captures:
   - selectedLocation = "left_lower_lobe_subpleural" (or similar)
   - locationState = { laterality: "left", axial_distribution: "subpleural", ... }

2. onPatternSelected() DEPENDS on selectedLocation being set
   - If selectedLocation is null, should reject pattern selection

3. structured_findings must include location_context:
   - structured_findings.push({
       id: generateUUID(),
       pattern: selectedPattern,
       location_context: locationState,
       characteristics: {}
     })
```

### Defensive Patch (Lines 869-883)

```javascript
// MUST check for both questionHtml AND hasAnswerButtons before attaching listeners
function attachAnswerButtonListeners() {
  if (!questionHtml || !hasAnswerButtons) {
    console.log('SKIP: No buttons to attach listeners');
    return;
  }
  // ... attach listeners ...
}
```

**Reason:** Backend may return `next_question` with empty `allowed_answers` (edge case). Frontend must not crash.

---

## 5. BACKEND API MAP

**File:** `src/api/main.py`

### /analyze Endpoint

```python
@app.post("/analyze")
async def analyze_findings(request: AnalyzeRequest):
    """
    Core diagnostic engine endpoint.
    
    Request body:
    {
      "structured_findings": [
        {
          "id": "<uuid>",
          "pattern": "reticulation",
          "location_context": { "laterality": "left", ... },
          "characteristics": { "reticulation_distribution": "lower", ... }
        }
      ],
      "active_finding_id": "<uuid>",
      "location_state": { ... },
      "registry_state": { "answered_facts": [...] }
    }
    """
```

### Critical Parameters

| Parameter | Purpose | Source |
|-----------|---------|--------|
| `structured_findings` | Array of findings with location + characteristics | Frontend |
| `active_finding_id` | UUID of finding currently being processed | Frontend (multitrack) |
| `location_context` | Spatial metadata (laterality, distribution, extent) | Frontend location UI |
| `registry_state.answered_facts` | List of answered question IDs | Frontend tracking |

### CORS Configuration

```python
# MUST include both:
allow_origins=[
    "http://localhost:8080",      # Standard localhost
    "http://127.0.0.1:8080"       # Also allow 127.0.0.1 (frontend may use either)
]
```

**Reason:** Frontend may be accessed via `localhost` OR `127.0.0.1`; both must be allowed.

---

## 6. WORKFLOW ENGINE MAP

**File:** `src/core/workflow_engine.py`

### execute_workflow() High-Level Flow

```python
def execute_workflow(request: AnalyzeRequest) -> dict:
    """
    1. Extract location_context from active finding
    2. Convert generic findings to pattern-specific findings (semantic bridge)
    3. Extract characteristics from active finding
    4. Merge with existing evidence
    5. Call question_engine.get_next_question()
    6. Call syndrome/differential/report engines
    7. Return response
    """
```

### CRITICAL: Semantic Bridge (Lines 458-490)

```python
# MUST filter by active_finding_id to prevent multitrack contamination
for structured_finding in structured_findings:
    if getattr(structured_finding, "id", None) != active_finding_id:
        continue  # SKIP other findings
    
    location_context = getattr(structured_finding, "location_context", None)
    if location_context:
        location_context_dict = location_context.dict() if hasattr(location_context, 'dict') else location_context
        
        # Generic → Pattern-specific mapping
        if "bilateral_process" in location_context_dict:
            evidence_findings.append("bilateral_distribution")
        
        if "diffuse_process" in location_context_dict:
            evidence_findings.append("diffuse_distribution")
        
        # Pattern-specific: reticulation + subpleural → reticulation_subpleural
        if pattern_id == "reticulation" and "subpleural_distribution" in location_context_dict:
            evidence_findings.append("reticulation_subpleural")
```

**Why this matters:**
- LocationEvidenceAdapter produces generic findings (bilateral_process, diffuse_process)
- Question engine expects pattern-specific findings (bilateral_distribution, reticulation_subpleural)
- Semantic bridge maps between the two
- MUST filter by active_finding_id or Track 1 questions will contaminate Track 2

### Session Answer Extraction (Lines 495-511)

```python
# MUST also filter by active_finding_id
for structured_finding in structured_findings:
    if getattr(structured_finding, "id", None) != active_finding_id:
        continue  # SKIP other findings
    
    if hasattr(structured_finding, "characteristics"):
        for char_key, char_value in structured_finding.characteristics.items():
            # Extract .value if dict, otherwise use directly
            if isinstance(char_value, dict):
                session_answers.append(char_value.get("value"))
            else:
                session_answers.append(char_value)
```

### When to Modify This File

**APPROVED patches:**
- Semantic bridge mappings (add new generic → pattern-specific conversions)
- active_finding_id filtering (multi-track isolation)
- Evidence merging logic

**PROHIBITED without Chief approval:**
- Adding new logic branches
- Modifying question_engine call signature
- Changing syndrome/differential/report integration

---

## 7. QUESTION ENGINE MAP

**File:** `src/core/question_engine.py`

### Question Selection Flow

```python
def get_next_question(pattern_id, evidence_findings, answered_facts, location_context):
    """
    1. Select pattern-specific questions (from pattern config JSON or dynamic routing)
    2. Filter by answered_facts (Clinical Facts Registry) to skip completed questions
    3. Find next unanswered question by priority
    4. Return question with allowed_answers and location_context
    """
```

### CRITICAL RULE: target_feature Must Be question_id, NOT pattern_id

**File location:** Line 561 (approximately)

```python
# WRONG (causes duplicate questions):
target_feature = pattern_id  # e.g., "reticulation" for ALL reticulation questions
characteristic[target_feature] = answer_value
# Result: characteristic["reticulation"] = {...} overwrites on each answer

# CORRECT (each question unique):
target_feature = q_id  # e.g., "reticulation_distribution", "reticulation_severity", etc.
characteristic[target_feature] = answer_value
# Result: characteristic["reticulation_distribution"] = {...}, characteristic["reticulation_severity"] = {...}
```

**Why:** Reticulation has 8 questions but only one pattern ID. Without q_id as key, second answer overwrites first.

### Dynamic Pathway Example: Ground Glass

Ground Glass does NOT use `characteristic_questions` in ground_glass.json.  
Instead: Uses dynamic routing via `_select_focal_ggo_question()` (lines 119-150).

```python
def _select_focal_ggo_question():
    """
    Ground Glass questions are dynamically selected from consolidation.json core_questions.
    
    Pathway:
    1. consolidation question asked first
    2. If consolidation present: air_bronchogram question asked
    3. If air_bronchogram present: continue to next pattern
    4. Otherwise: return completion_card
    """
    candidates = ["consolidation", "nodule", "cavity", "air_bronchogram", "halo_sign"]
    # Dynamic logic selects from candidates based on findings
```

**Important:** This is INTENTIONAL design. Ground Glass uses different architecture than Reticulation. Do not "fix" it by adding characteristic_questions to ground_glass.json without explicit Chief approval.

### Duplicate Question Prevention

```python
# Clinical Facts Registry check (lines ~200):
if f"{pattern_id}_{question_id}" in answered_facts:
    skip_this_question()
    continue
```

**How it works:**
- Each answer adds `{pattern_id}_{question_id}` to registry
- Question engine checks registry before asking
- If question already answered: skip to next
- If all answered: return completion_card

---

## 8. PATTERN CONFIG MAP

**Location:** `src/data/patterns/`

### Pattern Configuration Types

| Pattern | Question Definition | Where Questions Come From | Status |
|---------|-------------------|--------------------------|--------|
| **Reticulation** | characteristic_questions | `reticulation.json` (static array in JSON) | ✅ STABLE (8 questions) |
| **Honeycombing** | core_questions + related_findings | `honeycombing.json` (core_questions list) + dynamic related_findings tier | ✅ VERIFIED |
| **Ground Glass** | core_questions + related_findings | `ground_glass.json` (core_questions list) + dynamic related_findings tier | ✅ VERIFIED |
| **Consolidation** | core_questions + related_findings | `consolidation.json` (core_questions list) + dynamic related_findings tier | ✅ VERIFIED |

### Reticulation Questions (FINAL)

```json
{
  "characteristic_questions": [
    { "id": "reticulation_localization", "priority": 1 },
    { "id": "reticulation_distribution", "priority": 2 },
    { "id": "reticulation_symmetry", "priority": 3 },
    { "id": "reticulation_severity", "priority": 4 },
    { "id": "reticulation_architectural_distortion", "priority": 5 },
    { "id": "reticulation_traction_changes", "priority": 6 },
    { "id": "reticulation_ground_glass_association", "priority": 7 },
    { "id": "reticulation_honeycombing_association", "priority": 8 }
  ]
}
```

**Removed:** `reticulation_extent` (was priority 3, 24 lines) — not clinically essential.

### Ground Glass Definition

```json
{
  "core_questions": [
    "consolidation",
    "reticulation",
    "traction_bronchiectasis",
    "honeycombing",
    "air_trapping"
  ]
  // Note: NO characteristic_questions
  // Questions come from related_findings tier, not characteristic_questions tier
}
```

### Question Selection Flow (Patterns Without characteristic_questions)

When a pattern has NO `characteristic_questions`, the question_engine follows this flow:

```python
# question_engine.py line 1516-1519
if not char_questions:
    # No characteristics defined, mark as complete
    state["is_complete"] = True
    return None
```

Questions then come from **TIER 2** or **TIER 3**:
- **TIER 2:** High-value discriminators (line 587) — Questions that best distinguish diagnoses
- **TIER 3:** Discriminating questions (line 610) — Questions selected based on current findings
- Both tiers ask about `related_findings` defined in the pattern JSON

**Why Ground Glass and Honeycombing use this:**
- Both are complex patterns with many possible associated findings
- related_findings mechanism allows flexible question ordering based on diagnostic value
- Reticulation uses characteristic_questions because its 8 questions have a fixed clinical order (localization → distribution → severity, etc.)

**Key architectural principle:** characteristic_questions = fixed sequence. related_findings = dynamic sequence based on differential diagnosis.

---

## 9. CURRENT RETICULATION ARCHITECTURE (APPROVED FINAL STATE)

### Question Set

Reticulation should ask exactly 8 clinically relevant ILD characteristic questions:

1. **Localization** — Where is the reticulation? (subpleural, peribronchovascular, diffuse, central)
2. **Distribution** — Upper/middle/lower predominance or diffuse?
3. **Symmetry** — Bilateral symmetric, bilateral asymmetric, or unilateral?
4. **Severity** — Mild, moderate, or severe?
5. **Architectural Distortion** — Yes or no?
6. **Traction Changes** — Yes, no, or uncertain?
7. **Ground Glass Association** — Present or absent?
8. **Honeycombing Association** — Present or absent?

### Never Ask

- Cavity (not relevant to reticulation)
- Pleural effusion (separate finding, handled elsewhere)
- Air bronchogram (relevant only to consolidation)
- Loculated effusion (unrelated)
- Infection/tumor checklist (out of scope)

### Reasoning

**Removed: reticulation_extent (priority 3)**
- Overlaps with "Distribution" (upper/middle/lower is the distribution we care about)
- "Extent" (% of lung volume) is not clinically essential for initial diagnosis
- Can be inferred from severity + other characteristics
- Removal reduces question count from 9 to 8 (target for quick workflow)

---

## 10. GROUND GLASS ARCHITECTURE (VERIFIED WITH CAVEATS)

### Actual Implementation

Ground Glass uses the **related_findings tier**, NOT static characteristic_questions.

**File 1:** `src/data/patterns/ground_glass.json` (lines 5-11)
```json
{
  "core_questions": [
    "consolidation",
    "reticulation",
    "traction_bronchiectasis",
    "honeycombing",
    "air_trapping"
  ]
  // Note: NO characteristic_questions field
}
```

**File 2:** `src/core/question_engine.py` — DEAD CODE (NOT ACTIVE)

Method exists at **lines 114-150**: `_select_focal_ggc_question()`
```python
def _select_focal_ggc_question(self, findings_set, registry):
    """
    Returns next question for Ground Glass findings.
    
    Candidates: ["consolidation", "nodule", "cavity", "air_bronchogram", "halo_sign"]
    
    Logic:
    - If consolidation not answered: ask "Is there consolidation?"
    - If consolidation=YES and air_bronchogram not answered: ask "Is air bronchogram present?"
    - If neither answered: try cavity, nodule, halo_sign
    - If all answered: return completion_card
    """
```

⚠️ **CRITICAL:** This method is **defined but never called** in the main workflow (verified via code inspection).

**Actual Runtime Flow:**
1. Ground Glass pattern selected
2. `_get_next_characteristic_question()` called (line 546)
3. ground_glass.json has NO characteristic_questions → returns None
4. Pattern marked complete; falls through to related_findings tier
5. `_select_high_value_discriminator()` called (line 587)
6. Questions selected from `related_findings` in consolidation.json

**File 3:** `src/data/patterns/consolidation.json` (lines 12-18)
```json
{
  "related_findings": [
    "air_bronchogram",
    "cavity",
    "ground_glass",
    "pleural_effusion",
    "pleural_thickening"
  ]
}
```

### Architecture Comparison

| Aspect | Reticulation | Ground Glass |
|--------|--------------|--------------|
| Questions defined in | characteristic_questions (JSON) | related_findings (JSON) + dynamic selection |
| Selection method | Direct from priority order | High-value discriminator ranking |
| Conditional logic | None (all 8 asked) | Yes (air_bronchogram only if consolidation present) |
| Actual code path | Lines 546-578 (`_get_next_characteristic_question`) | Lines 587-603 (`_select_high_value_discriminator`) |
| Status | Active | Active |

### OPEN QUESTION FOR DOCTOR

The method `_select_focal_ggc_question` is well-implemented with the correct consolidation→air_bronchogram pathway but is **never invoked**. Possible explanations:

1. ✅ Intentional — related_findings mechanism works well; method is unused backup
2. ⚠️ Incomplete — method should be wired up for Ground Glass focal routing
3. ❌ Dead code — should be removed

**Doctor should verify:** Is Ground Glass asking the right question sequence? If yes, keep as is. If questions are missing or out of order, activate `_select_focal_ggc_question`.

---

## 11. MULTITRACK ISOLATION RULES

**Critical for:** Save Another Finding, Add Another Finding workflows.

### Architecture

Each finding is processed independently:
- Finding 1 (Honeycombing) has `id="finding-001"`
- Finding 2 (Ground Glass) has `id="finding-002"`
- Backend processes **only** the active finding

### Enforcement Points

**1. Workflow Engine (src/core/workflow_engine.py lines 458-511)**
```python
for structured_finding in structured_findings:
    if getattr(structured_finding, "id", None) != active_finding_id:
        continue  # SKIP other findings
    # Process only active finding
```

**2. Question Engine (implicit)**
- Only processes characteristics and findings from active finding
- Does not see other findings' answered facts

**3. Frontend (src/frontend/app.js)**
- Must set `activeFindingId` for each request
- Must track answered facts per finding

### Test Validation

**Test B:** Multitrack isolation
- Track 1 asks Honeycombing questions
- User switches to Track 2 (Ground Glass)
- Track 2 MUST ask Ground Glass questions, NOT Honeycombing questions
- Questions must not bleed between tracks

**Expected result:**
- Track 1 completes with honeycombing findings
- Track 2 completes with ground glass findings
- Final report combines both findings correctly

---

## 12. AGENT WORK RULES (FROM CLAUDE.md)

### No Patch Without Evidence

Every agent claiming a bug must provide:
1. **FILE** — Exact path
2. **FUNCTION** — Exact function name
3. **LINE** — Exact line number(s)
4. **EVIDENCE** — Runtime output OR source code excerpt

Example (GOOD):
```
BUG: Reticulation asks "subpleural localization" twice.
FILE: src/core/question_engine.py
FUNCTION: get_next_question()
LINE: 561
EVIDENCE: target_feature = pattern_id (ALL reticulation questions use "reticulation" as key)
FIX: Change to target_feature = q_id
```

Example (BAD):
```
"The question engine probably has a bug in how it selects questions."
← No file, no function, no line, no evidence.
```

### Code Change Authority

**Clinical Logic Changes** (question ordering, diagnosis rules, report generation):
- ✅ Chief/Doctor approval required
- ✅ Must show evidence first
- ✅ Cannot be overridden by architecture

**Infrastructure Changes** (request parsing, error handling, logging):
- ✅ Top Coder can implement
- ✅ God Tester must validate

**Front-end Changes** (UI state, button handling, form validation):
- ✅ Top Coder can implement
- ✅ Must not modify medical logic
- ✅ Must be tested visibly (headless FORBIDDEN)

### Pre-Patch Checklist

Before ANY code change:

- [ ] Verified git branch (main or approved baseline)
- [ ] Verified git commit (recent, no stale work)
- [ ] Identified exact file/function/line to change
- [ ] Showed evidence (screenshot, code excerpt, test output)
- [ ] Chief/Doctor approval (if clinical logic)
- [ ] Test plan drafted (what visible browser will show)

### Test Visibility Requirements

**MANDATORY:**
- ❌ NO headless browsers
- ❌ NO `nohup`, `&`, `> /dev/null`
- ❌ NO background processes
- ✅ Visible terminal windows with server startup messages
- ✅ Visible browser with slowMo: 1500 (1.5 sec per action)
- ✅ Video recording + screenshots of every interaction

---

## 13. DO NOT TOUCH WITHOUT EXPLICIT APPROVAL

These files/functions implement core medical logic. Changes require Chief/Doctor sign-off:

- `src/core/differential_engine.py` — Diagnosis ranking algorithm
- `src/core/syndrome_engine.py` — Syndrome detection (UIP, NSIP, HP, etc.)
- `src/core/report_engine.py` — Clinical report generation
- `src/data/rules/*.json` — Syndrome rules
- `frontend/app.js` — Global state management (location_state, selectedPattern, etc.)
- `src/core/workflow_engine.py` — Integration between engines (general edits OK; logic changes NOT OK)
- `active_finding_id` multitrack isolation logic — Critical for correctness

### Conditional: May Edit With Tests Passing

These can be edited if all tests pass afterward:
- Question priorities (reticulation.json, etc.)
- Question text (phrasing, Russian translation)
- Report phrases and templates
- Answer option labels

---

## 14. KNOWN CURRENT ISSUES

| Issue | Status | Impact | Next Step |
|-------|--------|--------|-----------|
| **Reticulation duplicate question** | 🔧 FIXED (patch pending validation) | User asked twice | Awaiting God Tester tests A-F |
| **Multitrack cross-contamination** | 🔧 FIXED (patch applied) | Track 1 questions bled to Track 2 | Awaiting validation in test B |
| **CORS 127.0.0.1 rejection** | ✅ FIXED | Frontend blocked by CORS | Patch applied to main.py |
| **Russian report text quality** | ⚠️ KNOWN | Clinical accuracy low | Requires radiologist review (future sprint) |
| **Localization phrases poor** | ⚠️ KNOWN | User confusion about location options | Requires UX improvement |
| **Technical labels visible** | ⚠️ KNOWN | IDs like "reticulation_subpleural" shown in report | Requires label mapping layer |
| **Playwright tests unreliable** | ⚠️ KNOWN | False positives/negatives | Use manual doctor validation as ground truth |
| **Ground Glass not documented** | ✅ FIXED | Architecture misunderstood | Architecture verified in this session |

---

## 15. NEXT SPRINTS (PLANNED)

### SPRINT 17: Reticulation Product-Ready

- [ ] Await God Tester final validation (tests A-F)
- [ ] If PASS: Commit multitrack isolation + semantic bridge patches
- [ ] If FAIL: Investigate specific failure, iterate
- [ ] Final: Reticulation marked PRODUCTION_READY

### SPRINT 18: Ground Glass Documentation

- [ ] Create ARCHITECTURE_MAP.md for Ground Glass (DONE — see section 10)
- [ ] Document _select_focal_ggo_question() method
- [ ] Verify all 3 Ground Glass questions in dynamic pathway
- [ ] Add Ground Glass clinical rules documentation

### SPRINT 19: Honeycombing Validation

- [ ] Manual doctor verification of Honeycombing workflow
- [ ] Document characteristic questions
- [ ] Create test cases (single-track + multitrack)

### SPRINT 20: Report Improvements

- [ ] Russian text quality pass (radiologist review)
- [ ] Technical label → clinical label mapping
- [ ] Report phrase consistency across patterns

### SPRINT 21: Full Clinical Council

- [ ] Define ideal question sets for all patterns
- [ ] Validate against real patient data (if available)
- [ ] Update architecture map with clinical decisions

---

## APPENDIX A: File Structure Reference

```
OGK-CT-Expert-Navigator/
├── frontend/
│   └── app.js                         ← UI state + request/response handling
├── src/
│   ├── api/
│   │   └── main.py                    ← /analyze endpoint
│   ├── core/
│   │   ├── question_engine.py         ← Question selection + target_feature rule
│   │   ├── workflow_engine.py         ← Semantic bridge + multitrack isolation
│   │   ├── differential_engine.py     ← Diagnosis ranking (DO NOT TOUCH)
│   │   ├── syndrome_engine.py         ← Syndrome detection (DO NOT TOUCH)
│   │   └── report_engine.py           ← Report generation (DO NOT TOUCH)
│   └── data/
│       └── patterns/
│           ├── reticulation.json      ← 8 characteristic questions (FINAL)
│           ├── honeycombing.json      ← characteristic questions
│           ├── ground_glass.json      ← core_questions (dynamic routing)
│           └── consolidation.json     ← core_questions + air_bronchogram logic
└── tests/
    └── e2e/
        ├── diagnostic-phase2-fresh-load.spec.ts
        ├── phase1-technical-validation.spec.ts
        ├── phase2-multitrack-simple.spec.ts
        └── phase2-multitrack-validation.spec.ts
```

---

## APPENDIX B: Semantic Bridge Mappings (v1)

These mappings are implemented in workflow_engine.py lines 458-490:

| Generic Finding (LocationEvidenceAdapter) | Pattern-Specific Finding | Used By |
|-----------|---------|---------|
| `bilateral_process` | `bilateral_distribution` | All patterns |
| `diffuse_process` | `diffuse_distribution` | All patterns |
| (reticulation) `subpleural_distribution` | `reticulation_subpleural` | Reticulation only |

**How to add more:** If a pattern needs additional generic→specific mappings, add condition in workflow_engine.py lines 470-490. Must be approved by Chief/Doctor.

---

## APPENDIX C: Clinical Facts Registry

**Purpose:** Track answered questions to prevent duplicates.

**Storage:** `registry_state.answered_facts` (list of strings)

**Format:** `{pattern_id}_{question_id}`

**Example:**
```json
{
  "answered_facts": [
    "reticulation_localization",
    "reticulation_distribution",
    "reticulation_severity"
  ]
}
```

**When updated:** After user answers each question, frontend adds fact to registry before calling /analyze again.

**When checked:** question_engine.get_next_question() skips any question whose ID is in answered_facts.

---

**End of Document**

Last updated: 2026-06-29  
Maintainer: Chief/Doctor  
Approved by: Clinical Council (implied)
