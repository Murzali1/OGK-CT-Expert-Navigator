# ARCHITECTURE_MAP Audit Report

**Date:** 2026-06-29  
**Auditor:** Code Inspection  
**Scope:** Verify ARCHITECTURE_MAP.md claims against source code

---

## AUDIT RESULTS SUMMARY

| Category | Status | Issues |
|----------|--------|--------|
| **Ground Glass Architecture** | PARTIALLY_VERIFIED | Method name error; actual routing via related_findings |
| **Reticulation Architecture** | VERIFIED | ✅ 8 characteristic_questions in JSON |
| **Honeycombing Architecture** | WRONG | Has NO characteristic_questions (claims VERIFIED) |
| **target_feature Rule** | VERIFIED | ✅ Line 562: `target_feature = q_id` confirmed |
| **active_finding_id Isolation** | VERIFIED | ✅ Lines 463, 503 in workflow_engine.py |
| **Semantic Bridge** | VERIFIED | ✅ Lines 458-494 in workflow_engine.py |
| **Characteristic Extraction** | VERIFIED | ✅ Lines 496-520 in workflow_engine.py |
| **CORS Configuration** | VERIFIED | ✅ Both localhost and 127.0.0.1:8080 |
| **Frontend Defensive Patch** | VERIFIED | ✅ Lines 876-879 check questionHtml && hasAnswerButtons |

---

## DETAILED AUDIT FINDINGS

### 1. GROUND GLASS ARCHITECTURE

**ARCHITECTURE_MAP Claim (Section 10):**
```
Ground Glass uses DYNAMIC ROUTING via _select_focal_ggo_question() (lines 119-150)
Pathway: consolidation → nodule → cavity → air_bronchogram → halo
```

**Audit Result:** ⚠️ PARTIALLY_VERIFIED

**Findings:**

| Claim | File | Function | Line | Status | Note |
|-------|------|----------|------|--------|------|
| Method exists | `question_engine.py` | `_select_focal_ggc_question` | 114 | ✅ EXISTS | Method name is **_select_focal_GGC_question**, not _select_focal_GGO_question |
| Pathway candidates | `question_engine.py` | `_select_focal_ggc_question` | 126 | ✅ CORRECT | candidates = ["consolidation", "nodule", "cavity", "air_bronchogram", "halo_sign"] |
| Method is called | `question_engine.py` | `get_next_question` | 510-535 | ❌ NOT CALLED | Method is defined but **never invoked** in main logic |

**Correction Needed:**
- Method name: `_select_focal_ggc_question` (not `_select_focal_ggo_question`)
- **Critical:** This method is NOT called in the main workflow
- Actual Ground Glass questions come from:
  - `_get_incomplete_patterns()` → `_get_next_characteristic_question()` (but ground_glass.json has NO characteristic_questions)
  - Falls through to `_select_high_value_discriminator()` → asks about related_findings (line 587)
  - Or `_select_discriminating_question()` (line 610)

**Source Evidence:**
```python
# question_engine.py line 113-150: Method defined but UNUSED
def _select_focal_ggc_question(self, findings_set, registry):
    candidates = ["consolidation", "nodule", "cavity", "air_bronchogram", "halo_sign"]
    # ... logic ...

# question_engine.py line 510-535: Only cavitary_syndrome and inflammatory_syndrome route to focal methods
if syndrome_result.primary_syndrome in {...}:
    if focal_syndrome == "cavitary_syndrome":
        focal_question = self._select_cavity_question(...)  # Called
    elif focal_syndrome == "localized_inflammatory_syndrome":
        focal_question = self._select_inflammatory_question(...)  # Called
    # Ground glass pattern NOT routed here
```

**Recommendation:**
Update ARCHITECTURE_MAP Section 10 to clarify:
- Ground Glass questions come from `related_findings` mechanism
- `_select_focal_ggc_question` method is defined but currently unused
- Doctor should verify if this is intentional or if method should be activated

---

### 2. RETICULATION ARCHITECTURE

**ARCHITECTURE_MAP Claim (Section 2, 9, and Appendix C):**
```
Reticulation has 8 characteristic_questions with priorities 1-8
Removed: reticulation_extent (was priority 3)
```

**Audit Result:** ✅ VERIFIED

**Findings:**

| Claim | File | Field | Status |
|-------|------|-------|--------|
| Has characteristic_questions | `reticulation.json` | line 40 | ✅ YES |
| Exactly 8 questions | `reticulation.json` | lines 41-228 | ✅ YES (priorities 1-8) |
| No extent question | `reticulation.json` | full scan | ✅ CONFIRMED (not present) |

**Questions Verified:**
1. reticulation_localization (priority 1)
2. reticulation_distribution (priority 2)
3. reticulation_symmetry (priority 3)
4. reticulation_severity (priority 4)
5. reticulation_architectural_distortion (priority 5)
6. reticulation_traction_changes (priority 6)
7. reticulation_ground_glass_association (priority 7)
8. reticulation_honeycombing_association (priority 8)

**Source Evidence:**
```json
// reticulation.json lines 40-228
"characteristic_questions": [
  { "id": "reticulation_localization", "priority": 1 },
  { "id": "reticulation_distribution", "priority": 2 },
  ...
  { "id": "reticulation_honeycombing_association", "priority": 8 }
]
```

---

### 3. HONEYCOMBING ARCHITECTURE

**ARCHITECTURE_MAP Claim (Section 8):**
```
Honeycombing pattern uses characteristic_questions (static array)
```

**Audit Result:** ❌ WRONG

**Findings:**

| Claim | File | Status | Actual |
|-------|------|--------|--------|
| Has characteristic_questions | `honeycombing.json` | ❌ NO | Has NO characteristic_questions |
| Uses core_questions | `honeycombing.json` | ✅ YES | core_questions: ["focal_vs_multifocal_vs_diffuse", "subpleural_vs_central", "upper_vs_mid_vs_lower_predominance", ...] |

**Source Evidence:**
```json
// honeycombing.json lines 1-35
{
  "id": "honeycombing",
  "core_questions": [
    "focal_vs_multifocal_vs_diffuse",
    "subpleural_vs_central",
    "upper_vs_mid_vs_lower_predominance",
    "traction_bronchiectasis",
    "reticulation"
  ]
  // Note: NO "characteristic_questions" field
}
```

**Correction Needed:**
Update ARCHITECTURE_MAP Section 8:
- Honeycombing uses `core_questions`, NOT characteristic_questions
- Same as Ground Glass and Consolidation
- Questions asked via related_findings mechanism

---

### 4. TARGET_FEATURE RULE (Lines 561-562)

**ARCHITECTURE_MAP Claim (Section 7):**
```
target_feature must be question_id, not pattern_id
Lines 559-562: Comments explain why pattern_id caused duplicates
```

**Audit Result:** ✅ VERIFIED

**Source Evidence:**
```python
# question_engine.py lines 559-562
# Target feature must be the question ID to enable per-question storage
# Frontend uses target_feature as the key in characteristics object
# Using pattern_id caused all reticulation answers to overwrite each other
target_feature = q_id
```

**Additional Context:** This is correct. Using `pattern_id` as the key would cause all reticulation questions to share the same storage key (characteristic["reticulation"]), causing overwrites.

---

### 5. ACTIVE_FINDING_ID ISOLATION (Multitrack)

**ARCHITECTURE_MAP Claim (Sections 6, 11):**
```
Lines 463, 503: Filter loop with active_finding_id check
Only process findings where: if getattr(structured_finding, "id", None) != active_finding_id: continue
```

**Audit Result:** ✅ VERIFIED

**Source Evidence:**

**Semantic Bridge (lines 460-464):**
```python
if structured_findings and active_finding_id:
    for structured_finding in structured_findings:
        # Only process the active finding (multitrack isolation)
        if getattr(structured_finding, "id", None) != active_finding_id:
            continue  # SKIP other findings
```

**Session Answer Extraction (lines 500-504):**
```python
if structured_findings and active_finding_id:
    for structured_finding in structured_findings:
        # Only process the active finding (multitrack isolation)
        if getattr(structured_finding, "id", None) != active_finding_id:
            continue  # SKIP other findings
```

**Both patches are in place.** Multitrack isolation is correctly implemented.

---

### 6. SEMANTIC BRIDGE (Lines 458-494)

**ARCHITECTURE_MAP Claim (Section 6):**
```
Transform generic location findings to pattern-specific findings
Map: bilateral_process → bilateral_distribution
Map: diffuse_process → diffuse_distribution
Map: reticulation + subpleural_distribution → reticulation_subpleural
```

**Audit Result:** ✅ VERIFIED

**Source Evidence:**
```python
# workflow_engine.py lines 484-491
if "bilateral_process" in derived_findings:
    transformed_findings.add("bilateral_distribution")
if "diffuse_process" in derived_findings:
    transformed_findings.add("diffuse_distribution")

# Map reticulation-specific localization findings
if pattern == "reticulation" and "subpleural_distribution" in derived_findings:
    transformed_findings.add("reticulation_subpleural")
```

**All three mappings are present and correct.**

---

### 7. CHARACTERISTIC EXTRACTION (Lines 496-520)

**ARCHITECTURE_MAP Claim (Section 6):**
```
Extract characteristics from structured_findings
Handle both dict and direct values
Register in Clinical Facts Registry
Filter by active_finding_id
```

**Audit Result:** ✅ VERIFIED

**Source Evidence:**
```python
# workflow_engine.py lines 496-520
# SESSION ANSWER EXTRACTION: Convert characteristics to findings
# MULTITRACK ISOLATION: Process ONLY the active finding, not all findings
if structured_findings and active_finding_id:
    for structured_finding in structured_findings:
        if getattr(structured_finding, "id", None) != active_finding_id:
            continue

        characteristics = getattr(structured_finding, "characteristics", None)
        if characteristics:
            for feature, char_data in characteristics.items():
                # Extract value from characteristic data
                if isinstance(char_data, dict):
                    value = char_data.get("value")
                else:
                    value = char_data

                if value:
                    findings.add(value)
                    registry.register_findings({value}, source="characteristics")
```

**All aspects verified.**

---

### 8. PATTERN CONFIG: _get_next_characteristic_question()

**ARCHITECTURE_MAP Claim (Section 8):**
```
Each pattern config specifies where questions come from
Reticulation: characteristic_questions (static array in JSON)
Ground Glass: core_questions + dynamic routing
Honeycombing: characteristic_questions (static array in JSON)
```

**Audit Result:** ⚠️ PARTIALLY_CORRECT

**Actual Implementation:**
```python
# question_engine.py lines 1514-1519
def _get_next_characteristic_question(self, pattern_id: str, state: Dict) -> Dict:
    pattern = self.patterns[pattern_id]
    char_questions = pattern.get("characteristic_questions", [])
    
    if not char_questions:
        # No characteristics defined, mark as complete
        state["is_complete"] = True
        return None
```

**This means:**
- If a pattern has NO characteristic_questions → immediately marks pattern as "complete" and returns None
- Questions then come from other tiers: `_select_high_value_discriminator()` and `_select_discriminating_question()`
- These methods ask about `related_findings` defined in the pattern JSON

**Correction Needed:**
- Reticulation: ✅ CORRECT (has characteristic_questions)
- Ground Glass: ⚠️ MISLEADING (has NO characteristic_questions; questions come from related_findings tier)
- Honeycombing: ⚠️ MISLEADING (has NO characteristic_questions; questions come from related_findings tier)

---

### 9. CORS CONFIGURATION

**ARCHITECTURE_MAP Claim (Section 5):**
```
Must include both:
  - "http://localhost:8080"
  - "http://127.0.0.1:8080"
```

**Audit Result:** ✅ VERIFIED

**Source Evidence:**
```python
# src/api/main.py line 29
allow_origins=["http://localhost:8080", "http://127.0.0.1:8080"],
```

**Both endpoints are configured.**

---

### 10. FRONTEND DEFENSIVE PATCH

**ARCHITECTURE_MAP Claim (Section 4):**
```
Lines 869-883: Defensive patch - only call attachAnswerButtonListeners() when questionHtml && hasAnswerButtons
Prevents calling handlers when no buttons exist
```

**Audit Result:** ✅ VERIFIED

**Source Evidence:**
```javascript
// frontend/app.js lines 876-879
if (questionHtml && hasAnswerButtons) {
    // Only attach handlers if we actually created button elements
    resultsElements.nextQuestion.innerHTML = questionHtml;
    attachAnswerButtonListeners();
```

**Defensive check is in place.**

---

### 11. LocationEvidenceAdapter

**ARCHITECTURE_MAP Claim (Section 3, 6):**
```
LocationEvidenceAdapter produces generic findings: bilateral_process, diffuse_process
Semantic bridge transforms these to pattern-specific findings
```

**Audit Result:** ✅ VERIFIED (Class exists and is used)

**Source Evidence:**
```python
# workflow_engine.py line 48
self.location_evidence_adapter = LocationEvidenceAdapter()

# workflow_engine.py line 475-476
derived_findings = self.location_evidence_adapter.convert_to_evidence_findings(
    location_context_dict
)
```

**LocationEvidenceAdapter is instantiated and called. Outputs are transformed by semantic bridge.**

---

## SUMMARY OF CORRECTIONS NEEDED

### CRITICAL (Must Fix)

1. **Section 10 - Ground Glass Architecture**
   - ❌ Method name: Change `_select_focal_ggo_question` → `_select_focal_ggc_question`
   - ❌ Clarify: Method is defined but **not called** in main workflow
   - ❌ Clarify: Ground Glass questions come from `related_findings` tier, not from this method

### IMPORTANT (Should Fix)

2. **Section 8 - Pattern Config Map**
   - ❌ Change Honeycombing: "characteristic_questions" → "core_questions (dynamic routing)"
   - ⚠️ Clarify that patterns without characteristic_questions fall through to related_findings tier

3. **Section 10 - Ground Glass Definition**
   - ⚠️ Add note: "Uses core_questions + related_findings mechanism, not characteristic_questions"
   - ⚠️ Add note: "Doctor should verify if _select_focal_ggc_question should be activated"

### MINOR (Nice to Have)

4. **Appendix C - Clinical Facts Registry**
   - Consider documenting actual flow: how registry prevents duplicates across tiers

---

## QUESTIONS FOR DOCTOR/CHIEF

1. **Is `_select_focal_ggc_question` intentionally unused?** The method is defined with the right consolidation→air_bronchogram pathway, but it's never called. Should it be activated for Ground Glass, or is the current related_findings mechanism sufficient?

2. **Are Honeycombing and Ground Glass producing the correct questions?** Both patterns have NO characteristic_questions but have core_questions. Questions come from related_findings tier. Is this the intended architecture, or should these patterns have characteristic_questions defined?

3. **Should ARCHITECTURE_MAP document the full question selection tiers?** Currently:
   - TIER 1: Location questions
   - TIER 2: Pattern characteristics (ONLY if characteristic_questions exist)
   - TIER 2: Focal syndrome routing (if applicable)
   - TIER 2: High-value discriminators
   - TIER 3: Discriminating questions
   - TIER 3: Unknown related findings

---

## AUDIT CONCLUSION

**ARCHITECTURE_MAP is mostly accurate but has:**
- ✅ Correct target_feature rule verification
- ✅ Correct multitrack isolation implementation
- ✅ Correct semantic bridge implementation
- ⚠️ Incomplete/misleading characterization of Ground Glass and Honeycombing question sources
- ❌ Wrong method name and missing context about _select_focal_ggc_question

**Recommended Actions:**
1. Fix Ground Glass section (method name + clarification)
2. Fix Honeycombing section (characteristic_questions claim)
3. Add questions for Doctor about intentional design decisions
4. Do NOT modify code based on audit — await Chief approval for architecture changes

