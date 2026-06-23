# Debug Logging Quick Reference

## When Debug Logging Activates

Location Evidence Adapter debug logging prints automatically when:
1. `location_state` exists
2. `location_state.is_location_complete()` returns True
3. Exactly 5 location fields answered

## Where to Find Debug Output

Run the test script:
```bash
python test_location_debug.py 2>&1
```

Or integrate into live API and look for logs starting with:
```
======================================================================
=== LOCATION EVIDENCE ADAPTER DEBUG ===
======================================================================
```

## Output Sections

### 1️⃣ Raw Location Context
```
📍 RAW LOCATION CONTEXT:
  laterality: right
  cranio_caudal: upper
  axial_distribution: subpleural
  extent: focal
  symmetry: asymmetric
  ...
```
**What to check:**
- All 5 location fields present?
- Values match expected locations?

### 2️⃣ Derived Findings
```
📌 DERIVED FINDINGS FROM LOCATION:
  ✓ asymmetric_distribution
  ✓ focal_process
  ✓ subpleural_distribution
  ✓ upper_predominance
```
**What to check:**
- Correct findings generated from location attributes?
- Missing findings? (e.g., no `unilateral_process`)

**Expected mappings:**
| Location Attribute | Expected Finding |
|---|---|
| extent="focal" | focal_process |
| extent="diffuse" | diffuse_process |
| laterality="unilateral" | unilateral_process |
| laterality="bilateral" | bilateral_process |
| symmetry="asymmetric" | asymmetric_distribution |
| symmetry="symmetric" | symmetric_distribution |
| cranio_caudal="upper" | upper_predominance |
| cranio_caudal="lower" | basal_predominance |
| axial_distribution="subpleural" | subpleural_distribution |
| axial_distribution="centrilobular" | centrilobular_distribution |

### 3️⃣ Evidence Score Adjustments
```
📊 EVIDENCE SCORE ADJUSTMENTS:
  Base scores (clinical findings only):
    probable_uip: -6.0
    fibrotic_nsip: 8.0
    fibrotic_hp: 0.0
  Adjusted scores (after location evidence):
    probable_uip: -31.0 (-25.0)
    fibrotic_nsip: -14.0 (-22.0)
    fibrotic_hp: -13.0 (-13.0)
    localized_fibrotic_scar_pattern: 19.0 (+19.0)
```

**What to check:**
- Did location evidence suppress diffuse ILD diagnoses? (negative deltas)
- Did location evidence boost localized diagnoses? (positive deltas)
- Are deltas reasonable? (typically -5 to -25 for suppression, +3 to +19 for boost)

**Example interpretation:**
```
probable_uip: -6 → -31 (-25)
└─ Ground glass opposes UIP by 6
   Location (focal, upper, asymmetric) suppresses by 25 more
   Total suppression: 31 (very strong)

fibrotic_nsip: +8 → -14 (-22)
└─ Ground glass supports NSIP by 8
   Location (focal, asymmetric) suppresses by 22
   Net result: suppressed (location overrides pattern)

localized_fibrotic_scar_pattern: 0 → +19 (+19)
└─ Ground glass neutral for scar
   Location (focal, asymmetric, upper) boosts by 19
   Diagnosis now leading contender
```

### 4️⃣ Differential Ranking
```
🎯 DIFFERENTIAL RANKING (before question selection):
  #1: localized_fibrotic_scar_pattern (19.0)
  #2: organizing_pneumonia (0.0)
  #3: fibrotic_hp (-13.0)
```

**What to check:**
- Did location evidence change the primary diagnosis?
- Are rankings clinically sensible?
- Are diffuse ILD (UIP, NSIP, HP) at bottom for focal findings?

**Clinical validation:**
- ✅ Focal/unilateral: localized scar at top, UIP/NSIP/HP at bottom
- ✅ Diffuse/bilateral: UIP/NSIP/HP at top, scar at bottom
- ✅ Upper lobe: HP boosted vs UIP/NSIP suppressed
- ✅ Basal: UIP/NSIP boosted vs HP suppressed

### 5️⃣ Next Question Selected
```
❓ NEXT QUESTION SELECTED:
  Type: discriminating
  Target: air_trapping
  Question: Is воздушная ловушка present?
  Reason: Discriminator between fibrotic_nsip and fibrotic_hp
```

**What to check:**
- Is question appropriate for new primary diagnosis?
- For localized scar: Should ask about consolidation, abscess, infection (NOT ILD discriminators)
- For diffuse ILD: Should ask ILD-relevant discriminators

---

## Interpreting Score Changes

### Typical Patterns

**Focal + Unilateral Finding:**
```
probable_uip:     -6 → -31   (-25 suppression) ← EXPECTED
fibrotic_nsip:    +8 → -14   (-22 suppression) ← EXPECTED
fibrotic_hp:      0  → -13   (-13 suppression) ← EXPECTED
scar_pattern:     0  → +19   (+19 boost)       ← EXPECTED
```

**Diffuse + Bilateral Finding:**
```
probable_uip:     +8 → +18   (+10 boost)       ← EXPECTED
fibrotic_nsip:    +8 → +26   (+18 boost)       ← EXPECTED
fibrotic_hp:      0  → +5    (+5 boost)        ← EXPECTED
scar_pattern:     0  → -8    (-8 suppression)  ← EXPECTED
```

**Upper Lobe Predominance:**
```
fibrotic_hp:      +5 boost   ← EXPECTED (HP upper)
probable_uip:     -10 suppression ← EXPECTED (UIP basal)
fibrotic_nsip:    -8 suppression  ← EXPECTED (NSIP basal)
```

---

## Troubleshooting

### Debug Output Not Appearing?

1. **Check location_state exists:**
   ```python
   if location_state is None:
       print("Location state not initialized")
   ```

2. **Check location_complete():**
   ```python
   print(f"Complete: {location_state.is_location_complete()}")
   print(f"Answered: {location_state.answered_fields}")
   ```

3. **Check answered_fields count:**
   ```python
   if len(location_state.answered_fields) != 5:
       print(f"Only {len(location_state.answered_fields)} fields answered")
   ```

### Scores Not Changing?

1. **Check derived_findings generated:**
   ```
   📌 DERIVED FINDINGS FROM LOCATION:
     (none)
   ```
   If empty, location context values not recognized.

2. **Check location_context values:**
   ```
   📍 RAW LOCATION CONTEXT:
     extent: None          ← PROBLEM
     laterality: None      ← PROBLEM
   ```
   If None, location questions not answered properly.

3. **Check evidence_scores exist:**
   - If no scores calculated, nothing to adjust

### Unexpected Question Selected?

1. **Check differential ranking changed:**
   - Did primary diagnosis change after location evidence?
   - If not, question selection may not adapt

2. **Check question selection logic:**
   - Current Question Engine may not adapt when primary changes
   - May need future enhancement to re-evaluate questions after location evidence

---

## Performance Impact

- Debug logging: ~1-2ms per request (minimal)
- Only executes when location complete (no overhead for incomplete workflows)
- No impact on test performance (212/212 tests still passing)

---

## Disabling Debug Logging

To disable debug output temporarily:

```python
# In workflow_engine.py, comment out the debug block:
# if location_state.is_location_complete() and len(location_state.answered_fields) == 5:
#     logger.info(...)
```

Or suppress via logging configuration:
```python
logging.getLogger(__name__).setLevel(logging.WARNING)
```

---

## Example: Real Workflow Trace

**Input:** 
- Finding: ground_glass
- Location: right (unilateral), upper, subpleural, focal, asymmetric

**Debug Output Shows:**
```
Base: NSIP +8 (ground_glass supports)
Location: NSIP -22 (focal, asymmetric, upper oppose)
Result: NSIP -14 (suppressed below scar pattern)

Ranking BEFORE location: NSIP #1
Ranking AFTER location: Scar #1 ← PRIMARY CHANGED

Clinical: ✅ Correct (focal + unilateral = localized, not diffuse ILD)
```

---

**Test It:** `python test_location_debug.py`
