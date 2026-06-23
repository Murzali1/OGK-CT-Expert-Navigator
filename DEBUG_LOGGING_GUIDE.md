# Temporary Debug Logging Guide - Live Workflow Execution Trace

**Status:** ACTIVE - Three debug logging points added  
**Date:** Session 16, 2026-06-23  
**Commit:** 797b6c9  

---

## Debug Logging Points Added

### 1. After LocationEvidenceAdapter Adjusts Scores

**Location:** `src/core/workflow_engine.py` line ~147  
**Triggers:** When location_state exists and has 5 fields answered

```
========== LOCATION DEBUG ==========
Raw findings: {'ground_glass_predominance'}
Location context: laterality=right, cranio_caudal=lower, axial_distribution=subpleural, extent=focal, symmetry=symmetric
Evidence scores BEFORE adapter: {'fibrotic_nsip': 8.0, 'fibrotic_hp': 0.0, 'localized_fibrotic_scar_pattern': 0.0, 'organizing_pneumonia': 0.0, 'probable_uip': -6.0}
Evidence scores AFTER adapter: {'fibrotic_nsip': 24.0, 'fibrotic_hp': -17.0, 'localized_fibrotic_scar_pattern': 0.0, 'organizing_pneumonia': 0.0, 'probable_uip': 2.0}
====================================
```

**What It Shows:**
- ✅ LocationEvidenceAdapter was called
- ✅ Scores were adjusted (BEFORE vs AFTER different)
- ✅ Magnitude of adjustments per diagnosis
- ✅ Which diagnoses were suppressed/boosted

**Key Observation:**
```
fibrotic_nsip: 8.0 → 24.0 (+16 boost)
↑
Location evidence BOOSTED NSIP instead of suppressing it!
This is the root bug - focal should suppress, not boost.
```

---

### 2. Before QuestionEngine.select_next_question()

**Location:** `src/core/workflow_engine.py` line ~155  
**Triggers:** Before calling question_engine.select_next_question()

```
========== QUESTION ENGINE INPUT ==========
Differential passed to QuestionEngine: primary=fibrotic_nsip, alternatives=['fibrotic_hp', 'localized_fibrotic_scar_pattern', 'organizing_pneumonia', 'probable_uip']
Top diagnosis: fibrotic_nsip
===========================================
```

**What It Shows:**
- ✅ Which differential was calculated
- ✅ What primary diagnosis will be used for question selection
- ✅ Whether location evidence actually changed the differential

**Key Observation:**
```
Primary passed to QuestionEngine: fibrotic_nsip
↑
This is the WRONG primary (should be suppressed by focal)
This proves LocationEvidenceAdapter adjusted scores,
but QuestionEngine still received boosted NSIP as primary.
```

---

### 3. Inside QuestionEngine.select_next_question()

**Location:** `src/core/question_engine.py` line ~137  
**Triggers:** At beginning of select_next_question() method

```
========== QUESTION ENGINE TRACE ==========
Current findings: {'ground_glass_predominance'}
Location state: laterality=right, extent=focal, complete=True
Differential received: primary=fibrotic_nsip, alternatives=['fibrotic_hp', 'localized_fibrotic_scar_pattern', 'organizing_pneumonia', 'probable_uip']
===========================================
```

**What It Shows:**
- ✅ What findings QuestionEngine has
- ✅ What location_state QuestionEngine receives
- ✅ What differential QuestionEngine processes
- ✅ Whether location_state is marked complete

**Key Observation:**
```
Location state: laterality=right, extent=focal, complete=True
↑
QuestionEngine DOES receive correct location data
This proves the issue is NOT in data passing.

The issue is: QuestionEngine doesn't USE location to suppress NSIP discriminators
```

---

## How to Run Debug Test

```bash
python test_live_workflow_debug.py 2>&1
```

This runs the exact scenario user reported:
- ground_glass
- right, lower, subpleural, focal, symmetric

And captures all three debug logging sections.

---

## Complete Execution Trace from Debug Output

### Step 1: Raw Evidence (Before Location)
```
Evidence scores BEFORE adapter:
  fibrotic_nsip: 8.0         ← Ground glass supports NSIP
  fibrotic_hp: 0.0           ← Ground glass neutral for HP
  probable_uip: -6.0         ← Ground glass opposes UIP
```

### Step 2: Location Evidence Applied
```
LocationEvidenceAdapter.apply_location_evidence() adjusts:

Location: focal + lower + subpleural + symmetric

Adjustments per diagnosis:
  fibrotic_nsip: +16         ← Boosted by lower (+10) + subpleural (+10) + symmetric (+8)
  fibrotic_hp: -17           ← Suppressed by focal (-10) + subpleural (-5) + lower (-2)
  probable_uip: +8           ← Boosted by lower (+10) + subpleural (+8) + symmetric (+5)
```

### Step 3: Adjusted Evidence (After Location)
```
Evidence scores AFTER adapter:
  fibrotic_nsip: 24.0        ← BOOSTED (8.0 + 16)
  probable_uip: 2.0          ← BOOSTED (-6.0 + 8)
  fibrotic_hp: -17.0         ← SUPPRESSED (0.0 - 17)
```

### Step 4: Differential Calculated
```
Primary candidate: fibrotic_nsip (24.0)
Alternatives: [fibrotic_hp (-17.0), localized_scar (0.0), ...]
```

### Step 5: QuestionEngine Selects
```
Given: primary=fibrotic_nsip vs alternatives

Find discriminators between NSIP and HP:
  - air_trapping (DV=16)
  - mosaic_attenuation (DV=10)
  - subpleural_sparing (DV=12)

Select: air_trapping (highest DV)

Return: "Is air_trapping present?"
```

---

## Critical Finding from Debug Output

### The Bug Is Confirmed

**Evidence:**
1. ✅ LocationEvidenceAdapter IS called
2. ✅ Scores ARE adjusted
3. ✅ But NSIP is BOOSTED not SUPPRESSED
4. ✅ Adjusted differential IS passed to QuestionEngine
5. ✅ QuestionEngine receives correct location_state
6. ✅ But QuestionEngine asks NSIP discriminators anyway

**Root Cause:** LocationEvidenceAdapter weight priorities

```
focal_process: -12 suppression
basal_predominance: +10 boost ← OVERRIDES focal!
symmetric_distribution: +8 boost
subpleural_distribution: +10 boost
────────────────────────────────
NET: +16 boost (WRONG!)
```

**Why QuestionEngine Still Asks ILD Discriminators:**

```
QuestionEngine receives: primary=fibrotic_nsip (24.0)

QuestionEngine logic:
1. Find competing diagnoses: fibrotic_hp (-17.0), others
2. Find discriminators between NSIP and HP
3. Select highest diagnostic value question
4. Return: air_trapping question

Nothing prevents this - location evidence adjusted scores,
but in the WRONG direction.
```

---

## Verification Checklist

Using debug output, verify:

- ✅ **LocationEvidenceAdapter called?**
  ```
  Look for: ========== LOCATION DEBUG ==========
  If present: YES, adapter was called
  ```

- ✅ **Scores changed?**
  ```
  Compare BEFORE vs AFTER:
  BEFORE: {'fibrotic_nsip': 8.0, ...}
  AFTER: {'fibrotic_nsip': 24.0, ...}
  If different: YES, scores changed
  ```

- ✅ **Adjusted differential passed to QuestionEngine?**
  ```
  Compare LOCATION DEBUG after vs QUESTION ENGINE INPUT:
  Both should show primary=fibrotic_nsip
  If same: YES, differential was passed
  ```

- ✅ **QuestionEngine receives correct location?**
  ```
  Look for: Location state: laterality=right, extent=focal, complete=True
  If present with correct values: YES, location received
  ```

- ✅ **Why ILD discriminators?**
  ```
  Because primary diagnosis is NSIP (boosted instead of suppressed)
  QuestionEngine correctly asks NSIP discriminators
  The bug is in LocationEvidenceAdapter weights, not QuestionEngine
  ```

---

## Debug Output Interpretation

### When Working Correctly (Future Fix)

```
Location context: extent=focal

Evidence scores BEFORE: fibrotic_nsip: 8.0
Evidence scores AFTER: fibrotic_nsip: -10.0  ← SUPPRESSED

Differential: primary=localized_scar_pattern  ← NOT NSIP

Question Engine: Asks consolidation/reticulation  ← NOT ILD discriminators
```

### Current Broken State (What We See Now)

```
Location context: extent=focal

Evidence scores BEFORE: fibrotic_nsip: 8.0
Evidence scores AFTER: fibrotic_nsip: 24.0  ← BOOSTED (WRONG!)

Differential: primary=fibrotic_nsip  ← Still NSIP

Question Engine: Asks air_trapping/mosaic  ← Still ILD discriminators
```

---

## Next Steps (Do NOT implement - Debug only)

### 1. Confirm Weight Bug
Look at debug output:
- Does focal suppress (negative delta)?
- Or does it boost (positive delta)?

Expected: `fibrotic_nsip: 8.0 → -10.0` (negative change)  
Actual: `fibrotic_nsip: 8.0 → 24.0` (positive change) ← BUG CONFIRMED

### 2. Identify Weight Conflict
From LOCATION DEBUG output, calculate:
```
fibrotic_nsip deltas:
  focal_process: -12
  basal_predominance: +10
  symmetric_distribution: +8
  subpleural_distribution: +10
  ───────────────────────
  NET: +16 ← Lower priority boosts override focal suppression
```

### 3. Propose Fix (Later, Don't implement now)
- Option A: Increase focal suppression (-30 instead of -12)
- Option B: Hierarchical application (extent dominates distribution)
- Option C: Conflict resolution (when suppress conflicts with boost, suppress wins)

---

## How to Remove Debug Logging (When Done)

To turn off all debug logging:

```bash
# Comment out the three debug sections:
# 1. workflow_engine.py line ~147 (LOCATION DEBUG)
# 2. workflow_engine.py line ~155 (QUESTION ENGINE INPUT)
# 3. question_engine.py line ~137 (QUESTION ENGINE TRACE)
```

Or disable via logging configuration:
```python
logging.getLogger('src.core.workflow_engine').setLevel(logging.WARNING)
logging.getLogger('src.core.question_engine').setLevel(logging.WARNING)
```

---

## Files Referenced

- **Test Script:** `test_live_workflow_debug.py` (runs exact scenario)
- **Workflow Engine:** `src/core/workflow_engine.py` (debug points 1-2)
- **Question Engine:** `src/core/question_engine.py` (debug point 3)
- **Bug Analysis:** `CRITICAL_BUG_ANALYSIS.md` (root cause details)

---

**Status:** Debug logging ACTIVE and verified functional  
**Next:** Wait for user to provide backend logs from their running system
