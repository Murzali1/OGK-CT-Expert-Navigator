# DO NOT BREAK CORE RULES

**Status:** ENFORCED  
**Effective From:** Session 15, Phase 4 Checkpoint  
**Violation Consequence:** Full regression test suite must pass before merging

---

## Rule 1: Question Engine Priority Order (LOCKED)

### The Rule
```
Priority 0: LocationContext (if incomplete)
  └─ Must complete location questions FIRST

Priority 1: Primary Pattern Characteristics (if incomplete)
  └─ Must characterize pattern details SECOND

Priority 2: HIGH-VALUE DISCRIMINATORS (if competing diagnoses)
  └─ Must select BEFORE related findings

Priority 3: Safety Checks
  └─ Pleural effusion, complications

Priority 4: Related Findings (only if no discriminators available)
  └─ NEVER ask related findings if high-value discriminator exists
```

### Why
- Location is fundamental for diagnosis accuracy (spatial context)
- Characteristics complete pattern understanding
- High-value discriminators resolve competing diagnoses
- Related findings are checklist behavior (bad)

### How to Verify
```bash
pytest tests/test_phase_3_discriminators.py::TestQuestionEnginePhase3 -v
```

### If You Break It
- Questions will be asked out of order
- System reverts to checklist behavior
- Clinical scenarios will fail
- All 174 tests must pass before code accepted

---

## Rule 2: No Related-Finding Checklist Behavior

### The Rule
DO NOT return to asking "related findings" without checking if a high-value discriminator exists

### What This Means
❌ WRONG: Ask "pleural_effusion" just because it's "related" to ILD  
✅ RIGHT: Ask "air_trapping" because it discriminates HP from UIP

### Code Location to Protect
`src/core/question_engine.py` - lines 170-180
- `_select_high_value_discriminator()` MUST be called BEFORE
- `_get_unknown_related_findings()` and `_score_findings()`

### If You Break It
- Scenario 6 (Ambiguous ILD) will fail
- Questions will not target diagnosis uncertainty
- 7/7 clinical scenarios will fail

---

## Rule 3: New Diagnoses Require Evidence Weights

### The Rule
DO NOT add a new diagnosis to the system unless:
1. ✅ Created evidence weights in `diagnostic_evidence_map.py`
2. ✅ Defined required/support/exclusion features
3. ✅ Created discriminators for each existing diagnosis pair
4. ✅ Added sufficiency profile in `diagnostic_sufficiency_engine.py`
5. ✅ At least 1 clinical scenario tests it
6. ✅ All tests pass (174+)

### Example: Adding Sarcoidosis
```python
# WRONG: Just add diagnosis name
DIAGNOSIS_PAIR_DISCRIMINATORS = {
    ("probable_uip", "sarcoidosis"): [...]  # ❌ Where are the weights?
}

# RIGHT: Complete setup
DIAGNOSTIC_EVIDENCE_MAP = {
    "sarcoidosis": {
        "supporting": {
            "hilar_lymphadenopathy": 10,
            "centrilobular_nodules": 8,
            ...
        },
        "opposing": {
            "honeycombing": -8,
            "traction_bronchiectasis": -9,
        }
    }
}

SUFFICIENCY_PROFILES = {
    "sarcoidosis": DiagnosticSufficiencyProfile(
        required_features={...},
        strong_support_features={...},
        critical_exclusion_features={...}
    )
}

# tests/test_clinical_scenarios_ild.py
def test_scenario_8_sarcoidosis():
    # Add full scenario
```

### If You Break It
- Evidence weights missing = inconsistent scoring
- Discriminators missing = can't distinguish from other diagnoses
- Sufficiency profile missing = can't know when to complete
- Tests fail = feature not regression-verified

---

## Rule 4: New Discriminators Require Tests

### The Rule
DO NOT add a discriminator pair without:
1. ✅ Mapping features in `diagnostic_discriminators.py`
2. ✅ At least 1 test in `test_phase_3_discriminators.py`
3. ✅ Verifying it's actually a discriminator (high DV)
4. ✅ All tests pass

### Example: Adding HP vs Sarcoidosis Discriminators
```python
# WRONG: Just add mapping
DIAGNOSIS_PAIR_DISCRIMINATORS = {
    ("fibrotic_hp", "sarcoidosis"): [
        "centrilobular_nodules",
        "upper_mid_predominance",
        # ❌ Are these actually high DV? Untested.
    ]
}

# RIGHT: Add mapping + tests
def test_hp_sarcoidosis_discriminators():
    calc = DiagnosticValueCalculator()
    
    # Verify centrilobular_nodules is good discriminator
    dv = calc.calculate_diagnostic_value(
        "centrilobular_nodules", "fibrotic_hp", "sarcoidosis"
    )
    assert dv >= 5, "Should be at least medium DV"
    
    # Verify all discriminators have high DV
    for feature in discriminators:
        dv = calc.calculate_diagnostic_value(feature, "fibrotic_hp", "sarcoidosis")
        assert dv >= 5, f"{feature} should be discriminator"
```

### If You Break It
- Discriminators selected without verifying they actually discriminate
- Questions ask irrelevant features
- Phase 3 tests fail

---

## Rule 5: Sufficiency Thresholds (0.65) - LOCKED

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

This means:
- All required features + 0 support → 0.70 → SUFFICIENT
- All required features + strong support → 0.75+ → SUFFICIENT
- Missing required features → <0.65 → INSUFFICIENT

### Why 0.65?
- Clinical judgment: allows moderate confidence
- Prevents premature termination
- Allows conservative approach with incomplete data
- Verified in all 7 scenarios

### If You Change It
```python
confidence_threshold = 0.75  # ❌ TOO HIGH
# Result: Scenario 1 (Typical UIP) fails - requires more features than clinically necessary

confidence_threshold = 0.50  # ❌ TOO LOW
# Result: Scenario 6 (Ambiguous ILD) completes prematurely - false confidence
```

---

## Rule 6: No Raw Feature IDs in Reports

### The Rule
DO NOT let raw feature IDs (like "ground_glass_predominance") appear in clinical reports

### Implementation
- Use `clinical_terminology.py` for translations
- All feature IDs MUST map to clinical language
- Russian translation MUST use professional radiological terms

### Example (Wrong)
```
Findings: ground_glass_predominance, reticulation, air_trapping
```

### Example (Right)
```
Findings:
- Матовое стекло с преобладанием в нижних долях
- Ретикулярные изменения
- Признаки воздушного тренда
```

### Code Protection
`src/core/report_engine.py` - `_generate_diagnostic_justification()`
- MUST use `clinical_terminology.get_clinical_description()`
- NEVER use raw feature ID

### If You Break It
- Reports show technical IDs instead of clinical language
- Not acceptable for clinician use
- Report engine tests fail

---

## Rule 7: All Core Changes Require Clinical Verification

### The Rule
ANY change to these files:
- `diagnostic_evidence_engine.py`
- `diagnostic_evidence_map.py`
- `diagnostic_value_calculator.py`
- `diagnostic_discriminators.py`
- `diagnostic_sufficiency_engine.py`
- `question_engine.py` (priority changes)

MUST pass:
```bash
pytest tests/test_clinical_scenarios_ild.py -v  # All 7/7 must pass
pytest tests/ -v                                 # All 174/174 must pass
```

### Why
- These are diagnostic core files
- Changes affect diagnosis accuracy
- Clinical scenarios test real-world correctness
- Regression prevents silent failures

### Commit Gate
```
Before committing changes to core files:

1. Run: pytest tests/test_clinical_scenarios_ild.py -v
   Expected: 7/7 PASS

2. Run: pytest tests/ -v
   Expected: 174/174 PASS

3. If EITHER fails: FIX YOUR CODE, don't weaken tests

4. Commit with message referencing which scenarios verified the change
```

---

## Rule 8: Evidence Weight Consistency

### The Rule
DO NOT create contradictory evidence weights

### Example (Wrong)
```python
"probable_uip": {
    "supporting": {
        "honeycombing": 10,  # Supports UIP
    },
    "opposing": {
        "honeycombing": -8,  # Opposes UIP ❌ CONTRADICTION
    }
}
```

### Example (Right)
```python
"probable_uip": {
    "supporting": {
        "honeycombing": 10,  # Supports UIP
    },
    "opposing": {
        "air_trapping": -8,  # Opposes UIP (not honeycombing)
    }
}
```

### How to Verify
- No feature can appear in both supporting AND opposing
- Same feature in different diagnoses can have opposite weights
- DV calculation will catch contradictions (same feature in same diagnosis)

---

## Violation Detection

### Automated Checks
```bash
# These WILL catch violations:
pytest tests/test_clinical_scenarios_ild.py -v

# Specific modules:
pytest tests/test_phase_3_discriminators.py -v      # Question priority
pytest tests/test_phase_4_sufficiency.py -v         # Sufficiency thresholds
pytest tests/test_diagnostic_evidence_engine.py -v  # Evidence scoring
```

### Manual Code Review
Before merging to main:
1. ✅ Read changes in `diagnostic_evidence_map.py`
2. ✅ Verify evidence weights make clinical sense
3. ✅ Check `diagnostic_discriminators.py` for completeness
4. ✅ Verify tests exist and pass
5. ✅ Run clinical scenarios

---

## What Violations Look Like

| Violation | Test Failure | Impact |
|-----------|--------------|--------|
| Priority order changed | test_phase_3_discriminators.py fails | Asks wrong questions |
| Related findings returned | test_scenario_6_ambiguous_ild fails | Checklist behavior returns |
| Evidence weights wrong | test_diagnostic_evidence_engine.py fails | Differential inaccurate |
| Discriminators missing | test_phase_3_discriminators.py fails | Can't distinguish diagnoses |
| Sufficiency threshold changed | test_clinical_scenarios_ild.py fails | Premature or late completion |
| Raw IDs in reports | Manual review fails | Clinical report unusable |
| Core files change | test_clinical_scenarios_ild.py fails | Regression detected |

---

## Enforcement

**Who:** Code reviewer (human)  
**When:** Before merging to main  
**How:** Run command below, verify all pass

```bash
# Non-negotiable
pytest tests/test_clinical_scenarios_ild.py -v

# Must pass
pytest tests/ -v

# Both must show: passed
```

**If Violated:** Reject PR with explanation of which rule(s) broken

---

## Exceptions

There are NO exceptions to these rules.

If you believe a rule should change:
1. Document why in a GitHub issue
2. Propose the change
3. Get approval from project lead
4. Create regression test for new behavior
5. Update this document
6. Then implement

---

**Last Updated:** 2026-06-22  
**Enforced By:** Phase 4 Checkpoint  
**Verified By:** 174/174 tests + 7/7 clinical scenarios
