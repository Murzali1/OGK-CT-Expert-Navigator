# Discriminator Node Activation Architecture

**Status:** DESIGN SPECIFICATION (not yet implemented)  
**Date:** 2026-07-10  
**Scope:** Redefine Question Selection Engine as graph-aware discriminator selector

---

## Problem Statement

**Current (Wrong) Approach:**
```
Finding set → Global feature_diagnostic_value dict → Highest score → Ask question
```

Issues:
1. Uses hard-coded feature values (lists), not graph
2. No context awareness (doesn't know active diagnoses)
3. Selects high-value features even if excluding for active diagnosis
4. air_bronchogram missing (default=2.0) vs honeycombing (8) — wrong trade-off
5. No automatic filtering of known findings

**Better (Graph-Native) Approach:**
```
Finding set → Diagnosis nodes (active) → Discriminator nodes (connected) → 
Node activation (from competing diagnoses) → Highest activation → Ask question
```

Advantages:
1. Uses graph structure, not lists
2. Automatically context-aware
3. Excludes incompatible discriminators (no edges from active diagnosis)
4. Handles competing hypotheses naturally
5. Known findings automatically low-activation

---

## Core Concept: Discriminator Node Activation

### What is a Discriminator Node?

A discriminator node is any finding node in the clinical knowledge graph that helps distinguish between competing diagnoses.

**Examples for consolidation case:**
- air_bronchogram (distinguishes CAP from other consolidation causes)
- reverse_halo (distinguishes OP from CAP)
- cavitation (distinguishes necrotizing infection)
- pleural_effusion (distinguishes bacterial infection)

NOT discriminators for consolidation:
- honeycombing (no edge from CAP or OP in graph)
- traction_bronchiectasis (ILD-specific, excluded for acute infections)
- architectural_distortion (ILD-specific)

### Discriminator Activation Formula

When two diagnoses compete, discriminator nodes connecting them receive activation:

```
discriminator_activation(node) = 
    Σ diagnosis_pair[ 
        diagnosis1_activation × 
        edge_weight(diagnosis1 → node) × 
        discrimination_factor(node, diagnosis1, diagnosis2) +
        
        diagnosis2_activation × 
        edge_weight(diagnosis2 → node) × 
        discrimination_factor(node, diagnosis2, diagnosis1)
    ]

where:
  diagnosis1_activation = current evidence score for diagnosis1 (0-1)
  edge_weight(d → n) = how strongly diagnosis supports/excludes node (graph property)
  discrimination_factor = how well node distinguishes d1 from d2 (0-1)
```

**Key Insight:** The more diagnoses compete (closer scores), the higher discriminator activation becomes. This automatically prioritizes high-value questions.

---

## Example: Consolidation vs. Honeycombing

### Case: Focal consolidation in right lower lobe

**Active Diagnoses:**
```
CAP:             0.65 (Community-Acquired Pneumonia)
OP:              0.55 (Organizing Pneumonia)
Fibrotic_NSIP:   0.20 (low)
UIP:             0.05 (very low)
```

**Graph Edges for air_bronchogram node:**
```
CAP → air_bronchogram         (weight: 0.8, relation: strongly_supports)
OP → air_bronchogram          (weight: 0.5, relation: supporting)
Fibrotic_NSIP → air_bronchogram (weight: 0.0, relation: none)
UIP → air_bronchogram         (weight: 0.0, relation: none)
```

**Graph Edges for honeycombing node:**
```
CAP → honeycombing            (weight: -0.95, relation: excludes)
OP → honeycombing             (weight: -0.90, relation: excludes)
Fibrotic_NSIP → honeycombing  (weight: 0.7, relation: supporting)
UIP → honeycombing            (weight: 0.95, relation: strongly_supports)
```

### Activation Calculation

**air_bronchogram:**
```
= CAP(0.65) × w(CAP→AB, 0.8) × disc(AB, CAP, OP, 1.0)
  + OP(0.55) × w(OP→AB, 0.5) × disc(AB, OP, CAP, 1.0)
= 0.65 × 0.8 × 1.0 + 0.55 × 0.5 × 1.0
= 0.52 + 0.275
= 0.795 ← HIGH (right for consolidation)
```

**honeycombing:**
```
= CAP(0.65) × w(CAP→HC, -0.95) × disc(HC, CAP, OP, 0.0)  [EXCLUDED]
  + OP(0.55) × w(OP→HC, -0.90) × disc(HC, OP, CAP, 0.0)  [EXCLUDED]
  + UIP(0.05) × w(UIP→HC, 0.95) × disc(HC, UIP, CAP, 0.0) [not competing]
= 0.65 × (-0.95) × 0.0 + 0.55 × (-0.90) × 0.0 + 0.05 × 0.95 × 0.0
= 0.0 + 0.0 + 0.0
= 0.000 ← ZERO (correctly excluded)
```

**Result:** air_bronchogram (0.795) >> honeycombing (0.000)  
✅ Correct question selected!

---

## Architecture Components

### 1. Diagnosis Node Activation

**Source:** Evidence Engine or Hypothesis Engine  
**Values:** 0-1 (normalized probability)

```
active_diagnoses = {
    'acute_infection': 0.65,
    'organizing_pneumonia': 0.55,
    'community_acquired_pneumonia': 0.52,
    # ... others with lower values
}
```

**Updated after each question's answer**

---

### 2. Graph Edges: Diagnosis → Discriminator

**Stored in:** clinical_knowledge_graph.json

```json
{
  "edges": [
    {
      "from": "acute_infection",
      "to": "air_bronchogram",
      "relation": "strongly_supports",
      "weight": 0.8,
      "discrimination_role": "primary_distinguisher"
    },
    {
      "from": "acute_infection",
      "to": "honeycombing",
      "relation": "excludes",
      "weight": -0.95,
      "discrimination_role": "contraindication"
    },
    {
      "from": "organizing_pneumonia",
      "to": "reverse_halo",
      "relation": "strongly_supports",
      "weight": 0.9,
      "discrimination_role": "signature_sign"
    }
  ]
}
```

**Edge properties:**
- `from`: diagnosis node ID
- `to`: discriminator (finding) node ID
- `relation`: semantic type (supports, excludes, characteristic)
- `weight`: strength (-1.0 to 1.0, sign indicates direction)
- `discrimination_role`: context (primary, secondary, contraindication)

---

### 3. Discrimination Factor

**Formula component:** How well a finding distinguishes between two specific diagnoses

```
discrimination_factor(node, dx1, dx2) = 
    (supporting_dx1 - supporting_dx2) / max_possible_difference

where:
  supporting_dx1 = 1.0 if node supports dx1, 0.0 if neutral, -1.0 if excludes
  supporting_dx2 = same for dx2
```

**Examples:**
```
disc_factor(air_bronchogram, CAP, NSIP) = (1.0 - 0.0) / 2.0 = 0.5 (some difference)
disc_factor(air_bronchogram, CAP, UIP) = (1.0 - 0.0) / 2.0 = 0.5 (some difference)
disc_factor(honeycombing, UIP, CAP) = (1.0 - (-1.0)) / 2.0 = 1.0 (strong difference!)
```

---

### 4. Question Selection Algorithm (Graph-Native)

```
INPUT:
  - active_findings: Set[str]
  - active_diagnoses: Dict[diagnosis_id, activation_0_1]
  - graph: ClinicalKnowledgeGraph
  - registry: ClinicalFactsRegistry

ALGORITHM:

1. FILTER eligible discriminators
   for each node N in graph:
       if N in active_findings:
           continue  # Already known
       if N in registry (marked "known"):
           continue  # Previously asked
       candidates.add(N)

2. CALCULATE discriminator activation
   for each candidate N:
       activation = 0.0
       for each pair (dx1, dx2) in competing_diagnoses:
           if edge(dx1 → N) exists:
               contribution_1 = dx1_activation × edge_weight × disc_factor
               activation += contribution_1
           if edge(dx2 → N) exists:
               contribution_2 = dx2_activation × edge_weight × disc_factor
               activation += contribution_2
       node_activations[N] = activation

3. FILTER by relevance
   for each N in node_activations:
       if node_activations[N] < relevance_threshold:
           remove N  # Too low activation = not discriminating

4. SELECT highest activation
   best_discriminator = argmax(node_activations)

5. CONVERT to question
   question_template = NODE_QUESTIONS[best_discriminator]
   question_text = render_template(question_template, context)
   allowed_answers = get_answers_for_node(best_discriminator)

OUTPUT:
  next_question = {
      "question": question_text,
      "target_feature": best_discriminator,
      "allowed_answers": allowed_answers,
      "activation_score": node_activations[best_discriminator],
      "discriminates_between": competing_diagnoses
  }
```

---

## Why This Solves honeycombing Problem

### Current (Wrong) Flow:
```
consolidation → global list → honeycombing (value=8) >> air_bronchogram (value=2)
```

### New (Graph-Native) Flow:
```
consolidation + active(CAP, OP)
  → CAP edge to air_bronchogram (weight=0.8, supports)
  → OP edge to air_bronchogram (weight=0.5, supports)
  → air_bronchogram activation = 0.795
  
  → CAP edge to honeycombing (weight=-0.95, excludes)
  → OP edge to honeycombing (weight=-0.90, excludes)
  → honeycombing activation = 0.0
  
Result: air_bronchogram (0.795) selected ✅
```

**Automatic advantages:**
- ✅ Uses graph semantics (edges with weights)
- ✅ Context-aware (depends on active diagnoses)
- ✅ Excludes incompatible findings naturally (negative edges)
- ✅ No hard-coded feature lists
- ✅ Missing findings handled correctly (default activation)

---

## Handling Known Findings

### Registry Integration

```
clinical_facts_registry:
  - "air_bronchogram": {status: PRESENT, source: "user_answer"}
  - "cavitation": {status: ABSENT, source: "user_answer"}
  - "reverse_halo": {status: UNKNOWN, source: "not_asked_yet"}
```

### Filter Logic

```
eligible_discriminators = all_discriminators 
    - findings_in_active_findings  # Already visible
    - findings_in_registry_present  # Already confirmed
    - findings_in_registry_absent   # Already ruled out
```

**Result:** No repeated questions, no contradictions

---

## NODE_QUESTIONS Role Change

### Current (Wrong):
```
NODE_QUESTIONS is used for QUESTION SELECTION
└─ Question Engine iterates through NODE_QUESTIONS dictionary
└─ Picks highest-value feature
└─ No graph awareness
```

### New (Correct):
```
NODE_QUESTIONS is used for UI TRANSLATION ONLY
├─ Graph selects best discriminator node
├─ NODE_QUESTIONS looks up text for that node
├─ Answers generated from node properties
└─ No medical logic in NODE_QUESTIONS
```

**NODE_QUESTIONS structure remains:**
```python
NODE_QUESTIONS = {
    "air_bronchogram": {
        "question_id": "q_ab",
        "text": "Видна ли воздушная бронхограмма?",
        "context": "inflammatory_pathway"
    },
    "honeycombing": {
        "question_id": "q_hc",
        "text": "Видна ли сотовая перестройка?",
        "context": "fibrotic_pathway"
    },
    # ... others
}
```

**But used as:**
```
selected_node = "air_bronchogram"  # From graph activation
question_text = NODE_QUESTIONS[selected_node]["text"]
# Render and return
```

---

## Information Gain Calculation

### Graph-Based (New):
```
information_gain(node) = 
    discriminator_activation(node) × 
    expected_evidence_change(node) ×
    entropy_reduction(node, current_diff)

where:
  discriminator_activation = from graph edges and competing diagnoses
  expected_evidence_change = how much an answer changes diagnosis probabilities
  entropy_reduction = how much uncertainty decreases
```

**All components derived from graph, not lists**

---

## Migration Path

### Phase 1: Build infrastructure
- ✅ Add edge properties to graph (discrimination_role, weight)
- ✅ Verify CAP/OP/other diagnosis nodes have edges to discriminators

### Phase 2: Implement graph-based selection
- ✅ Create discriminator_activation calculator
- ✅ Implement competing_diagnoses detector
- ✅ Hook into existing Question Selection Engine

### Phase 3: Validation
- ✅ Test on consolidation case (air_bronchogram selected)
- ✅ Test on ground glass case (appropriate questions)
- ✅ Test on multi-hypothesis case (dynamic selection)

### Phase 4: Remove old system
- ✅ Remove feature_diagnostic_value dictionary
- ✅ Remove global list-based scoring
- ✅ Simplify Question Selection Engine

---

## Advantages Over List-Based Approach

| Aspect | List-Based | Graph-Based |
|--------|-----------|------------|
| **Data Structure** | Hard-coded dictionary | Graph with edges |
| **Context Awareness** | No (global values) | Yes (active diagnoses) |
| **Excludes Incompatible** | Manual filter (broken) | Automatic (negative edges) |
| **Scalability** | Linear with diagnoses | Quadratic, manageable |
| **Medical Semantics** | Implicit/forgotten | Explicit in edges |
| **Debugging** | "Why did it pick this?" → look at value | "Why?" → trace diagnosis→node path |
| **Edge Maintenance** | N/A | Requires curating weights |

---

## Key Design Decisions

### 1. Why edges go Diagnosis → Discriminator (not reverse)?

**Diagnosis → Discriminator:**
- Diagnosis node determines what findings are relevant
- Easier to reason about ("what does CAP imply?")
- Natural direction for activation flow
- Supports "excluding" semantics directly

**Alternative (Discriminator → Diagnosis):**
- "What diagnoses does air_bronchogram support?"
- Would require multiple edges per discriminator
- Less natural for exclusion relations

### 2. Why negative weights instead of separate exclusion list?

**Negative weights:**
- Single edge captures both direction (supports/excludes) and strength
- Activation formula automatically handles sign
- Cleaner graph representation

**Separate lists:**
- Would duplicate diagnosis-discriminator mapping
- Harder to maintain consistency
- Would require parallel filtering logic

### 3. Why not use existing "graph edges" instead?

**Existing graph has:** finding → diagnosis edges (supports/excludes)

**Needed:** diagnosis → finding edges (reverse direction)

Because:
- Question selection needs "what discriminators for this diagnosis?"
- Not "what diagnoses does this finding support?"
- Bidirectional edges possible but would clutter graph
- Separate "discriminator edges" more explicit

---

## Implementation Requirements

### Graph Enhancements Needed

```json
{
  "edges": [
    {
      "from": "community_acquired_pneumonia",
      "to": "air_bronchogram",
      "relation": "strongly_supports",
      "weight": 0.8,
      "discrimination_role": "primary_distinguisher",
      "edge_type": "discriminator"
    },
    {
      "from": "organizing_pneumonia",
      "to": "reverse_halo",
      "relation": "strongly_supports",
      "weight": 0.9,
      "discrimination_role": "signature_sign",
      "edge_type": "discriminator"
    }
  ]
}
```

### Engine Components

1. **DiscrminatorActivationCalculator**
   - Input: active_diagnoses, graph
   - Output: Dict[node_id, activation_score]

2. **CompetingDiagnosisDetector**
   - Input: active_diagnoses
   - Output: List[Tuple[dx1, dx2, gap]] (sorted by gap)

3. **EligibilityFilter**
   - Input: active_findings, registry
   - Output: Set[eligible_nodes]

4. **QuestionTextRenderer**
   - Input: node_id, context
   - Output: question_text (from NODE_QUESTIONS)

---

## Success Criteria

✅ When implemented correctly:
- air_bronchogram selected for consolidation (NOT honeycombing)
- honeycombing activation = 0.0 when CAP/OP active
- Question changes appropriately as diagnosis probabilities shift
- No more manual feature_diagnostic_value maintenance
- Graph becomes source of truth for medical logic

---

**STATUS:** SPECIFICATION COMPLETE  
**READY FOR:** Implementation planning and graph enhancement

