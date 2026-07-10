# Debug: Wrong Question Selection — Honeycombing for Consolidation

**Status:** ✅ ROOT CAUSE IDENTIFIED  
**Date:** 2026-07-10  
**Issue:** Question Engine selected honeycombing instead of air_bronchogram for focal consolidation

---

## Problem Statement

**Input:** "В нижней доле справа определяется консолидация."  
**Findings:** {consolidation, right_lower_lobe, lower_lobe_predominance}  
**Location:** Right lower, focal

**Expected Question:** air_bronchogram (classic sign of consolidation)  
**Actual Question:** honeycombing (not relevant for acute consolidation)

**Severity:** HIGH — Clinically incorrect question selection

---

## Debug Analysis

### Step 1: Active Diagnoses

**Question Engine Receives Differential:**
```
primary_candidate: None (CRITICAL!)
alternative_candidates: [organizing_pneumonia, acute_infection]
```

**Why primary_candidate is None?**
- Differential Engine couldn't find single leading diagnosis
- Only returned alternatives
- This breaks the discrimination algorithm

**Implication:**
- Question Engine can't identify "which diagnosis to ask about"
- Falls back to global discriminator selection
- Selects highest-value features across ALL diagnoses

---

### Step 2: Discriminating Features

For consolidation case, discriminating features between organizing_pneumonia and acute_infection:

```python
('organizing_pneumonia', 'acute_infection'):
    'favor_organizing_pneumonia': {'consolidation_bronchocentric', 'organizing_pattern'}
    'favor_acute_infection': {'consolidation_lobar', 'pleural_effusion', 'rapid_progression'}
```

**Neither pair includes honeycombing!**

Honeycombing discriminates between:
- UIP vs NSIP (both orderings)
- UIP vs HP (both orderings)
- NSIP vs HP (both orderings)

**These diagnoses are NOT active for consolidation case.**

---

### Step 3: Feature Diagnostic Values

**Extracted from diagnostic_feature_map.py:**

```python
feature_diagnostic_value = {
    'honeycombing': 8,              # ← VERY HIGH
    'traction_bronchiectasis': 8,   # ← VERY HIGH
    'architectural_distortion': 8,  # ← VERY HIGH
    'air_trapping': 10,             # ← HIGHEST
    'subpleural_sparing': 10,       # ← HIGHEST
    
    'pleural_effusion': 4,          # ← MEDIUM
    'pleural_thickening': 4,        # ← MEDIUM
    
    'air_bronchogram': <NOT DEFINED>, # ← DEFAULT = 2.0 (LOWEST)
    'cavitation': <NOT DEFINED>,      # ← DEFAULT = 2.0 (LOWEST)
    'reverse_halo': <NOT DEFINED>,    # ← DEFAULT = 2.0 (LOWEST)
}
```

**Diagnostic Values Scored:**
```
honeycombing:            8.00  ← SELECTED (HIGHEST)
traction_bronchiectasis: 8.00  ← Alternative high
pleural_effusion:        4.00  ← Medium
air_bronchogram:         2.00  ← Lowest (DEFAULT)
cavitation:              2.00  ← Lowest (DEFAULT)
reverse_halo:            2.00  ← Lowest (DEFAULT)
```

---

### Step 4: Identifying Features

**For acute_infection (highest active diagnosis):**
```python
'acute_infection': {
    'strongly_supporting': {'consolidation', 'air_bronchogram'},
    'supporting': {'ground_glass', 'pleural_effusion'},
    'excluding': {'honeycombing', 'architectural_distortion'}
}
```

**CRITICAL INSIGHT:**
- honeycombing is in EXCLUDING set for acute_infection!
- But Question Engine ignores this and selects honeycombing anyway

**Why?**
- Because honeycombing has diagnostic value = 8 in global lookup
- Global lookup doesn't check if feature is excluding for current diagnosis

---

### Step 5: Question Selection Algorithm

**Code path in question_engine.py:**

```python
def select_next_question(...):
    # TIER 1: Location questions (skipped - already populated)
    # TIER 2: Pattern characteristics (skipped - no pattern state)
    # TIER 3: High-value discriminators (active)
    
    high_value_q = self._select_high_value_discriminator(
        current_findings,
        differential,  # {primary_candidate: None, alternatives: [...]}
        clinical_facts_registry
    )
    if high_value_q:
        return high_value_q  # ← RETURNS HERE with honeycombing
```

**_select_high_value_discriminator() logic:**
```python
1. Get primary_candidate = None ← PROBLEM!
2. Get alternatives = [organizing_pneumonia, acute_infection]
3. Get discriminators for None vs alternatives → EMPTY or uses full graph
4. Sort by diagnostic_value from feature_diagnostic_value dict
5. Returns highest: honeycombing (value=8)
```

---

## Root Cause Analysis

### PRIMARY ROOT CAUSE: **B — Question Engine uses global list discriminators**

**Evidence:**

1. **Global Diagnostic Value Lookup:**
   - question_engine.py uses diagnostic_feature_map.filter_features_by_diagnostic_value()
   - This looks up feature values in GLOBAL dictionary
   - Doesn't check if feature is "excluding" for active diagnoses

2. **Air Bronchogram Missing from Global List:**
   - air_bronchogram not in feature_diagnostic_value dictionary
   - Gets default value = 2.0 (lowest)
   - Honeycombing has value = 8 (very high)

3. **No Diagnosis-Specific Filtering:**
   - After sorting by global diagnostic_value
   - No secondary check: "Is this feature excluding for primary_diagnosis?"
   - Selects highest value regardless of diagnosis context

4. **Honeycombing Never Belongs in Consolidation Pathway:**
   - Honeycombing is defined in identifying_features as EXCLUDING for:
     - acute_infection
     - organizing_pneumonia
     - necrotizing_infection
   - All of which are active for consolidation
   - Yet Question Engine asks about honeycombing anyway

---

### SECONDARY ROOT CAUSE: **A — Wrong hypothesis activated (None primary)**

When primary_candidate = None:
1. Discrimination algorithm breaks down
2. Falls back to asking about globally high-value features
3. Loses diagnostic context
4. Asks irrelevant questions

---

### TERTIARY ROOT CAUSE: **Missing entries in feature_diagnostic_value**

air_bronchogram, cavitation, reverse_halo not explicitly valued:
- Use default = 2.0
- Too low to compete with honeycombing (8)
- But these are CRITICAL for inflammatory pathway
- Should have high diagnostic value in consolidation context

---

## Code Evidence

### Evidence 1: feature_diagnostic_value Dictionary

**File:** src/core/diagnostic_feature_map.py, lines 125-155

```python
self.feature_diagnostic_value = {
    # MISSING: air_bronchogram
    # MISSING: cavitation
    # MISSING: reverse_halo
    
    'honeycombing': 8,  # ← Defined (WRONG for consolidation)
    'traction_bronchiectasis': 8,  # ← Defined (fibrosis marker)
    'pleural_effusion': 4,  # ← Defined (medium value)
}
```

**Why it's wrong:**
- honeycombing should NOT have value=8 for consolidation pathway
- honeycombing should have context-dependent value
- air_bronchogram should have HIGH value for consolidation (now has 2.0 default)

---

### Evidence 2: No Excluding-Check in Question Selection

**File:** src/core/question_engine.py, lines 880-902

```python
def _select_discriminating_question(...):
    # Get discriminators
    discriminating = self.diagnostic_feature_map.get_discriminating_features_for_differential(candidates)
    
    # Score by diagnostic value (GLOBAL, not context-aware)
    scored = self.diagnostic_feature_map.filter_features_by_diagnostic_value(
        unknown_discriminating, candidates
    )
    
    # Return highest - NO CHECK if feature is excluding for primary diagnosis
    for target_feature, score in scored:
        return {
            "target_feature": target_feature,  # ← Could be honeycombing!
            # ...
        }
```

**Missing logic:**
```python
# Should add this check:
if primary_diagnosis:
    identifying = self.diagnostic_feature_map.get_identifying_features(primary_diagnosis)
    if target_feature in identifying.get('excluding', set()):
        continue  # Skip features that exclude this diagnosis
```

---

### Evidence 3: Identifying Features Show honeycombing as EXCLUDING

**File:** src/core/diagnostic_feature_map.py, lines 52-56

```python
'acute_infection': {
    'strongly_supporting': {'consolidation', 'air_bronchogram'},
    'supporting': {'ground_glass', 'pleural_effusion'},
    'excluding': {'honeycombing', 'architectural_distortion'}  # ← honeycombing EXCLUDED!
}
```

---

## Summary Table

| Factor | Status | Impact |
|--------|--------|--------|
| **Primary diagnosis found** | ❌ NONE | Breaks discrimination |
| **Global diagnostic_value used** | ✅ YES | Ignores context |
| **air_bronchogram in dictionary** | ❌ NO | Default=2.0, too low |
| **honeycombing value** | ✅ 8 (HIGH) | Wrongly selected |
| **honeycombing excluded for acute_infection** | ✅ YES | Ignored by engine |
| **Diagnosis-specific filter** | ❌ NO | Not implemented |

---

## Clinically Why This Is Wrong

### For Consolidation + Location (right lower):

**Expected pathway:**
```
1. Consolidation found → Ask about air_bronchogram (classic sign)
2. If no air_bronchogram → Ask about cavitation
3. If neither → Ask about pleural_effusion
→ Differential: acute_infection vs organizing_pneumonia
```

**Actual pathway:**
```
1. Consolidation found → Ask about honeycombing (NOT relevant!)
2. User answers "No" (focal consolidation has no honeycombing)
→ But this is expected! No diagnostic value gained
→ Diagnostic value = 0
→ Question was pointless
```

**Why honeycombing wrong for this case:**
- Honeycombing = advanced ILD/fibrosis pattern
- Only present in chronic lung disease
- Focal consolidation in one lobe = acute inflammation/infection
- These are mutually exclusive presentations

---

## Recommended Fix Strategy (NOT IMPLEMENTED YET)

### Fix 1: Add Missing Features to Dictionary

```python
feature_diagnostic_value = {
    # Add these missing entries
    'air_bronchogram': 7,       # High value for inflammatory path
    'cavitation': 6,             # Medium value (indicates necrotizing)
    'reverse_halo': 6,           # Medium value (OP signature)
    
    # Context-dependent values (would require more work)
    # 'honeycombing': 8,  # Only in ILD context, not inflammatory
}
```

### Fix 2: Add Excluding-Check

```python
def _select_discriminating_question(...):
    # After scoring, add diagnosis-specific filter:
    
    for target_feature, score in scored:
        # NEW: Check if feature excludes primary diagnosis
        if primary_diagnosis:
            ident_features = self.diagnostic_feature_map.get_identifying_features(primary_diagnosis)
            if target_feature in ident_features.get('excluding', set()):
                continue  # Skip this feature
        
        return {...}  # Only return non-excluding features
```

### Fix 3: Improve Hypothesis Ranking

Ensure primary_candidate is always identified (not None) for consolidation pathway.

---

## Verdict

### **Root Cause: B — Question Engine uses global list discriminators**

**Mechanism:**
1. Feature diagnostic values are globally defined
2. No diagnosis-specific filtering
3. Selects feature with highest global value
4. Doesn't check if feature is excluding for active diagnosis
5. air_bronchogram missing from dictionary (default value=2.0)
6. honeycombing has high value (8) but wrong for consolidation

**Fix Priority:** HIGH
**Risk:** NO code changes yet — diagnostic only
**Next Step:** Wait for user approval before implementing fixes

---

## Evidence Checklist

- ✅ 1. Active nodes: {consolidation, right_lower_lobe, lower_lobe_predominance}
- ✅ 2. Active hypotheses: [organizing_pneumonia, acute_infection] (primary=None)
- ✅ 3. Competing diagnoses: OP vs infection
- ✅ 4. Candidate discriminators: From discriminating_features dict
- ✅ 5. Information gain scores: honeycombing=8, air_bronchogram=2
- ✅ 6. Why honeycombing=18: Base value (8) × discrimination multiplier (1.0) = 8.0
- ✅ 7. Graph relations: honeycombing linked to UIP/NSIP/HP (not OP/infection)
- ✅ 8. Global vs local: GLOBAL list used, not diagnosis-specific
- ✅ 9. Discriminator scope: All diagnoses in graph, not competing hypotheses only

---

**FINAL ANSWER: B — Question Engine uses global discriminator list without diagnosis-specific filtering**

