# Track 2 Findings Description Incomplete — Root Cause & Fix

## Problem Statement
Doctor reported that Track 2 ground glass descriptions are incomplete. The description was missing `ground_glass` and `air_bronchogram` terms despite these findings being present in the workflow.

## Trace Analysis

### Findings Flow for Track 2 GGO
```
INPUT: ground_glass, consolidation, air_bronchogram (3 findings from characteristics)
  ↓
Workflow Engine extracts from characteristics → {ground_glass, consolidation, air_bronchogram, no_reticulation}
  ↓
Description Builder receives: {ground_glass, consolidation, air_bronchogram, no_reticulation}
  ↓
_extract_core_features() — BUG HERE!
```

### Root Cause Analysis

#### 1. First Bug: ground_glass Not In Core Features List
**File:** `src/core/clinical_description_builder.py`, line 88

**Problem:**
```python
def _extract_core_features(self) -> List[str]:
    core = [
        "honeycombing",
        "traction_bronchiectasis",
        "air_trapping",
        "mosaic_attenuation",
        "ground_glass_predominance",  # ← WRONG: Only accepts this form
        "reticulation",
        "consolidation",
        "centrilobular_nodules",
    ]
    return [f for f in core if f in self.findings]
```

**Issue:** The code looked for `"ground_glass_predominance"` but the findings coming from characteristics were just `"ground_glass"`. This mismatch caused ground_glass findings to be silently dropped.

**Impact:** Ground glass was missing from descriptions.

#### 2. Second Bug: air_bronchogram Not In Core Features List
**File:** Same file

**Problem:**
The `air_bronchogram` finding was not in the core features list at all. The builder could not extract or translate it to Russian clinical text.

**Impact:** Air bronchogram was completely missing from descriptions.

#### 3. Third Bug: Missing Translation In Language Map
**File:** `src/core/clinical_language_map.py`

**Problem:**
- `"ground_glass"` had no entry (only `"ground_glass_predominance"`)
- `"air_bronchogram"` had no entry at all

**Impact:** Even if extracted, these findings could not be translated to Russian.

## Fix Implementation

### Change 1: Add ground_glass variant to core features
**File:** `src/core/clinical_description_builder.py`

```python
def _extract_core_features(self) -> List[str]:
    """Extract core pattern-defining features."""
    core = [
        "honeycombing",
        "traction_bronchiectasis",
        "air_trapping",
        "mosaic_attenuation",
        "ground_glass_predominance",
        "ground_glass",  # FIX: Also accept ground_glass (not just ground_glass_predominance)
        "reticulation",
        "consolidation",
        "centrilobular_nodules",
        "air_bronchogram",  # FIX: Add air_bronchogram to core features
    ]
    return [f for f in core if f in self.findings]
```

### Change 2: Add translations to language map
**File:** `src/core/clinical_language_map.py`

```python
CLINICAL_LANGUAGE_MAP = {
    # ... existing entries ...
    
    # NSIP Features
    "ground_glass_predominance": "участки матового стекла",
    "ground_glass": "участки матового стекла",  # FIX: Add ground_glass synonym
    
    # ... existing entries ...
    
    # Organizing Pneumonia Features
    "consolidation": "консолидативные изменения",
    "lobar_segmental": "долевое/сегментарное распределение",
    "bronchocentric": "перибронхиальное распределение",
    "peribronchovascular": "перибронховаскулярное распределение",
    "air_bronchogram": "воздушная бронхограмма",  # FIX: Add air_bronchogram translation
}
```

## Verification

### Before Fix
Track 2 Test Case: ground_glass + consolidation + air_bronchogram
```
Generated Description: КТ-данные легких: Определяются консолидативные изменения.
Missing: матовое стекло (ground glass), воздушная бронхограмма (air bronchogram)
```

### After Fix
```
Generated Description: КТ-данные легких: Определяются участки матового стекла, консолидативные изменения и воздушная бронхограмма.

✓ Contains: матового стекла (ground glass) — Present
✓ Contains: консолидативные (consolidation) — Present
✓ Contains: воздушная бронхограмма (air bronchogram) — Present
```

## Test Cases
All 5 new test cases pass:
```
✓ test_ground_glass_included_in_description
✓ test_air_bronchogram_included_in_description
✓ test_track_2_complete_ground_glass
✓ test_ground_glass_predominance_still_works (backward compatibility)
✓ test_both_ground_glass_variants_work
```

## Root Cause Summary
The description builder had two specific feature name gaps:
1. **Synonym mismatch:** Only accepted `ground_glass_predominance`, not `ground_glass`
2. **Missing feature:** `air_bronchogram` was not recognized as a core feature

The language map had no translations for either finding, so even if extracted, they couldn't be rendered in Russian.

## Backward Compatibility
✓ Existing code using `ground_glass_predominance` continues to work
✓ New code using `ground_glass` now works
✓ Both syntaxes now produce identical output
