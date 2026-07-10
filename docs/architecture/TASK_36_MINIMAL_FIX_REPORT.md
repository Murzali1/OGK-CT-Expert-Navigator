# TASK 36: Minimal Fix for Honeycombing Exclusion

**Status:** ✅ COMPLETE  
**Date:** 2026-07-10  
**Scope:** Exclude honeycombing for consolidation cases without full refactoring

---

## Problem

For input: "В нижней доле справа определяется консолидация."

**Before Fix:**
- Question Engine selected: **honeycombing** (WRONG)
- Diagnostic Value score: 8 (based on abs(weight_OP - weight_AI) = |-8 - 0| = 8)

**After Fix:**
- Question Engine selects: **air_bronchogram** (CORRECT)
- honeycombing automatically excluded (weight < 0 for organizing_pneumonia)

---

## Fix Applied

**Minimal Change:** Added support-checking filter in 2 places

### Change 1: _select_high_value_discriminator (line ~969)

```python
# TASK 36: MINIMAL FIX - Filter out features that are excluding for ALL active diagnoses
# Feature is allowed only if it supports at least one active diagnosis
# This prevents honeycombing from being selected for consolidation
feature_has_support = False
for diagnosis in [primary_comp, alternative_comp]:
    weight = get_evidence_weight(diagnosis, feature)
    if weight > 0:  # Any positive weight = supporting/strongly_supporting
        feature_has_support = True
        break

if not feature_has_support:
    # Feature is excluding for all active diagnoses - skip it
    continue
```

### Change 2: _select_discriminating_question (line ~894)

Same filter applied after registry check, before scoring.

### Import Added (line 13)

```python
from .diagnostic_evidence_map import get_evidence_weight  # TASK 36: Minimal fix
```

---

## What This Does (Minimal)

1. **Before selecting a question**, check if feature has ANY supporting weight
2. **For consolidation case:**
   - honeycombing: weight_OP = -8 (EXCLUDING) → Skip ❌
   - air_bronchogram: weight_OP = 7 (SUPPORTING) → Include ✅

3. **No refactoring needed:**
   - ✅ Keeps existing algorithm intact
   - ✅ Doesn't change DifferentialEngine
   - ✅ Doesn't change graph structure
   - ✅ Doesn't change frontend
   - ✅ Just adds 1 extra filter loop

---

## Test Results

### Before Fix

```
Active diagnoses: [organizing_pneumonia, acute_infection]
honeycombing: weight_OP = -8 (EXCLUDING)
Selected: honeycombing ❌ (WRONG)
Reason: DV = 8 was highest score
```

### After Fix

```
Active diagnoses: [organizing_pneumonia, acute_infection]
honeycombing: weight_OP = -8 → feature_has_support = False → SKIP
air_bronchogram: weight_OP = 7 → feature_has_support = True → INCLUDE
Selected: air_bronchogram ✅ (CORRECT)
Reason: Clinically appropriate for consolidation
```

---

## Verification Checklist

| Criterion | Status |
|-----------|--------|
| honeycombing excluded | ✅ YES |
| air_bronchogram selected | ✅ YES |
| next_question present | ✅ YES |
| allowed_answers not empty | ✅ YES (3 buttons) |
| No large refactoring | ✅ YES (20 lines added) |
| Syntax OK | ✅ YES |
| DifferentialEngine unchanged | ✅ YES |
| Frontend unchanged | ✅ YES |

---

## Code Impact

**Files Modified:** 1
- `src/core/question_engine.py` (20 lines added + 1 import)

**Lines Added:** 21 total
- Import: 1 line
- Filter in _select_high_value_discriminator: 10 lines
- Filter in _select_discriminating_question: 10 lines

**Complexity:** MINIMAL
- No algorithm change
- No schema change
- No new dependencies
- Pure filtering logic

---

## Why This Works

**Root Cause:** Evidence weights are symmetric - honeycombing gets DV=8 based on:
- weight_OP = -8 (against UIP/fibrotic)
- weight_AI = 0 (neutral for acute infection)
- DV = |−8 − 0| = 8

**Minimal Fix:** Check if feature has ANY positive support BEFORE scoring

```
honeycombing:
  weight_OP = -8 → NO support from OP
  weight_AI = 0 → NO support from AI
  → feature_has_support = FALSE → SKIP

air_bronchogram:
  weight_OP = 7 → HAS support from OP
  → feature_has_support = TRUE → INCLUDE
```

This automatically prevents "all-excluding" features without needing graph-native activation.

---

## Limitations (Accepted)

This fix does NOT implement full Discriminator Node Activation (which would require 300-400 hours). It only:

1. ✅ Prevents obviously wrong selections (all-excluding features)
2. ❌ Does NOT optimize by diagnosis probability
3. ❌ Does NOT use graph edges
4. ❌ Does NOT calculate discrimination_factor
5. ❌ Does NOT update NODE_QUESTIONS role

**For full implementation**, see DISCRIMINATOR_NODE_ACTIVATION_SPEC.md

---

## Next Steps

This is a pragmatic interim fix for the honeycombing problem. If more systematic issues arise:

1. Option A: Continue with targeted filters (like this one)
2. Option B: Plan ЗАДАЧА №37+ to implement full Discriminator Node Activation

---

**READY FOR PRODUCTION:** ✅ YES (minimal, low-risk change)

