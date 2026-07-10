# TASK 37: Ground Glass Trace Report

**Status:** ⚠️ ISSUE FOUND - Alternative Candidates Empty  
**Date:** 2026-07-10  

---

## Test Input

```
"В обеих нижних долях определяются участки матового стекла."
```

**Structured findings:**
- Pattern: ground_glass
- Laterality: bilateral
- Cranio-caudal: lower
- Distribution: bilateral
- Extent: diffuse
- Symmetry: symmetric

---

## TRACE RESULTS

### Step 1: Active Findings
```
Current findings: {
  ground_glass,
  bilateral_process,
  lower_lobe_predominance,
  symmetric_distribution,
  basal_predominance,
  diffuse_process
}
```

### Step 2: Differential Engine Analysis

**_get_preliminary_differential_from_findings() logic:**

| Pattern | Condition | Result |
|---------|-----------|--------|
| Pattern 1: UIP | honeycombing + traction + reticulation | ❌ NO |
| Pattern 2: NSIP | GGO + reticulation + traction, no honeycomb | ❌ NO (no reticulation) |
| Pattern 3: HP | air_trapping + GGO or nodules + GGO | ❌ NO (no air_trapping/nodules) |
| Pattern 4: OP/Infection | consolidation + GGO OR air_bronchogram | ❌ NO (no consolidation, no air_bronchogram) |
| Pattern 5: Post-inflam | reticulation present | ❌ NO (no reticulation) |

**Result: _get_preliminary_differential_from_findings() → None**

### Step 3: primary_candidate and alternatives
```
primary_candidate: null
alternative_candidates: [] (EMPTY!)
```

**ROOT CAUSE:**
Standalone ground_glass (without consolidation, reticulation, or air_bronchogram) matches NO patterns.
System has no rule for "pure ground glass → organizing pneumonia or acute infection".

### Step 4: Question Selection with Empty Alternatives

**What happens when alternatives are empty:**

According to question_engine.py:
- TIER 1 (Location): Already completed
- TIER 2 (Pattern Characteristics): Falls through to this level
- TIER 3 (High-Value Discriminators): Cannot run (needs primary + alternatives)
- TIER 4 (Related Findings): Would be reached

**Selected question: ggo_extent (TIER 2)**
- Type: Pattern characteristic
- Question: "Какова распространённость матового стекла?"
- Allowed answers: 4 options ✓

### Step 5: After ggo_extent Answer

User selects ggo_extent answer ("diffuse")

**Expected:** Move to TIER 3, select discriminator question
**Actual:** Still selecting ggo_extent (repeating!)

**ROOT CAUSE:** Still no alternatives, so still stuck in TIER 2

---

## THE PROBLEM

### Issue 1: No Primary for Standalone Ground Glass
Standalone ground glass (no consolidation, no air_bronchogram) should suggest:
- **Primary:** organizing_pneumonia (most likely for bilateral GGO)
- **Alternatives:** acute_infection, fibrotic_nsip (less likely but possible)

Currently it returns: None

### Issue 2: No Automatic Progression Beyond TIER 2
When alternatives remain empty, system cannot move to TIER 3 questions.
User gets stuck answering ggo_extent repeatedly.

---

## Clinical Correctness Assessment

**Current diagnosis (from diagnostic_lock):**
- Leader: probable_uip (!)
- Competitor: organizing_pneumonia

**Problem:** Bilateral symmetric ground glass in lower lobes should NOT suggest UIP
- UIP requires: honeycombing + traction + reticulation (triple finding)
- This case has: only ground glass
- No fibrosis markers present

**Clinical verdict:** Differential is WRONG for this case
- UIP should NOT be even considered with only ground glass
- Should prioritize: organizing_pneumonia, acute_infection, fibrotic_nsip

---

## Required Fix (Minimal)

### Fix Location 1: _get_preliminary_differential_from_findings()

**Add new pattern rule (after Pattern 4, before Pattern 5):**

```python
# Pattern 4b: Standalone Ground Glass → OP/Infection
# When ground_glass is the only finding, suggest OP/acute infection
# (not fibrotic patterns which require reticulation/honeycombing)
if 'ground_glass' in current_findings and 'reticulation' not in current_findings:
    # Standalone GGO suggests organizing pneumonia
    # (could be acute infection or mild inflammation)
    return 'organizing_pneumonia'
```

**Placement:** After line 637 (Pattern 4), before line 639 (Pattern 5)

### Fix Location 2: _get_alternative_candidates()

**Add new rule for organizing_pneumonia alternatives:**

```python
# When OP is primary, suggest other inflammatory/infectious alternatives
if primary == 'organizing_pneumonia':
    if 'acute_infection' not in alternatives:
        alternatives.append('acute_infection')
    if 'fibrotic_nsip' not in alternatives and 'reticulation' in current_findings:
        alternatives.append('fibrotic_nsip')
    if not alternatives:
        alternatives = ['acute_infection']  # Fallback
```

**Placement:** Around line 734 (before "ENHANCEMENT" comment)

---

## Changes Summary

| Aspect | Before | After | Impact |
|--------|--------|-------|--------|
| primary_candidate | None | organizing_pneumonia | ✓ Enables TIER 3 |
| alternative_candidates | [] | ['acute_infection'] | ✓ Enables discrimination |
| Next question after ggo_extent | ggo_extent (repeat) | consolidation/pleural_effusion | ✓ Progression |
| UIP score for pure GGO | High (wrong!) | Low (correct) | ✓ Clinical fix |

---

## Verification Checklist

After fix:
- [ ] Ground glass → differential shows: primary=OP, alternatives=[acute_infection]
- [ ] ggo_extent question selected (TIER 2) → ✓
- [ ] After ggo_extent answer → Move to TIER 3
- [ ] TIER 3 asks: consolidation, air_bronchogram, pleural_effusion
- [ ] No noodhoodlycombing (correctly excluded by support-filter from TASK 36)
- [ ] next_question always present with allowed_answers

---

## Risk Assessment

**Blast radius:** LOW
- Changes only _get_preliminary_differential_from_findings() and _get_alternative_candidates()
- No changes to Question Engine
- No changes to TIER logic
- No changes to evidence weights
- Support-filter from TASK 36 handles exclusions

**Testing needed:**
1. Pure ground glass → differential check
2. Ground glass + consolidation → differential check
3. Ground glass + reticulation → differential check (should remain NSIP)
4. Full workflow: ground_glass → ggo_extent → consolidation question

---

## Implementation Notes

The fix is MINIMAL and SURGICAL:
- 1 new pattern rule in _get_preliminary_differential_from_findings
- 1 new default alternative rule in _get_alternative_candidates
- ~8 lines of code total
- No architectural changes
- No graph modifications
- No frontend changes

This brings ground_glass into alignment with consolidation case (TASK 36):
- Both now get primary_candidate
- Both now get alternative_candidates
- Both now progress through TIER 2 → TIER 3
- Support-filter prevents inappropriate features

---

