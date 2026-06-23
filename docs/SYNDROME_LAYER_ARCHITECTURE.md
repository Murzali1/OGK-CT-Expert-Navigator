# Syndrome Layer Architecture — Refined Clinical Logic

**Date:** 2026-06-22  
**Status:** Design & Implementation  
**Goal:** Bridge Findings → Syndromes → Diagnoses with realistic clinical criteria  

---

## Problem Statement

### Current Issue: Over-Diagnosis of UIP

**Test Case:**
```
Findings:
  • subpleural location
  • upper lung predominance
  • focal distribution
  • unilateral
  • mild severity
  • architectural distortion
  • NO traction bronchiectasis
  • NO honeycombing
  • NO air trapping
  • NO ground glass

Current Output: Indeterminate UIP ❌

Clinical Reality: This is clearly POST-INFLAMMATORY SCARRING, not UIP ✓
```

### Root Cause

Syndrome Engine assigns "indeterminate_uip" based ONLY on presence of:
- `reticulation` → Present ✓

Completely ignores:
- Strong negative findings (no traction, no honeycombing, no air trapping)
- Distribution (unilateral, focal, upper lobe)
- Severity (mild)
- Localization (subpleural)

**Clinical Truth:** UIP requires evidence of progressive fibrosis, not just presence of reticulation.

---

## Solution: Syndrome Layer

Intermediate semantic layer between Findings and Diagnoses:

```
Medical Findings (low-level imaging features)
         ↓
[SYNDROME LAYER - refined clinical logic]
         ↓
Clinical Syndromes (pattern recognition)
         ↓
Differential Diagnoses (treatment planning)
```

### Key Change

Move from **binary presence/absence** to **pattern-based reasoning**:

**Old Logic:**
```python
if 'reticulation' in findings:
    return 'indeterminate_uip'  # Too simple!
```

**New Logic:**
```python
syndrome = analyze_pattern(findings)

if syndrome == 'localized_fibrotic_scar_pattern':
    return ['indeterminate_uip', 'post_inflammatory_fibrosis', 'residual_scar']
elif syndrome == 'definite_uip_pattern':
    return ['definite_uip']
elif syndrome == 'probable_uip_pattern':
    return ['probable_uip', 'fibrotic_nsip']
# ... etc
```

---

## ILD Syndrome Definitions

### 1. DEFINITE UIP PATTERN

**Criteria (ALL required):**
- Bilateral distribution ✓
- Basal predominance ✓
- Reticulation present ✓
- Honeycombing present ✓
- Traction bronchiectasis present ✓

**Associated Diagnoses:**
- Usual Interstitial Pneumonia (UIP)
- Idiopathic Pulmonary Fibrosis (IPF)

**Clinical Significance:** High probability of progressive fibrosis requiring treatment.

---

### 2. PROBABLE UIP PATTERN

**Criteria (ALL required):**
- Bilateral distribution ✓
- Basal predominance ✓
- Reticulation present ✓
- Traction bronchiectasis present ✓

**Exclusions (ANY present = not probable UIP):**
- Honeycombing absent (should be present for definite)
- Upper lobe predominance (UIP is basal)
- Extensive ground glass (suggests NSIP)

**Associated Diagnoses:**
- Probable UIP Pattern
- Fibrotic NSIP
- Connective tissue disease-related ILD

**Clinical Significance:** Moderate probability of fibrosis; requires clinical correlation.

---

### 3. INDETERMINATE UIP PATTERN

**Criteria (requirements relaxed):**
- Reticulation present ✓
- Bilateral OR unilateral (not specific) ⚠
- Any predominance (not specific) ⚠

**Exclusions (ANY present = suggests alternative):**
- No exclusions — catches ambiguous cases

**Associated Diagnoses:**
- Indeterminate for UIP
- Fibrotic NSIP
- Organizing pneumonia
- Infection

**Clinical Significance:** Insufficient data; needs clinical context.

---

### 4. LOCALIZED FIBROTIC SCAR PATTERN (NEW)

**Criteria (ALL required):**
- Focal distribution ✓
- Unilateral OR upper lobe ✓
- Mild severity ✓
- Architectural distortion ✓

**Strong Negatives (if ANY two present, confirms pattern):**
- No traction bronchiectasis ✓
- No honeycombing ✓
- No air trapping ✓
- No ground glass ✓

**Associated Diagnoses:**
- Residual post-inflammatory fibrosis
- Localized pneumofibrosis
- Scar-like fibrosis
- Non-progressive fibrosis

**Clinical Significance:** Non-progressive scarring; observation vs. supportive care only.

---

### 5. FIBROTIC HP PATTERN

**Criteria (ALL required):**
- Reticulation present ✓
- Air trapping present ✓
- Upper lobe OR centrilobular distribution ✓

**Associated Diagnoses:**
- Fibrotic Hypersensitivity Pneumonitis
- Fibrotic extrinsic allergic alveolitis

**Clinical Significance:** Environmental exposure history crucial; antigen avoidance curative.

---

### 6. FIBROTIC NSIP PATTERN

**Criteria (ALL required):**
- Reticulation present ✓
- Ground glass present ✓
- Bilateral distribution ✓

**Exclusions:**
- Honeycombing absent (if present → probable UIP)
- Extensive air trapping (if present → HP)

**Associated Diagnoses:**
- Fibrotic Non-Specific Interstitial Pneumonia
- Connective tissue disease-related ILD
- Drug-induced ILD

**Clinical Significance:** Better prognosis than UIP; responds to immunosuppression.

---

### 7. ORGANIZING PNEUMONIA PATTERN

**Criteria:**
- Consolidation present ✓
- Bronchial distribution OR subpleural ✓
- Air bronchogram present ✓

**Associated Diagnoses:**
- Organizing Pneumonia (OP)
- Cryptogenic Organizing Pneumonia (COP)
- Drug-induced OP

**Clinical Significance:** Treatable; corticosteroid responsive.

---

### 8. INFECTION PATTERN (Acute)

**Criteria:**
- Consolidation OR ground glass ✓
- Centrilobular or random distribution ✓

**Associated Diagnoses:**
- Bacterial pneumonia
- Viral pneumonia
- Fungal infection (context-dependent)

**Clinical Significance:** Acute infection; requires antibiotic/antifungal therapy.

---

### 9. INFECTION PATTERN (Necrotizing)

**Criteria:**
- Consolidation ✓
- Cavitation present ✓
- Pleural effusion present ✓

**Associated Diagnoses:**
- Necrotizing infection (TB, aspergillus, etc.)
- Abscess

**Clinical Significance:** Critical/severe; urgent intervention needed.

---

## Revised UIP Criteria

### What REQUIRES for UIP Diagnosis

**Definite UIP (all required):**
1. Bilateral distribution (not unilateral)
2. Basal predominance (not upper, not focal)
3. Traction bronchiectasis (not absent)
4. Honeycombing (not absent)
5. Reticulation (expected finding)

**Probable UIP (all required):**
1. Bilateral distribution
2. Basal predominance
3. Traction bronchiectasis
4. Reticulation
5. (Honeycombing may be absent, but no extensive ground glass)

### What EXCLUDES UIP Diagnosis

Any TWO of:
- Unilateral distribution
- Focal/upper lobe location
- NO traction bronchiectasis
- NO honeycombing
- Mild severity
- Negative air trapping

**Clinical Logic:**
- UIP = Progressive, bilateral, basal, with traction + honeycombing
- NOT = Localized, unilateral, focal, without traction/honeycombing

---

## Implementation: Syndrome Rules Engine

```python
class SyndromeLayer:
    """
    Analyzes findings patterns and assigns clinical syndromes.
    Bridges imaging findings to diagnostic categories.
    """
    
    def identify_syndrome(findings: Set[str]) -> str:
        """Determine which syndrome pattern findings match.
        
        Returns: syndrome_id ('definite_uip', 'localized_scar', etc.)
        """
        
        # Check for definite UIP
        if has_all(findings, [
            'bilateral_distribution',
            'basal_predominance',
            'reticulation',
            'honeycombing',
            'traction_bronchiectasis'
        ]):
            return 'definite_uip'
        
        # Check for localized scar (NEW)
        if has_all(findings, [
            'focal_OR_upper_distribution',
            'unilateral_OR_upper',
            'mild_severity',
            'architectural_distortion'
        ]) and has_any_negatives(findings, [
            'no_traction_bronchiectasis',
            'no_honeycombing',
            'no_air_trapping'
        ], min_count=2):
            return 'localized_fibrotic_scar_pattern'
        
        # Check for probable UIP
        if has_all(findings, [
            'bilateral_distribution',
            'basal_predominance',
            'reticulation',
            'traction_bronchiectasis'
        ]) and not any_exclusions(findings):
            return 'probable_uip'
        
        # Check for fibrotic HP
        if has_all(findings, [
            'reticulation',
            'air_trapping',
            'upper_OR_centrilobular'
        ]):
            return 'fibrotic_hp'
        
        # Default: indeterminate
        return 'indeterminate_uip'
```

---

## Testing: Clinical Realism

### Test Case 1: Localized Scar (should NOT be UIP)

```
Findings:
  • reticulation (present)
  • subpleural (location)
  • upper lobe (distribution)
  • focal (extent)
  • unilateral (laterality)
  • mild (severity)
  • architectural_distortion (present)
  • no_traction_bronchiectasis (strong negative)
  • no_honeycombing (strong negative)
  • no_air_trapping (strong negative)
  • no_ground_glass (strong negative)

Expected Syndrome: localized_fibrotic_scar_pattern ✓
Expected Diagnoses: post_inflammatory_fibrosis, residual_scarring ✓
NOT: indeterminate_uip ✓
```

### Test Case 2: Definite UIP (should be UIP)

```
Findings:
  • reticulation (present)
  • bilateral (distribution)
  • basal (predominance)
  • honeycombing (present)
  • traction_bronchiectasis (present)

Expected Syndrome: definite_uip ✓
Expected Diagnoses: usual_interstitial_pneumonia ✓
```

### Test Case 3: Probable UIP (should be probable, not definite)

```
Findings:
  • reticulation (present)
  • bilateral (distribution)
  • basal (predominance)
  • traction_bronchiectasis (present)
  • no_honeycombing (absent)
  • moderate_severity
  • ground_glass_absent

Expected Syndrome: probable_uip ✓
Expected Diagnoses: probable_uip, fibrotic_nsip ✓
NOT: definite_uip ✓
```

---

## Clinical Validation

### UIP Classification Standards (ATS/ERS/JRS/ALAT 2018)

Our implementation aligns with:
- **Definite UIP:** Requires bilateral, basal, honeycombing + traction
- **Probable UIP:** Bilateral, basal, traction (may lack honeycombing)
- **Indeterminate:** Ambiguous findings
- **NOT UIP:** Atypical features, upper lobe, unilateral, focal

### Scar Pattern (NEW addition)

Not in official ATS classification but clinically important:
- Post-infectious scar
- Post-inflammatory fibrosis
- Occupational exposure sequelae
- Non-progressive course

---

## Migration Path

### Phase 1: Add Syndrome Layer (THIS TASK)
- Implement SyndromeLayer class
- Add localized_scar_pattern syndrome
- Revise UIP criteria

### Phase 2: Update Syndrome Engine
- Replace simple `if reticulation` logic
- Use SyndromeLayer for pattern detection
- Maintain backwards compatibility

### Phase 3: Validation
- Test against clinical cases
- Verify no regression in existing tests
- Confirm UIP diagnosis more conservative

---

## Files to Create/Modify

### Create:
- `src/core/syndrome_layer.py` — Syndrome pattern detection

### Modify:
- `src/core/syndrome_engine.py` — Integrate SyndromeLayer
- `src/data/rules/` — Add localized_scar_pattern syndrome rules

### Update:
- Tests to verify new syndrome detection
- Documentation of syndrome definitions

---

## Conclusion

Syndrome Layer provides:
✅ Clinically realistic pattern recognition  
✅ Strong negative finding weighting  
✅ Intermediate semantic level (findings → syndromes → diagnoses)  
✅ Conservative UIP diagnosis (requires strong evidence)  
✅ Support for non-progressive scarring patterns  

**Result:** System moves from overly permissive "any reticulation = UIP" to nuanced "only strong bilateral basal traction + honeycombing = UIP"

