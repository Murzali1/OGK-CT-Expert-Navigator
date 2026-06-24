# Critical Debug Implementation — Derived Features Tracking

## Summary

Added comprehensive debug output to expose exactly why QuestionEngine asks or skips questions, with specific focus on derived location features.

## Problem Identified & Fixed

### Root Cause
QuestionEngine was asking about features that should have been derived from location context (e.g., `basal_predominance`, `symmetric_distribution`) because:

1. **LocationEvidenceAdapter** created derived features correctly
2. **WorkflowEngine** registered them in the registry
3. **BUT** ClinicalFactsRegistry's `FINDING_TO_CONCEPT` mapping didn't include derived features
4. So derived features were **silently skipped** during registration (line 123-124: `if finding_id not in self.FINDING_TO_CONCEPT: continue`)

### Solution Applied

#### 1. Added Derived Features to Mapping (src/core/clinical_facts_registry.py)

Added all 14 location-derived features to `FINDING_TO_CONCEPT`:

```python
# Derived location features (from LocationEvidenceAdapter)
'bilateral_process': 'bilateral_process',
'unilateral_process': 'unilateral_process',
'focal_process': 'focal_process',
'patchy_process': 'patchy_process',
'diffuse_process': 'diffuse_process',
'symmetric_distribution': 'symmetric_distribution',
'asymmetric_distribution': 'asymmetric_distribution',
'basal_predominance': 'basal_predominance',
'upper_predominance': 'upper_predominance',
'diffuse_distribution': 'diffuse_distribution',
'subpleural_distribution': 'subpleural_distribution',
'central_distribution': 'central_distribution',
'peribronchovascular_distribution': 'peribronchovascular_distribution',
'centrilobular_distribution': 'centrilobular_distribution',
```

#### 2. Added Debug Output (src/core/question_engine.py)

New method: `_print_known_findings_debug()`

Prints immediately before each question is selected:

```
================================================================================
KNOWN FINDINGS DEBUG
================================================================================

raw_findings:
  [list of user-confirmed findings]

derived_location_features:
  [features automatically assigned from location context]

already_known_findings:
  [all facts registered in ClinicalFactsRegistry]

candidate_question:
  [what question is being considered]

skip_decision:
  ASK or SKIP

reason:
  [why asking or skipping]

================================================================================
```

## Test Results

### Before Fix
```
✗ Missing derived features: 5/5
  - basal_predominance
  - bilateral_process
  - diffuse_process
  - subpleural_distribution
  - symmetric_distribution

Total facts in registry: 2 (only honeycombing + reticulation)
```

### After Fix
```
✓ Derived features registered: 5/5
  ✓ basal_predominance
  ✓ bilateral_process
  ✓ diffuse_process
  ✓ subpleural_distribution
  ✓ symmetric_distribution

Total facts in registry: 7 (honeycombing + reticulation + 5 derived)
```

## How It Works Now

### Step 1: User answers location questions
- Frontend collects: laterality, cranio_caudal, axial_distribution, extent, symmetry
- Sends via API with `location_response` parameter

### Step 2: Workflow processes location
- LocationEvidenceAdapter.convert_to_evidence_findings() creates derived findings
- Derived findings registered in registry with source="location_context"
- Now they ARE in FINDING_TO_CONCEPT, so they're successfully registered

### Step 3: QuestionEngine checks registry
- Before selecting next question, checks if it's in registry
- Derived features are found in registry
- Question is SKIPPED (not asked again)
- Debug output explains the decision

### Step 4: Debug output shows full picture
```
candidate_question: basal_predominance
already_known_findings: [...honeycombing, basal_predominance, ...]
skip_decision: SKIP
reason: ALREADY IN REGISTRY: basal_predominance was registered as known fact
```

## Files Modified

1. **src/core/clinical_facts_registry.py**
   - Added 14 derived location features to FINDING_TO_CONCEPT mapping

2. **src/core/question_engine.py**
   - Added `_print_known_findings_debug()` method
   - Calls debug method before discriminating and related findings questions

3. **src/core/workflow_engine.py**
   - Cleaned up temporary debug prints (kept registry registration)

## Verification

- ✅ All 224 tests passing
- ✅ Derived features now properly registered in registry
- ✅ Debug output shows complete decision reasoning
- ✅ No regressions in existing functionality

## Usage

### Enable Debug Output
The debug output prints automatically when QuestionEngine considers questions. Look for:

```
================================================================================
KNOWN FINDINGS DEBUG
================================================================================
```

### Example Output
```
raw_findings:
  ['honeycombing']

derived_location_features:
  ['basal_predominance', 'bilateral_process', 'diffuse_process', 'subpleural_distribution', 'symmetric_distribution']

already_known_findings:
  ['honeycombing', 'basal_predominance', 'bilateral_process', 'diffuse_process', 'subpleural_distribution', 'symmetric_distribution']

candidate_question:
  subpleural_sparing

skip_decision:
  ASK

reason:
  Candidate from related findings
```

## Next Steps

The debug output is now complete and will help identify if there are any other issues with question selection logic. The system now properly:

1. ✅ Derives location features from location context
2. ✅ Registers them in ClinicalFactsRegistry
3. ✅ Prevents re-asking about derived features
4. ✅ Shows complete decision reasoning in debug output

## Architecture Insight

This fix validates the multi-layer architecture:

```
LocationContext (user input)
↓
LocationEvidenceAdapter (converts to evidence)
↓
ClinicalFactsRegistry (tracks all known facts)
↓
QuestionEngine (checks registry before asking)
```

The key was ensuring that derived findings were recognized as valid concepts in the registry's FINDING_TO_CONCEPT mapping. Without this mapping, they were silently dropped.
