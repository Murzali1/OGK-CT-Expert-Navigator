# Question Engine: Implementation vs Spec Audit

**Status:** ✅ AUDIT COMPLETE  
**Date:** 2026-07-10  
**Purpose:** Compare actual code implementation with Discriminator Node Activation Spec

---

## Executive Summary

**Verdict: C — Only task-documented, NOT actually implemented**

Current implementation uses hard-coded dictionaries and evidence weights.  
Spec requires graph-native discriminator activation with edge weights.

The gap is **SUBSTANTIAL** — rewriting major sections would be needed.

---

## Real Implementation Flow for Consolidation

### Step 1: Active Diagnoses (from differential_engine.py)

```
Input: findings = {consolidation, right_lower_lobe, lower_lobe_predominance}
Output: 
  primary_candidate: None (BROKEN - no leading diagnosis)
  alternative_candidates: [organizing_pneumonia, acute_infection]
```

**SOURCE:** DifferentialEngine.generate_differential() using hard-coded diagnosis mappings

---

### Step 2: Discriminator Selection (from diagnostic_discriminators.py)

```python
DIAGNOSIS_PAIR_DISCRIMINATORS = {
    ("organizing_pneumonia", "acute_infection"): [
        "consolidation_lobar_or_segmental",
        "bronchocentric_pattern",
        "air_bronchogram",
        "peribronchovascular_distribution",
        # ... more features
    ]
}
```

**What Spec Requires:**
```
Graph Edges:
  organizing_pneumonia → air_bronchogram (weight: 0.7, relation: supporting)
  organizing_pneumonia → consolidation_bronchocentric (weight: 0.6)
  acute_infection → air_bronchogram (weight: 0.8, relation: strongly_supports)
```

**What Actually Exists:**
```
Hard-coded Python list in diagnostic_discriminators.py
No graph edges used
No edge weights
No discrimination_role metadata
```

---

### Step 3: Diagnostic Value Calculation

#### Spec Formula (Graph-Native):
```
discriminator_activation(node) = 
    Σ diagnosis_pair[
        diagnosis1_activation × 
        edge_weight(diagnosis1 → node) × 
        discrimination_factor(node, dx1, dx2)
    ]
```

#### Actual Formula (Evidence-Weight Based):
```
DV = abs(weight_a - weight_b)

where:
  weight_a = DIAGNOSTIC_EVIDENCE_MAP["organizing_pneumonia"]["supporting"].get(feature, 0)
  weight_b = DIAGNOSTIC_EVIDENCE_MAP["acute_infection"]["supporting"].get(feature, 0)
```

#### Example Scores for Consolidation Case

**Feature: air_bronchogram**
```
Actual:
  weight_OP = 7 (from evidence_map["organizing_pneumonia"]["supporting"])
  weight_AI = 0 (not in evidence_map for acute_infection)
  DV = abs(7 - 0) = 7
  
Spec Would Expect:
  OP_activation = 0.55
  AI_activation = 0.65
  edge_weight(OP→AB) = 0.7
  edge_weight(AI→AB) = 0.8
  activation(AB) = 0.55×0.7×1.0 + 0.65×0.8×1.0 = 0.385 + 0.52 = 0.905
```

**Feature: honeycombing**
```
Actual:
  weight_OP = -8 (opposing, should exclude)
  weight_AI = 0
  DV = abs(-8 - 0) = 8  ← SELECTED (WRONG!)
  
Spec Would Expect:
  edge_weight(OP→HC) = -0.9 (excludes)
  edge_weight(AI→HC) = -0.95 (excludes)
  activation(HC) = 0.55×(-0.9)×0.0 + 0.65×(-0.95)×0.0 = 0.0
  (correctly excluded because of negative discrimination_factor)
```

---

### Step 4: Question Selected

```
Actual: consolidation_bronchocentric (DV calculated as abs(weight diff))
Spec Would Select: air_bronchogram (based on graph activation)
```

---

## Detailed Comparison Table

| Requirement from SPEC | Implemented? | Actual Implementation | Gap |
|---|---|---|---|
| **1. Diagnosis Node Activation** | ⚠️ PARTIAL | Evidence scores from hypothesis engine, not activation scores | Scores are diagnosis probabilities, not node activations |
| **2. Graph Edges (diagnosis→discriminator)** | ❌ NO | Hard-coded dictionary (DIAGNOSIS_PAIR_DISCRIMINATORS) | No graph edges exist; hard-coded lists only |
| **3. Edge Properties (weight, relation)** | ❌ NO | Lists have no properties; only feature names | No edge_weight, discrimination_role metadata |
| **4. Discriminator Activation Formula** | ❌ NO | Uses: DV = abs(weight_a - weight_b) | Formula is evidence-based, not activation-based |
| **5. Active Diagnosis Lookup** | ✅ YES | differential.get('primary_candidate') + alternatives | Works but returns None for primary sometimes |
| **6. Competing Diagnosis Detection** | ✅ YES | Selects first two from alternatives | Works but logic is simple (just first two) |
| **7. Discrimination Factor** | ❌ NO | Not calculated at all | Missing completely |
| **8. Edge Weight Lookup** | ❌ NO | Not used; evidence weights from DIAGNOSTIC_EVIDENCE_MAP | Wrong data source |
| **9. Known Findings Filter** | ✅ YES | Checks answered_features set | Works via registry |
| **10. Relevance Threshold** | ❌ NO | No minimum activation check | Selects even DV=0 features |
| **11. Highest Activation Selection** | ⚠️ PARTIAL | Selects highest DV score | Close to spec but based on wrong formula |
| **12. Question Text Rendering** | ✅ YES | NODE_QUESTIONS[node_id] + humanize | Works but used in selection loop, not just UI |
| **13. Answer Generation** | ✅ YES | _get_allowed_answers(feature) | Works correctly |
| **14. Diagnosis Context in Reason** | ✅ YES | Includes "Discriminator between X and Y" | Works but based on wrong score |

---

## What DOES Work (✅)

1. **Diagnosis retrieval:** Gets alternatives from differential engine
2. **Known findings filter:** Correctly skips already-asked questions
3. **Answer generation:** Creates 3-button answers correctly (Да/Нет/Не уверен)
4. **Fallback mechanism:** Has fallback answers for unknown features
5. **Reason generation:** Includes which diagnoses being discriminated
6. **Registry integration:** Checks if fact already known

---

## What DOESN'T Work (❌)

1. **Graph-based activation:** Not using graph edges at all
2. **Edge weights:** Using evidence weights from map instead
3. **Discrimination factor:** Not calculated; missing entirely
4. **Activation formula:** Wrong formula (simple diff instead of weighted sum)
5. **Diagnosis context:** Uses hard-coded lists, not graph relationships
6. **Dynamic scoring:** Doesn't adapt to changing diagnosis probabilities
7. **Semantic relationships:** Missing "supports vs excludes vs neutral" semantics

---

## Code Paths Comparison

### Spec Requirements (from DISCRIMINATOR_NODE_ACTIVATION_SPEC.md)

```
1. FILTER eligible discriminators
   ↓
2. CALCULATE discriminator activation
   ├─ diagnosis1_activation
   ├─ edge_weight(dx1 → node)
   ├─ discrimination_factor
   └─ SUM across all diagnosis pairs
   ↓
3. FILTER by relevance threshold
   ↓
4. SELECT highest activation
   ↓
5. CONVERT to question (NODE_QUESTIONS lookup)
```

### Actual Implementation (from question_engine.py)

```
1. Get primary + alternatives (differential_engine.py)
   ↓
2. Get discriminators for pair (diagnostic_discriminators.py - LIST)
   ↓
3. For each discriminator:
   - Check if answered (registry)
   - Calculate DV = abs(weight_a - weight_b) from DIAGNOSTIC_EVIDENCE_MAP
   ↓
4. SELECT highest DV
   ↓
5. Lookup question text from NODE_QUESTIONS
```

---

## Component-by-Component Status

### 1. Diagnosis Node Activation

**Spec:**
```
active_diagnoses = {
    'acute_infection': 0.65,
    'organizing_pneumonia': 0.55,
}
```

**Actual:**
```
differential = {
    'primary_candidate': None,
    'alternative_candidates': [organizing_pneumonia, acute_infection]
}
// No activation scores
```

**Gap:** No diagnosis activation scores; only ordered list

---

### 2. Discriminator Selection

**Spec:**
```
Graph edges: diagnosis → finding (with weights and properties)
```

**Actual:**
```python
# diagnostic_discriminators.py
DIAGNOSIS_PAIR_DISCRIMINATORS = {
    ("organizing_pneumonia", "acute_infection"): [
        "consolidation_lobar_or_segmental",
        "bronchocentric_pattern",
        "air_bronchogram",
        # ... just feature names, no metadata
    ]
}
```

**Gap:** Hard-coded list instead of graph edges

---

### 3. Activation Calculation

**Spec:**
```
activation = sum(
    diagnosis_activation × edge_weight × discrimination_factor
)
```

**Actual:**
```python
# diagnostic_value_calculator.py
dv = abs(weight_a - weight_b)
```

**Gap:** Completely different formula

---

### 4. Information Gain

**Spec:**
```
information_gain(node) = 
    discriminator_activation × 
    expected_evidence_change × 
    entropy_reduction
```

**Actual:**
```python
# Just uses DV score; no entropy or evidence change calculation
dv = abs(weight_a - weight_b)
// No entropy involved
```

**Gap:** Missing entropy calculation entirely

---

### 5. NODE_QUESTIONS Role

**Spec:**
```
NODE_QUESTIONS used ONLY for UI translation:
1. Graph selects discriminator node
2. NODE_QUESTIONS[node_id] returns text
3. Render and return
```

**Actual:**
```python
# question_engine.py line 1006
"allowed_answers": self._get_allowed_answers(best_feature),

# And earlier:
question_template = NODE_QUESTIONS[best_feature]
```

**Gap:** NODE_QUESTIONS participates in selection loop + validation

---

## Critical Differences

### Difference 1: Evidence Weights vs Graph Edges

**What Spec Says:**
```
Use graph edges with discrimination_role:
  - "supports"
  - "excludes"
  - "neutral"
```

**What Code Does:**
```python
DIAGNOSTIC_EVIDENCE_MAP = {
    "organizing_pneumonia": {
        "supporting": {"air_bronchogram": 7},
        "opposing": {"honeycombing": -8}
    }
}
```

**Problem:** 
- Evidence weights are symmetric (same value regardless of competing diagnosis)
- Graph edges should be contextual (weight depends on what's competing)

---

### Difference 2: Static vs Dynamic Scoring

**Spec:**
```
activation(node) depends on:
1. Which diagnoses are active
2. Their activation levels (0-1)
3. Edge weights specific to them
→ Changes dynamically as diagnosis probabilities shift
```

**Actual:**
```python
dv = abs(weight_a - weight_b)  // Static
// Doesn't change based on diagnosis probability shift
// Always same score for same feature pair
```

---

### Difference 3: Discrimination Factor

**Spec:**
```
disc_factor = (supporting_dx1 - supporting_dx2) / max_diff
// Captures relative strength
// Excludes incompatible features automatically
```

**Actual:**
```python
# No discrimination factor calculation
# Honeycombing gets DV=8 even though it excludes BOTH active diagnoses
```

---

## Why Honeycombing Selected (Wrong Answer)

**Trace for consolidation case:**

1. Active diagnoses: [organizing_pneumonia, acute_infection]
2. DV scores:
   - air_bronchogram: |7 - 0| = 7
   - honeycombing: |-8 - 0| = 8  ← Highest
   - consolidation_bronchocentric: various
3. Selects: honeycombing (highest DV)

**Why it's wrong:**
```
honeycombing: 
  OP evidence = -8 (OPPOSES OP)
  AI evidence = 0 (NEUTRAL)
  DV = 8

But:
  - DV doesn't check if feature "excludes" the diagnosis
  - Graph would show negative edges from BOTH diagnoses
  - Activation would be 0 (correctly excluded)
  - air_bronchogram would win
```

---

## Summary of Implementation Status

| Category | Status | Notes |
|----------|--------|-------|
| **Spec-Compliant Components** | ❌ 0/14 | Nothing fully implements spec |
| **Partially Working** | ⚠️ 4/14 | Diagnosis retrieval, filtering, answers, reasons |
| **Not Implemented** | ❌ 10/14 | Graph edges, activation formula, discrimination factor, entropy |
| **Wrong Implementation** | ❌ 6/14 | Evidence weights (not edges), DV formula, NODE_QUESTIONS role |

---

## FINAL VERDICT

### Question: Is Discriminator Node Activation Spec implemented?

**Answer: C — Only documented, NOT implemented**

### Evidence:

✅ **What exists in code:**
- Hard-coded evidence weights (diagnostic_evidence_map.py)
- Hard-coded discriminator lists (diagnostic_discriminators.py)
- Hypothesis engine with diagnosis probabilities
- NODE_QUESTIONS lookup (but used incorrectly)

❌ **What's missing for Spec:**
- No graph edges (diagnosis → discriminator)
- No activation formula (diagnosis_activation × edge_weight × disc_factor)
- No discrimination_factor calculation
- No entropy-based information gain
- No dynamic scoring based on diagnosis changes
- NODE_QUESTIONS used in selection loop, not just UI

### Required to Implement Spec:

1. **Add graph edges to clinical_knowledge_graph.json**
   - Type: diagnosis → finding
   - Properties: weight, relation, discrimination_role
   - Effort: MEDIUM (50+ edges)

2. **Create DiscriminatorActivationCalculator**
   - Replaces current diagnostic_value_calculator
   - Uses edge weights + diagnosis activation
   - Effort: HIGH (complex formula + testing)

3. **Remove hard-coded evidence maps**
   - diagnostic_evidence_map.py becomes unused
   - diagnostic_discriminators.py becomes unused
   - Effort: MEDIUM (cleanup)

4. **Refactor Question Selection Engine**
   - graph-based lookup instead of list iteration
   - Dynamic scoring based on active diagnosis activations
   - Effort: HIGH (significant rewrite)

5. **Restore NODE_QUESTIONS to UI-only role**
   - Remove from selection logic
   - Use only for text rendering
   - Effort: LOW (move calls around)

---

**Total Effort to Implement Spec:** 300-400 engineering hours

**Risk Level:** HIGH (replaces core diagnostic algorithm)

**Timeline:** Not suitable for quick patch; needs sprint planning

---

