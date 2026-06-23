# CRITICAL BUG ANALYSIS: Location Evidence Adapter Weight Prioritization Failure

**Status:** ROOT CAUSE IDENTIFIED  
**Severity:** HIGH - Location evidence weights are fundamentally backwards  
**Date:** Session 16, 2026-06-23

---

## Test Case That Failed

**Scenario:**
- Finding: `ground_glass_predominance`
- Location: `right` (unilateral), `lower` (basal), `subpleural`, `focal`, `symmetric`

**Expected:** Focal location should suppress diffuse ILD (NSIP should be suppressed)  
**Actual:** NSIP score INCREASED from 8.0 → 24.0

---

## Complete Execution Trace

### Step 1: Evidence Calculation (BEFORE Location Adapter)

```
Line 85: evidence_engine.recalculate(findings)
  Input: {'ground_glass_predominance'}
  
BASE SCORES (clinical findings only):
  fibrotic_nsip: 8.0         ← Ground glass supports NSIP
  fibrotic_hp: 0.0
  localized_fibrotic_scar_pattern: 0.0
  organizing_pneumonia: 0.0
  probable_uip: -6.0         ← Ground glass opposes UIP
```

### Step 2: Location Context

```
Line 108: Location context:
  laterality: right          ← UNILATERAL
  cranio_caudal: lower       ← BASAL
  axial_distribution: subpleural
  extent: focal              ← CRITICAL: Suppresses diffuse
  symmetry: symmetric        ← Compatible with ILD
```

### Step 3: Derived Findings

```
Line 115: convert_to_evidence_findings()
  Derived: {
    'focal_process',           ← Should suppress diffuse ILD
    'symmetric_distribution',  ← Supports ILD
    'basal_predominance',      ← Supports UIP/NSIP  
    'subpleural_distribution'  ← Supports UIP/NSIP
  }
```

### Step 4: Location Evidence Adjustment (THE BUG)

```
Line 127: apply_location_evidence()

BEFORE: fibrotic_nsip = 8.0
AFTER:  fibrotic_nsip = 24.0 ✗ SHOULD BE SUPPRESSED, NOT BOOSTED!

Weight Breakdown:
  focal_process:            -12  (suppression)
  basal_predominance:       +10  (boost)
  symmetric_distribution:    +8  (boost)
  subpleural_distribution:  +10  (boost)
  ─────────────────────────────
  NET EFFECT:               +16  (BOOST overrides suppression!)

NSIP: 8.0 + (+16) = 24.0
```

### Step 5: Differential Passed to Question Engine

```
Line 148: Differential sent to question_engine.select_next_question()

PRIMARY CANDIDATE: fibrotic_nsip (24.0)  ← WRONG! Should be suppressed
ALTERNATIVES: [fibrotic_hp (-17.0), localized_scar (0.0), ...]
```

### Step 6: Question Selected

```
Line 160: Question Engine selected:
  Type: discriminating
  Target: air_trapping
  Reason: Discriminator between fibrotic_nsip and fibrotic_hp
```

---

## Root Cause Analysis

### The Bug: Weight Prioritization Failure

**Problem:** Location evidence weights are ADDITIVE and CONFLICTING.

When location context has `focal + lower + subpleural + symmetric`:
1. `focal_process` says: "suppress diffuse ILD" (-12 to NSIP)
2. `basal_predominance` says: "boost NSIP" (+10 to NSIP)
3. `symmetric_distribution` says: "boost NSIP" (+8 to NSIP)
4. `subpleural_distribution` says: "boost NSIP" (+10 to NSIP)

**Result:** Boost weights (+10+8+10=+28) OVERRIDE suppression weight (-12)

**Clinical Error:** Focal finding should DOMINATE all other location attributes.

---

## Specific Weight Problems in LocationEvidenceAdapter

### Line-by-Line Issue Location

**File:** `src/core/location_evidence_adapter.py`  
**Method:** `get_suppression_weights()` (lines 121-244)

### The Conflicting Weights

```python
# Line 133-140: focal_process SUPPRESSES NSIP
"focal_process": {
    "fibrotic_nsip": -12,  # ← Suppression weight
    ...
}

# Line 198-203: basal_predominance BOOSTS NSIP  
"basal_predominance": {
    "fibrotic_nsip": +10,  # ← Boost weight (OVERRIDES focal!)
    ...
}

# Line 174-179: symmetric_distribution BOOSTS NSIP
"symmetric_distribution": {
    "fibrotic_nsip": +8,   # ← Another boost
    ...
}

# Line 214-219: subpleural_distribution BOOSTS NSIP
"subpleural_distribution": {
    "fibrotic_nsip": +10,  # ← Yet another boost
    ...
}
```

**Problem:** All four weights applied additively → +28 boosts override -12 suppression

---

## Why This Is Architecturally Wrong

### Clinical Reasoning

A radiologist seeing "focal ground glass in right lower lobe":

1. **First thought:** "Focal → localized process, not diffuse ILD"
2. **Subsequent thoughts:** "Yes, it's lower lobe, and yes, it's subpleural, but FOCAL dominates"
3. **Final diagnosis:** Consolidation/abscess/aspiration, NOT NSIP

**NOT:** "Focal is overridden by basal location, so it's probably NSIP"

### Architectural Problem

**Current approach:** Apply all location findings as independent evidence sources

```python
adjusted_score = base_score + focal_penalty + basal_boost + subpleural_boost + symmetric_boost
```

**Result:** Conflicting signals compound → net effect random/contradictory

**What should happen:** Location findings should be hierarchical/prioritized

```python
if focal:
    # Focal DOMINATES - apply strong suppression to diffuse diagnoses
    suppress_all_diffuse_diagnoses()
elif symmetric and lower and subpleural:
    # Only if NOT focal, then consider other location attributes
    boost_uip_nsip()
```

---

## Evidence: How The Bug Manifests

### Test Case 1: Focal + Basal + Symmetric

**Input:**
- ground_glass + focal + lower + subpleural + symmetric

**Expected:** NSIP suppressed (focal dominates)  
**Actual:** NSIP boosted from 8.0 → 24.0

**Why:** Basal (+10) + symmetric (+8) + subpleural (+10) = +28 boost  
**Overrides:** focal (-12) suppression

### Test Case 2: Focal + Upper + Asymmetric

**From earlier debug output:**
```
probable_uip: -6 → -31 (-25 suppression) ✓
fibrotic_nsip: +8 → -14 (-22 suppression) ✓
```

**Why it worked:** Upper predominance (-10 to NSIP) + asymmetric (-12 to NSIP) = -22  
**Reinforces:** focal (-12) suppression → total -46

**Bottom line:** When location attributes ALL point in same direction (suppress), it works. When they conflict (focal says suppress, basal says boost), lower priorities override higher priorities.

---

## Weight Matrix Analysis

| Location Finding | NSIP Weight | UIP Weight | HP Weight | Notes |
|---|---|---|---|---|
| focal_process | **-12** | -15 | -10 | Suppression (correct) |
| basal_predominance | **+10** | +10 | -5 | BOOST (conflicts with focal!) |
| symmetric_distribution | **+8** | +5 | +3 | BOOST (conflicts!) |
| subpleural_distribution | **+10** | +8 | -5 | BOOST (conflicts!) |
| NET (focal + basal + symmetric + subpleural) | +16 BOOST | +8 BOOST | -17 SUPPRESSION | **NSIP wrong direction!** |

---

## Solution Approaches (NOT IMPLEMENTED)

### Option A: Increase focal_process Suppression

Make focal so strong it can't be overridden:

```python
"focal_process": {
    "probable_uip": -30,      # Was -15
    "fibrotic_nsip": -30,     # Was -12
    "fibrotic_hp": -25,       # Was -10
    ...
}
```

**Problem:** Artificially high weights; loses clinical calibration

### Option B: Hierarchical Application

Apply location findings in priority order:

```python
if extent == "focal":
    # STOP - focal overrides all other location evidence
    return strong_suppression()
elif extent == "diffuse":
    # Only then consider other attributes
    apply_other_weights()
```

**Benefit:** Clinically sound; matches radiologist reasoning  
**Complexity:** Requires redesign of location evidence application

### Option C: Conflict Resolution

When location findings conflict (suppress vs boost), use dominance rules:

```python
# Extent (focal/diffuse) dominates over distribution (basal/upper)
if focal and (basal or subpleural):
    # focal is more important than distribution
    use_focal_suppression()
```

**Benefit:** Maintains weight structure but resolves conflicts  
**Complexity:** Requires explicit conflict detection

---

## Exact Code Locations

| Component | File | Lines | Issue |
|-----------|------|-------|-------|
| Suppression weights definition | location_evidence_adapter.py | 121-244 | All weights defined equally; no prioritization |
| Weight application logic | location_evidence_adapter.py | 269-274 | Simple loop: `for finding in derived_findings: add weights` |
| Workflow integration | workflow_engine.py | 135-151 | Just applies location adjustments without conflict checking |

**Actual problematic loop (location_evidence_adapter.py lines 269-274):**
```python
# Apply suppression/boost weights for each derived finding
for finding in derived_findings:
    if finding in suppression_weights:
        for diagnosis, weight_change in suppression_weights[finding].items():
            if diagnosis in adjusted_scores:
                adjusted_scores[diagnosis] += weight_change  # ← Simple addition
```

---

## Proof of Bug

| Finding | Expected Effect | Actual Effect | Evidence |
|---------|---|---|---|
| focal_process in NSIP | -12 (suppress) | Gets +16 (boost) | Trace shows 8.0 → 24.0 |
| basal_predominance in NSIP | +10 (boost) | Applied as +10 | Correctly applied |
| focal should dominate basal | focal dominates | basal dominates | NSIP boosted despite focal |

---

## Summary

**Bug:** LocationEvidenceAdapter applies location findings as independent, additive weights. When location attributes conflict (focal suppresses, basal boosts), the LOWER-PRIORITY attribute (basal) overrides the HIGHER-PRIORITY attribute (focal).

**Root Cause:** No hierarchical prioritization; weights applied in arbitrary order (derived_findings iteration order)

**Clinical Impact:** Focal findings don't suppress diffuse ILD as expected; system continues asking ILD discriminators for localized findings

**Fix Required:** Redesign weight application to use hierarchical/conflict-resolution approach

**Status:** NOT FIXED - Documented for architectural review

---

## Files for Reference

1. **Execution Trace:** `test_critical_bug.py`
2. **Weight Definitions:** `src/core/location_evidence_adapter.py` lines 121-244
3. **Weight Application:** `src/core/location_evidence_adapter.py` lines 246-275
4. **Workflow Integration:** `src/core/workflow_engine.py` lines 103-153
5. **Debug Output:** Run `python test_critical_bug.py 2>&1` to see complete trace
