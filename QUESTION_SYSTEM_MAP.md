# Question System Map — Complete Reference

**Status:** Documentation only  
**Updated:** 2026-06-29  
**Authority:** Code inspection + clinical verification  

---

## PURPOSE

This document maps every mechanism that produces questions at runtime. Agents and doctors must understand where each question originates, which file/function creates it, and whether that mechanism is active.

---

## QUESTION-PRODUCING MECHANISMS SUMMARY

| Mechanism | Type | Active | Source File | Function | Line | Pattern(s) |
|-----------|------|--------|-------------|----------|------|-----------|
| **Characteristic Questions** | Static (JSON) | ✅ YES | `*.json` | `_get_next_characteristic_question()` | 1500 | Reticulation only |
| **Related Findings Tier** | Dynamic (Rules) | ✅ YES | question_engine.py | `_select_high_value_discriminator()` | 859 | All patterns |
| **Discriminating Questions** | Dynamic (Rules) | ✅ YES | question_engine.py | `_select_discriminating_question()` | 610 | All patterns |
| **Focal GGC Routing** | Dynamic (Unused) | ❌ NO | question_engine.py | `_select_focal_ggc_question()` | 114 | Ground Glass (dead code) |
| **Cavity Routing** | Dynamic (Active) | ✅ YES | question_engine.py | `_select_cavity_question()` | 187 | Cavity syndrome |
| **Inflammatory Routing** | Dynamic (Active) | ✅ YES | question_engine.py | `_select_inflammatory_question()` | 152 | Consolidation syndrome |
| **Location Questions** | Dynamic (Context) | ✅ YES | location_context.py | `_select_location_question()` | (varies) | Location context layer |

---

## TIER 1: LOCATION QUESTIONS

### Purpose
Establish anatomical context BEFORE asking pattern-specific questions.

### Source
`src/core/location_context.py` — LocationQuestionLibrary  
`src/core/question_engine.py` lines 503-508

### Runtime Flow
```python
# question_engine.py lines 503-508
# MUST collect location information for any finding before asking about characteristics
if current_findings:
    if not location_state.is_location_complete():
        location_q = self._select_location_question(location_state)
        if location_q:
            return location_q
```

### Questions Produced
- "Where is the finding located?" (laterality, distribution, extent)
- Asked before any pattern characteristics
- Repeats until location_state.is_location_complete() = True

### Active
✅ YES — Always enabled for any new finding

---

## TIER 2: PATTERN CHARACTERISTICS

### Mechanism A: characteristic_questions (Static JSON)

#### File Structure
Pattern JSON files can define `characteristic_questions` array:

```json
{
  "id": "reticulation",
  "characteristic_questions": [
    {
      "id": "reticulation_localization",
      "priority": 1,
      "question": "What is the localization?",
      "options": [...]
    },
    ...
  ]
}
```

#### Runtime Selection
**File:** `src/core/question_engine.py`  
**Function:** `_get_next_characteristic_question()`  
**Lines:** 1500-1531

**Code:**
```python
def _get_next_characteristic_question(self, pattern_id: str, state: Dict) -> Dict:
    """Get the next characteristic question to ask about a pattern."""
    if pattern_id not in self.patterns:
        return None

    pattern = self.patterns[pattern_id]
    char_questions = pattern.get("characteristic_questions", [])

    if not char_questions:
        # No characteristics defined, mark as complete
        state["is_complete"] = True
        return None

    answered = state.get("characteristics", {})

    # Find first unanswered question by priority
    for q in sorted(char_questions, key=lambda x: x.get("priority", 999)):
        q_id = q.get("id")
        if q_id not in answered:
            return q

    # All questions answered, mark as complete
    state["is_complete"] = True
    return None
```

#### Entry Point in Main Flow
**File:** `src/core/question_engine.py`  
**Function:** `get_next_question()`  
**Lines:** 536-578

**Code:**
```python
# ========== TIER 2: PATTERN CHARACTERISTICS ==========
# Only after location is known, ask about pattern-specific characteristics
incomplete_patterns = self._get_incomplete_patterns(pattern_state)

if incomplete_patterns:
    # Focus on first incomplete pattern
    pattern_id = incomplete_patterns[0]
    state = pattern_state[pattern_id]

    # Get next characteristic question using existing logic
    char_question = self._get_next_characteristic_question(pattern_id, state)

    if char_question:
        # Extract question fields
        q_id = char_question.get("id")
        # ... format and return question ...
        target_feature = q_id  # CRITICAL: Use question ID, not pattern ID
        return {
            "question": question_text,
            "target_feature": target_feature,
            "type": "characteristic",
            ...
        }
```

#### Which Patterns Use This
| Pattern | Has characteristic_questions | Count | Status |
|---------|------------------------------|-------|--------|
| Reticulation | ✅ YES | 8 questions | ✅ ACTIVE |
| Honeycombing | ❌ NO | 0 | Falls through to related_findings tier |
| Ground Glass | ❌ NO | 0 | Falls through to related_findings tier |
| Consolidation | ❌ NO | 0 | Falls through to related_findings tier |

#### Active in Runtime
✅ YES — Only for Reticulation at present

---

## TIER 2B: FOCAL SYNDROME ROUTING

### Purpose
When a focal syndrome is detected (halo, cavity, nodule, inflammation), use specialized question pathways before asking general pattern characteristics.

### Source
**File:** `src/core/question_engine.py`  
**Lines:** 510-535

### Code
```python
# ========== NEW: FOCAL SYNDROME ROUTING (Phase 6) ==========
# If focal syndrome detected, use specialized question pathways
if syndrome_result and syndrome_result.primary_syndrome in {
    "halo_sign_syndrome",
    "cavitary_syndrome",
    "localized_nodular_syndrome",
    "localized_inflammatory_syndrome"
}:
    focal_syndrome = syndrome_result.primary_syndrome
    print(f"[FOCAL ROUTING] Routing to {focal_syndrome}")

    focal_question = None

    if focal_syndrome == "halo_sign_syndrome":
        focal_question = self._select_halo_sign_question(current_findings, clinical_facts_registry)
    elif focal_syndrome == "cavitary_syndrome":
        focal_question = self._select_cavity_question(current_findings, clinical_facts_registry)
    elif focal_syndrome == "localized_nodular_syndrome":
        focal_question = self._select_nodular_question(current_findings, clinical_facts_registry)
    elif focal_syndrome == "localized_inflammatory_syndrome":
        focal_question = self._select_inflammatory_question(current_findings, clinical_facts_registry)

    if focal_question:
        return focal_question
```

### Sub-Mechanisms

#### HALO_SIGN_SYNDROME → _select_halo_sign_question()
**Lines:** (search for definition)  
**Active:** ✅ YES (when halo_sign_syndrome detected)

#### CAVITARY_SYNDROME → _select_cavity_question()
**Lines:** 187-221  
**Active:** ✅ YES (when cavitary_syndrome detected)  
**Candidates:** ["wall_thickness", "air_fluid_level", "tree_in_bud", "pleural_effusion"]  
**Logic:** Asks cavity-specific questions before general findings

#### LOCALIZED_NODULAR_SYNDROME → _select_nodular_question()
**Lines:** (search for definition)  
**Active:** ✅ YES (when nodular syndrome detected)

#### LOCALIZED_INFLAMMATORY_SYNDROME → _select_inflammatory_question()
**Lines:** 152-185  
**Active:** ✅ YES (when inflammatory syndrome detected)  
**Candidates:** ["air_bronchogram", "cavity", "pleural_effusion"]  
**Logic:** Asks consolidation-specific questions (air_bronchogram → cavity → effusion)

### DEAD CODE ALERT

#### FOCAL_GGC_QUESTION → _select_focal_ggc_question()
**Lines:** 114-150  
**Active:** ❌ NO — Method defined but never called  
**Candidates:** ["consolidation", "nodule", "cavity", "air_bronchogram", "halo_sign"]  
**Why not called:** Ground Glass would trigger "diffuse" classification, not focal syndrome  
**Note:** This method could be activated for Ground Glass focal cases but currently isn't wired up  
**Status:** Possible dead code OR intentional backup for future focal GGC pathway

---

## TIER 2C: HIGH-VALUE DISCRIMINATORS

### Purpose
After pattern characteristics, ask questions that best distinguish between possible diagnoses.

### Source
**File:** `src/core/question_engine.py`  
**Function:** `_select_high_value_discriminator()`  
**Lines:** 859-960

### Code
```python
# ========== TIER 2: HIGH-VALUE DISCRIMINATORS (NEW Phase 3) ==========
# PRIORITY 2: Evidence-based discriminator selection
if differential:
    high_value_q = self._select_high_value_discriminator(
        current_findings,
        differential,
        clinical_facts_registry
    )
    if high_value_q:
        target_feature = high_value_q.get("target_feature")

        # TASK 1: Check if already answered as negative
        if self._is_question_already_answered_as_negative(target_feature, current_findings):
            # Skip this question, continue searching
            pass
        elif self._is_question_allowed_by_syndrome(target_feature, syndrome_result):
            return high_value_q
```

### How It Works
1. Ranks all unknown findings by diagnostic value
2. Calculates which finding best distinguishes top diagnoses
3. Selects question about that finding
4. Checks if answer is already known (negative) — if so, skips
5. Checks if allowed by current syndrome — if suppressed, skips
6. Returns the question if passes all checks

### Questions Produced From
- **related_findings** arrays in pattern JSON
- From currently active pattern(s) and differential diagnoses
- Example: If ground_glass found, asks about findings from ground_glass.related_findings

### Active
✅ YES — Always active after pattern characteristics

---

## TIER 3: DISCRIMINATING QUESTIONS

### Purpose
Ask about findings that help discriminate between remaining differential diagnoses.

### Source
**File:** `src/core/question_engine.py`  
**Function:** `_select_discriminating_question()`  
**Lines:** 950-1040 (approximately)

### Entry Point
**Lines:** 607-636

```python
# PRIORITY 3a: DIFFERENTIAL-DRIVEN (if differential available)
if differential:
    discriminating_q = self._select_discriminating_question(
        current_findings,
        differential,
        pattern_state,
        clinical_facts_registry
    )
    if discriminating_q:
        target_feature = discriminating_q.get("target_feature")
        # ... check if allowed, etc ...
        if self._is_question_allowed_by_syndrome(target_feature, syndrome_result):
            return discriminating_q
```

### How It Works
1. Examines top differentials
2. Identifies findings that discriminate between them
3. Selects a question about a discriminating finding
4. Applies same filters (negative answer check, syndrome filter)

### Active
✅ YES — Always active when differential diagnoses exist

---

## TIER 3B: UNKNOWN RELATED FINDINGS

### Purpose
Ask about any remaining unknown findings from the current pattern(s).

### Source
**File:** `src/core/question_engine.py`  
**Function:** `_get_unknown_related_findings()`  
**Lines:** 962-1140 (approximately)

### Entry Point
**Lines:** 637-648

```python
# PRIORITY 3b: Ask about new/related findings (pattern-based)
unknown_findings = self._get_unknown_related_findings(current_findings)

if not unknown_findings:
    return {
        "question": "All patterns have been evaluated.",
        "target_feature": None,
        "type": "complete",
        "reason": "Diagnostic evaluation complete",
        "priority": "low",
        "allowed_answers": []
    }
```

### How It Works
1. For each known finding, collects its `related_findings`
2. Filters to only unknown findings
3. Ranks by diagnostic importance
4. Returns remaining findings as candidates
5. If no candidates, returns completion card

### Active
✅ YES — Always active as fallback

---

## PATTERN-BY-PATTERN BREAKDOWN

### RETICULATION

#### Questions Produced

| Question ID | Priority | Source | Mechanism | Lines |
|-----------|----------|--------|-----------|-------|
| reticulation_localization | 1 | reticulation.json | characteristic_questions | 40-68 |
| reticulation_distribution | 2 | reticulation.json | characteristic_questions | 70-98 |
| reticulation_symmetry | 3 | reticulation.json | characteristic_questions | 99-122 |
| reticulation_severity | 4 | reticulation.json | characteristic_questions | 123-145 |
| reticulation_architectural_distortion | 5 | reticulation.json | characteristic_questions | 147-165 |
| reticulation_traction_changes | 6 | reticulation.json | characteristic_questions | 166-189 |
| reticulation_ground_glass_association | 7 | reticulation.json | characteristic_questions | 190-208 |
| reticulation_honeycombing_association | 8 | reticulation.json | characteristic_questions | 209-227 |
| (any from related_findings) | N/A | High-value discriminators | If all 8 above answered | 859-960 |

#### Flow
```
1. Location questions → 2. Reticulation characteristics (priority 1-8) → 3. High-value discriminators → 4. Completion
```

#### Active Mechanisms
- ✅ characteristic_questions (8 questions, TIER 2)
- ✅ High-value discriminators (TIER 2C)
- ✅ Discriminating questions (TIER 3)
- ✅ Unknown related_findings (TIER 3B)

---

### GROUND GLASS

#### Questions Produced

| Question ID | Source | Mechanism | Lines | Status |
|-----------|--------|-----------|-------|--------|
| (none from JSON) | N/A | characteristic_questions | None | ground_glass.json has NO characteristic_questions |
| (from related_findings) | High-value discriminators | related_findings tier | 859-960 | ✅ ACTIVE |
| consolidation | related_findings | Discriminating questions | 610-636 | ✅ ACTIVE |
| air_bronchogram (if consolidation=yes) | consolidation.json | related_findings chain | 12-18 | ✅ ACTIVE |
| (any discriminators) | Differential-driven | Discriminators | 950-1040 | ✅ ACTIVE |

#### Flow
```
1. Location questions → 2. (no characteristics) → 3. High-value discriminators → 4. Discriminating questions → 5. Completion
```

#### Related Findings
From `ground_glass.json` lines 13-20:
```json
"related_findings": [
  "reticulation",
  "consolidation",
  "traction_bronchiectasis",
  "honeycombing",
  "air_trapping",
  "centrilobular_nodules"
]
```

#### Active Mechanisms
- ❌ characteristic_questions (NOT used)
- ✅ High-value discriminators (TIER 2C)
- ✅ Discriminating questions (TIER 3)
- ✅ Unknown related_findings (TIER 3B)
- ❌ Focal GGC routing (DEAD CODE — lines 114-150)

#### Doctor's Observation (Validated)
Ground Glass asks: consolidation → air_bronchogram (if consolidation present)

**Source:** Related findings from consolidation.json + discriminator logic (NOT from the unused _select_focal_ggc_question method)

---

### HONEYCOMBING

#### Questions Produced

| Question ID | Source | Mechanism | Status |
|-----------|--------|-----------|--------|
| (none from JSON) | N/A | characteristic_questions | honeycombing.json has NO characteristic_questions |
| (from related_findings) | High-value discriminators | related_findings tier | ✅ ACTIVE |
| traction_bronchiectasis | related_findings | Discriminating questions | ✅ ACTIVE |
| reticulation | related_findings | Discriminating questions | ✅ ACTIVE |

#### Related Findings
From `honeycombing.json` lines 12-16:
```json
"related_findings": [
  "traction_bronchiectasis",
  "reticulation",
  "ground_glass"
]
```

#### Flow
```
1. Location questions → 2. (no characteristics) → 3. High-value discriminators → 4. Discriminating questions → 5. Completion
```

#### Active Mechanisms
- ❌ characteristic_questions (NOT used)
- ✅ High-value discriminators (TIER 2C)
- ✅ Discriminating questions (TIER 3)
- ✅ Unknown related_findings (TIER 3B)

---

### CONSOLIDATION

#### Questions Produced

| Question ID | Source | Mechanism | Status |
|-----------|--------|-----------|--------|
| (none from JSON) | N/A | characteristic_questions | consolidation.json has NO characteristic_questions |
| (from related_findings) | High-value discriminators | related_findings tier | ✅ ACTIVE |
| air_bronchogram | related_findings + inflammatory routing | Inflammatory path (line 164) | ✅ ACTIVE |
| cavity | related_findings + inflammatory routing | Inflammatory path (line 164) | ✅ ACTIVE |
| pleural_effusion | related_findings + inflammatory routing | Inflammatory path (line 164) | ✅ ACTIVE |

#### Related Findings
From `consolidation.json` lines 12-18:
```json
"related_findings": [
  "air_bronchogram",
  "cavity",
  "ground_glass",
  "pleural_effusion",
  "pleural_thickening"
]
```

#### Flow
```
1. Location questions → 2. (no characteristics) → 3. Inflammatory syndrome routing → 4. High-value discriminators → 5. Discriminating questions → 6. Completion
```

#### Active Mechanisms
- ❌ characteristic_questions (NOT used)
- ✅ Inflammatory syndrome routing (TIER 2B) — line 152-185
- ✅ High-value discriminators (TIER 2C)
- ✅ Discriminating questions (TIER 3)

---

## QUESTION SELECTION DECISION TREE

```
┌─ START: Pattern Selected
│
├─ TIER 1: Location Questions
│  ├─ Is location complete?
│  │  ├─ NO → Ask location question
│  │  └─ YES → Continue
│  │
├─ TIER 2: Pattern Characteristics
│  ├─ Does pattern have characteristic_questions?
│  │  ├─ YES (Reticulation only)
│  │  │   ├─ All answered?
│  │  │   │  ├─ NO → Ask next characteristic by priority
│  │  │   │  └─ YES → Continue
│  │  │   │
│  │  └─ NO (Ground Glass, Honeycombing, Consolidation)
│  │      └─ Continue to next tier
│  │
├─ TIER 2B: Focal Syndrome Routing
│  ├─ Focal syndrome detected?
│  │  ├─ YES (halo/cavity/nodule/inflammatory)
│  │  │   ├─ Select focal-specific question
│  │  │   └─ Return it
│  │  └─ NO → Continue
│  │
├─ TIER 2C: High-Value Discriminators
│  ├─ Unknown findings exist?
│  │  ├─ YES → Select most discriminating finding
│  │  │   └─ Ask about it
│  │  └─ NO → Continue
│  │
├─ TIER 3: Discriminating Questions
│  ├─ Differential diagnoses exist?
│  │  ├─ YES → Find finding that discriminates them
│  │  │   └─ Ask about it
│  │  └─ NO → Continue
│  │
├─ TIER 3B: Unknown Related Findings
│  ├─ Remaining unknown findings?
│  │  ├─ YES → Ask about remaining findings
│  │  └─ NO → Return completion card
│  │
└─ END: Completion card or next question
```

---

## CRITICAL RULES

### Rule 1: target_feature Must Be Question ID

**Location:** question_engine.py line 562

```python
# WRONG: target_feature = pattern_id
characteristic["reticulation"] = value  # All answers overwrite

# CORRECT: target_feature = q_id
characteristic["reticulation_distribution"] = value  # Each question unique
```

**Why:** Frontend stores answers using target_feature as key. If key is pattern ID, only one answer survives.

### Rule 2: active_finding_id Isolation

**Location:** workflow_engine.py lines 463, 503

```python
for structured_finding in structured_findings:
    if getattr(structured_finding, "id", None) != active_finding_id:
        continue  # SKIP other findings
```

**Why:** Multitrack workflow (Add Another Finding) requires each finding to be processed in isolation. Without this filter, Track 1 findings contaminate Track 2 questions.

### Rule 3: Location Questions First

**Location:** question_engine.py lines 503-508

```python
if current_findings:
    if not location_state.is_location_complete():
        location_q = self._select_location_question(location_state)
        if location_q:
            return location_q
```

**Why:** Location context is TIER 1 priority. Must establish WHERE the finding is before asking WHAT it is.

### Rule 4: Syndrome Filtering

**Location:** question_engine.py lines 601, 632, 635

```python
if self._is_question_allowed_by_syndrome(target_feature, syndrome_result):
    return high_value_q
```

**Why:** Some syndromes suppress certain questions. Example: UIP syndrome suppresses nodule questions.

---

## TESTING QUESTION TIERS

### How to Verify Reticulation (characteristic_questions path)
1. Select Reticulation pattern
2. Expect questions in order: localization → distribution → symmetry → severity → distortion → traction → GG → honeycombing
3. If any question skipped: bug in priority logic or marked as complete

### How to Verify Ground Glass (related_findings path)
1. Select Ground Glass pattern
2. Expect: location questions → consolidation question (high-value discriminator)
3. If consolidation=YES: expect air_bronchogram question next (from discriminating tier)
4. If questions wrong order or consolidation missing: check related_findings logic

### How to Verify Honeycombing (related_findings path)
1. Select Honeycombing pattern
2. Expect: location questions → traction_bronchiectasis or reticulation question
3. If no questions asked: check related_findings in honeycombing.json

---

## DEAD CODE & FUTURE WORK

### Unused Method: _select_focal_ggc_question()
- **Status:** Defined but never called
- **Location:** question_engine.py lines 114-150
- **Why not called:** Ground Glass routing doesn't trigger focal syndrome path
- **Should be removed?** TBD by Doctor
- **Could be activated if:** Ground Glass focal cases need special routing

---

## APPENDIX: Related Findings Files

### reticulation.json
```json
"related_findings": [
  "traction_bronchiectasis",
  "honeycombing",
  "air_trapping",
  "ground_glass"
]
```

### ground_glass.json
```json
"related_findings": [
  "reticulation",
  "consolidation",
  "traction_bronchiectasis",
  "honeycombing",
  "air_trapping",
  "centrilobular_nodules"
]
```

### honeycombing.json
```json
"related_findings": [
  "traction_bronchiectasis",
  "reticulation",
  "ground_glass"
]
```

### consolidation.json
```json
"related_findings": [
  "air_bronchogram",
  "cavity",
  "ground_glass",
  "pleural_effusion",
  "pleural_thickening"
]
```

---

**End of Document**

Last updated: 2026-06-29  
Maintained by: Code inspection  
Authority: Clinical verification required for accuracy claims  
