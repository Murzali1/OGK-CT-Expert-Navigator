# CORE RULES — DO NOT BREAK

**Status:** ENFORCED  
**Effective From:** Phase 1–5 Checkpoint  
**Violation Consequence:** Full regression test suite must pass before merging

---

## Rule 1: No Related-Finding Checklist Behavior

### The Rule
DO NOT ask "related findings" without checking if a high-value discriminator exists

### What This Means
❌ **WRONG:**
```python
# Ask pleural_effusion just because it's "related" to ILD
question = _get_unknown_related_findings(current_findings)
return question
```

✅ **RIGHT:**
```python
# Check discriminators FIRST
if differential:
    high_value_q = _select_high_value_discriminator(...)
    if high_value_q:
        return high_value_q

# Only then ask related findings (if no good discriminators)
```

### Code Location to Protect
`src/core/question_engine.py` - `select_next_question()` method
- Priority 2 (High-Value Discriminators) MUST come before Priority 3 (Related Findings)
- Line ~175: `_select_high_value_discriminator()` called FIRST
- Line ~197: `_get_unknown_related_findings()` called LAST

### If You Break It
- Scenario 6 (Ambiguous ILD) will fail
- Questions will not target diagnosis uncertainty
- System reverts to checklist behavior
- All 7 clinical scenarios will fail

---

## Rule 2: Never Ask Questions Without Diagnostic Value

### The Rule
Each question asked must discriminate between competing diagnoses

### What This Means
❌ **WRONG:**
```python
# Ask about pleural_effusion when diagnosing between UIP and HP
# (pleural_effusion has DV=0, doesn't discriminate them)
```

✅ **RIGHT:**
```python
# Ask about air_trapping when diagnosing between UIP and HP
# (air_trapping has DV=18, strong discriminator)
```

### Diagnostic Value Thresholds
- **Pathognomonic (≥15):** Only question needed (honeycombing, traction, cavitation)
- **Very High (10–14):** Ask before high questions (air_trapping, mosaic_attenuation)
- **High (5–9):** Ask for detail (centrilobular_nodules, subpleural_sparing)
- **Zero (0):** Never ask for discrimination (do NOT ask these)

### Code Location
`src/core/diagnostic_value_calculator.py`
- Maintain accurate DV scores for all features
- If scores change, update all diagnoses consistently

### If You Break It
- Phase 3 discriminator tests will fail
- Questions will be irrelevant to diagnosis
- System asks about unrelated findings

---

## Rule 3: Workflow Completion Requires Sufficiency OR Lock

### The Rule
DO NOT complete workflow unless:
1. Diagnostic sufficiency ≥ 0.65, OR
2. Diagnostic lock is activated

### What This Means
❌ **WRONG:**
```python
# Complete workflow just because we asked all questions
if no_more_questions:
    return {"type": "complete"}
```

✅ **RIGHT:**
```python
# Complete when sufficient OR locked
should_complete, reason = diagnostic_lock_engine.should_complete_workflow(
    scores, answered, findings, sufficiency_sufficient
)

if should_complete:
    return {"type": "complete"}
```

### Completion Criteria
```python
Complete if:
  (diagnostic_sufficiency.sufficient ≥ 0.65)  OR
  (diagnostic_lock.locked = True)
```

### Code Location
`src/core/workflow_engine.py` - `execute_workflow()` method
`src/core/question_engine.py` - `select_next_question()` method

### If You Break It
- Scenario 6 (Ambiguous ILD) will complete prematurely
- System lacks sufficient evidence for diagnosis
- False confidence in incorrect diagnosis

---

## Rule 4: Evidence Weights Must Be Consistent

### The Rule
DO NOT create contradictory evidence weights

### What This Means
❌ **WRONG:**
```python
"probable_uip": {
    "supporting": {
        "honeycombing": 10,      # Supports UIP
    },
    "opposing": {
        "honeycombing": -8,      # Contradicts above ❌
    }
}
```

✅ **RIGHT:**
```python
"probable_uip": {
    "supporting": {
        "honeycombing": 10,      # Supports UIP
    },
    "opposing": {
        "air_trapping": -8,      # Opposes UIP (not honeycombing)
    }
}
```

### Rules
- No feature can appear in BOTH supporting AND opposing for same diagnosis
- Same feature can have OPPOSITE weights in different diagnoses
- All 5 diagnoses must be kept in sync

### Code Location
`src/core/diagnostic_evidence_map.py`
- DIAGNOSTIC_EVIDENCE_MAP dict
- Check: No duplicates across supporting + opposing

### If You Break It
- Evidence scoring tests will fail
- Differential ranking will be inaccurate
- Lock gap calculations will be wrong

---

## Rule 5: Question Priority Order (TIER 1–4) Is LOCKED

### The Rule
```
TIER 1: LocationContext (if incomplete)
  └─ Must complete location questions FIRST

TIER 2: Pattern Characteristics (if incomplete)
  └─ Must characterize pattern details SECOND

TIER 3: High-Value Discriminators (if competing diagnoses)
  └─ Must select BEFORE related findings

TIER 4: Related Findings (only if no discriminators)
  └─ Last resort (avoid checklist behavior)
```

### Why
- **Location:** Mandatory foundational metadata (UIP vs post-inflammatory depends on location)
- **Characteristics:** Define the pattern being diagnosed
- **Discriminators:** Evidence-based, target diagnosis uncertainty
- **Related Findings:** Checklist (bad); only use as fallback

### Code Location
`src/core/question_engine.py` - `select_next_question()` method
- Lines ~135–142: TIER 1 (LocationContext)
- Lines ~144–170: TIER 2 (Characteristics)
- Lines ~172–182: TIER 3 (Discriminators)
- Lines ~184–236: TIER 4 (Related Findings)

### If You Break It
- Questions will be asked out of order
- System reverts to checklist behavior
- Scenario 6 will fail
- All 7 clinical scenarios will fail

---

## Rule 6: New Diagnoses Require Complete Setup

### The Rule
DO NOT add a diagnosis unless:
1. ✅ Evidence weights in `diagnostic_evidence_map.py`
2. ✅ Discriminators for each existing diagnosis pair
3. ✅ Sufficiency profile in `diagnostic_sufficiency_engine.py`
4. ✅ At least 1 clinical scenario testing it
5. ✅ All 197+ tests passing

### Example: Adding Sarcoidosis
```python
# Step 1: Evidence weights
DIAGNOSTIC_EVIDENCE_MAP["sarcoidosis"] = {
    "supporting": {
        "hilar_lymphadenopathy": 10,
        "centrilobular_nodules": 8,
    },
    "opposing": {
        "honeycombing": -8,
        "traction_bronchiectasis": -9,
    }
}

# Step 2: Discriminators for all pairs
DIAGNOSIS_PAIR_DISCRIMINATORS[("probable_uip", "sarcoidosis")] = [...]
DIAGNOSIS_PAIR_DISCRIMINATORS[("fibrotic_hp", "sarcoidosis")] = [...]
DIAGNOSIS_PAIR_DISCRIMINATORS[("fibrotic_nsip", "sarcoidosis")] = [...]
# ... etc for all existing diagnoses

# Step 3: Sufficiency profile
SUFFICIENCY_PROFILES["sarcoidosis"] = DiagnosticSufficiencyProfile(
    required_features={"hilar_lymphadenopathy", ...},
    strong_support_features={...},
    critical_exclusion_features={...}
)

# Step 4: Clinical scenario
def test_scenario_8_sarcoidosis():
    findings = {...}
    result = workflow.execute_workflow(findings)
    assert result["differential"]["primary_candidate"] == "sarcoidosis"
    assert result["diagnostic_sufficiency"]["sufficient"] is True

# Step 5: Verify all 197+ tests pass
pytest tests/ -v  # Must: PASS
```

### If You Break It
- Evidence weights missing → inconsistent scoring
- Discriminators missing → can't distinguish from others
- Sufficiency profile missing → can't know when to complete
- No scenario testing → feature not regression-verified

---

## Rule 7: Location Is TIER 1 Priority

### The Rule
DO NOT skip location questions before asking about pattern characteristics

### What This Means
❌ **WRONG:**
```python
# Ask about honeycombing WITHOUT knowing location first
if incomplete_patterns:
    return next_characteristic_question()  # Without checking location
```

✅ **RIGHT:**
```python
# Check location FIRST
if location_state and not location_state.is_location_complete():
    return _select_location_question()

# Only then ask characteristics
if incomplete_patterns:
    return next_characteristic_question()
```

### Why
- UIP + upper lobe ≠ UIP + lower lobe (distribution matters)
- Same finding in different locations = different diagnoses
- Location fundamentally changes interpretation

### Code Location
`src/core/question_engine.py` - `select_next_question()` method
- Lines ~135–142: TIER 1 location check comes FIRST
- Must run before any characteristics are asked

### If You Break It
- System diagnoses WITHOUT spatial context
- Post-inflammatory vs UIP confusion
- HP distribution patterns ignored
- Clinical scenarios will fail

---

## Rule 8: No Raw Feature IDs in Reports

### The Rule
DO NOT let raw feature IDs appear in clinical reports

### What This Means
❌ **WRONG:**
```
Findings: ground_glass_predominance, reticulation, air_trapping
```

✅ **RIGHT:**
```
Findings:
- Матовое стекло с преобладанием в нижних долях
- Ретикулярные изменения
- Признаки воздушного тренда
```

### Implementation
- Use `clinical_terminology.py` for translations
- All feature IDs MUST map to clinical language
- Russian translation MUST use professional radiological terms

### Code Location
`src/core/report_engine.py` - `_generate_diagnostic_justification()`
- MUST use `clinical_terminology.get_clinical_description()`
- NEVER use raw feature ID directly

### If You Break It
- Reports show technical IDs instead of clinical language
- Not acceptable for clinician use
- Report validation tests will fail

---

## Rule 9: Sufficiency Threshold (0.65) Is LOCKED

### The Rule
DO NOT change confidence thresholds without:
1. ✅ Understanding clinical impact
2. ✅ Running full regression test suite
3. ✅ Verifying all 7 clinical scenarios pass
4. ✅ Documentation explaining change

### Current Thresholds
```python
confidence_threshold = 0.65  # All diagnoses
```

**This means:**
- All required features + 0 support → 0.70 → SUFFICIENT
- All required features + strong support → 0.75+ → SUFFICIENT
- Missing required features → <0.65 → INSUFFICIENT

### Why 0.65?
- Clinical judgment: allows moderate confidence
- Prevents premature termination with incomplete data
- Conservative approach: asks more questions if uncertain
- Verified in all 7 clinical scenarios

### If You Change It
```python
# ❌ threshold = 0.75 (TOO HIGH)
→ Scenario 1 (Typical UIP) fails (requires more features than clinically necessary)
→ Scenario 4 (Scar) fails (too conservative)

# ❌ threshold = 0.50 (TOO LOW)
→ Scenario 6 (Ambiguous) completes prematurely (false confidence)
→ System diagnoses with insufficient evidence
```

### Code Location
`src/core/diagnostic_sufficiency_engine.py`
- Line ~: `confidence_threshold = 0.65`
- Line ~: Confidence calculation formula

---

## Rule 10: All Core Changes Require Clinical Verification

### The Rule
ANY change to diagnostic core files:
- `diagnostic_evidence_engine.py`
- `diagnostic_evidence_map.py`
- `diagnostic_value_calculator.py`
- `diagnostic_discriminators.py`
- `diagnostic_sufficiency_engine.py`
- `question_engine.py` (priority changes)
- `diagnostic_lock_engine.py`

MUST pass:
```bash
pytest tests/test_clinical_scenarios_ild.py -v  # 7/7 must pass
pytest tests/ -v                                 # 197/197 must pass
```

### Why
- Core files affect diagnosis accuracy
- Changes impact all workflows
- Clinical scenarios are ground truth
- Regression prevents silent failures

### Commit Gate
```
Before committing changes to core files:

1. Run: pytest tests/test_clinical_scenarios_ild.py -v
   Expected: 7/7 PASS

2. Run: pytest tests/ -v
   Expected: 197/197 PASS

3. If EITHER fails: FIX YOUR CODE, don't weaken tests

4. Commit with message referencing which scenarios verified the change
```

### If You Break It
- One or more scenarios will fail
- Regression caught automatically
- PR rejected until all pass

---

## Violation Detection & Response

### Automated Checks (CI/CD)
```bash
# These WILL catch violations:
pytest tests/test_clinical_scenarios_ild.py -v

# Specific modules:
pytest tests/test_phase_3_discriminators.py -v      # Question priority
pytest tests/test_phase_4_sufficiency.py -v         # Sufficiency thresholds
pytest tests/test_diagnostic_evidence_engine.py -v  # Evidence scoring
pytest tests/test_phase_5_integration_api.py -v     # Lock integration
```

### Manual Code Review (Before Merge)
1. ✅ Read changes in `diagnostic_evidence_map.py` — weights make sense?
2. ✅ Check `diagnostic_discriminators.py` — all pairs covered?
3. ✅ Verify tests exist and pass
4. ✅ Run clinical scenarios: `pytest tests/test_clinical_scenarios_ild.py -v`
5. ✅ Run full suite: `pytest tests/ -v`

---

## What Violations Look Like

| Violation | Test Failure | Impact |
|-----------|--------------|--------|
| Priority order changed | test_phase_3_discriminators.py fails | Asks wrong questions in wrong order |
| Related findings without DV check | test_scenario_6_ambiguous_ild fails | Checklist behavior returns |
| Evidence weights wrong | test_diagnostic_evidence_engine.py fails | Differential inaccurate |
| Discriminators missing | test_phase_3_discriminators.py fails | Can't distinguish diagnoses |
| Sufficiency threshold changed | test_clinical_scenarios_ild.py fails | Premature or late completion |
| Raw IDs in reports | Manual review fails | Clinical report unusable |
| Location skipped | test_clinical_scenarios_ild.py fails | Diagnosis without spatial context |
| Core files change | test_clinical_scenarios_ild.py fails | Regression detected |

---

## Enforcement

**Who:** Code reviewer (human)  
**When:** Before merging to main  
**How:** Run commands below, verify all pass

```bash
# Non-negotiable (clinical ground truth)
pytest tests/test_clinical_scenarios_ild.py -v

# Must pass (full regression)
pytest tests/ -v

# Both must show: ✅ PASSED
```

**If Violated:**
- ❌ Reject PR
- 📝 Explain which rule(s) broken
- 🔧 Ask developer to fix code (not tests)
- ✅ Re-check when resubmitted

---

## Exceptions

**There are NO exceptions to these rules.**

If you believe a rule should change:
1. 📋 Document why in a GitHub issue
2. 💡 Propose the change with clinical justification
3. ✅ Get approval from project lead
4. 🧪 Create regression test for new behavior
5. 📖 Update this document
6. 🚀 Then implement (with caution)

---

## Summary: Before Every Commit

```
1. Did I modify any core diagnostic file?
   → YES: Run clinical scenarios + full suite
   → NO: Skip to step 3

2. Do all 197 tests pass?
   → YES: Continue
   → NO: Fix code, retest

3. Did I follow all 10 rules?
   ✅ No checklist behavior (Rule 1)
   ✅ Questions have DV > 0 (Rule 2)
   ✅ Completion via sufficiency OR lock (Rule 3)
   ✅ Evidence weights consistent (Rule 4)
   ✅ Question priority TIER 1–4 unchanged (Rule 5)
   ✅ New diagnoses fully configured (Rule 6)
   ✅ Location is TIER 1 (Rule 7)
   ✅ No raw IDs in reports (Rule 8)
   ✅ Sufficiency threshold unchanged (Rule 9)
   ✅ Core changes verified clinically (Rule 10)

4. Write commit message
5. Submit PR
```

---

**Last Updated:** 2026-06-23  
**Enforced By:** Phase 1–5 Checkpoint  
**Verified By:** 197/197 tests + 7/7 clinical scenarios
