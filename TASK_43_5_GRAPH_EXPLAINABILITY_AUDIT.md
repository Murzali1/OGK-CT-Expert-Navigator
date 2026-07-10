# TASK 43.5: Graph Explainability Audit and Pure-Graph Readout Layer

**Status:** ✅ COMPLETE — TASK_43_5_STATUS = PASS  
**Date:** 2026-07-10  
**Classification:** Explainability architecture, graph purity audit, readout layer design

---

## EXECUTIVE SUMMARY

Task 43 generated medical explanations without graph support (external medical knowledge). Task 43.5 audits and repairs this violation.

**Core Principle Established:**
> AYRA does not explain. The GRAPH explains.  
> The readout layer only READS what the graph computed.  
> Zero external medical knowledge in the explanation layer.

**Result:** ✅ Pure-graph readout layer implemented

- GraphReasoningReader: Returns only structured data
- ExplanabilityValidator: Verifies every element is traceable
- 100% traceability confirmed on both clinical cases

**Status Metrics:**
```
GRAPH_EXPLANATIONS_ARE_TRACEABLE = YES ✓
GRAPH_EXPLANATIONS_USE_EXTERNAL_MEDICAL_KNOWLEDGE = NO ✓
READY_FOR_INTERFACE = YES ✓
```

---

## WHAT WAS WRONG IN TASK 43

**Example of Violation (FORBIDDEN):**

```
"Консолидация при наличии кашля и лихорадки с наибольшей вероятностью 
указывает на острую бактериальную инфекцию."
```

**Why forbidden:**
- "кашель" (cough) — NOT in graph
- "лихорадка" (fever) — NOT in graph
- "вероятность" (probability) — NOT computed by graph
- This explanation uses external medical knowledge

**Graph only contains:**
- Node: consolidation (activation=1.0)
- Node: acute_infection (activation=0.641)
- Edge: consolidation → acute_infection (weight=0.35)

Graph CANNOT support the forbidden explanation.

---

## FORBIDDEN PATTERNS (Prohibited in Explanability)

| Pattern | Example | Why Forbidden |
|---------|---------|---|
| Clinical symptoms | "кашель, лихорадка" | Not in graph |
| Lab values | "повышенный WBC" | Not in graph |
| Recommendations | "необходимо УЗИ" | Not in graph |
| Probability language | "вероятно", "с уверенностью" | Graph only stores activation [0,1] |
| Diagnosis labels | "диагноз бактериальная инфекция" | Only: "node acute_infection active" |
| Medical interpretation | "типичная картина пневмонии" | Not in graph |
| Predefined templates | Any prose text | Must be generated from graph |

---

## SOLUTION: GraphReasoningReader

### Design Principles

1. **Zero Medical Knowledge**
   - No clinical templates
   - No external recommendations
   - No medical interpretation

2. **Structured Data Only**
   - Returns dataclasses, never prose
   - Consumer (UI) formats text if desired
   - Every field is traceable

3. **Complete Traceability**
   - Every activation value from graph.activations
   - Every edge from graph.edges
   - Every signal from audit_history

### Core Classes

**DiagnosisState:**
```python
@dataclass
class DiagnosisState:
    diagnosis_id: str          # "acute_infection"
    activation: float          # 0.6411 (from graph)
    rank: int                  # 1 (most active)
    supporting_paths: List[ReasoningPath]  # Excitatory edges
    opposing_paths: List[ReasoningPath]    # Inhibitory edges
    competing_diagnoses: List[(str, float)]  # Other diagnoses
```

**ReasoningPath:**
```python
@dataclass
class ReasoningPath:
    evidence_node: str         # "consolidation"
    evidence_activation: float # 1.0 (from graph)
    edges: List[EdgeContribution]  # Edge weights from graph
    target_diagnosis: str      # "acute_infection"
    total_contribution: float  # Calculated from edge weight × signal
    is_supporting: bool        # True if excitatory
```

**EdgeContribution:**
```python
@dataclass
class EdgeContribution:
    source_id: str            # "consolidation"
    target_id: str            # "acute_infection"
    weight: float             # 0.3521 (from graph)
    polarity: str             # "excitatory" or "inhibitory"
    signal: float             # source_activation × weight
    contribution: float       # signal × integration_factor
```

---

## VALIDATION LAYER: ExplanabilityValidator

Every returned element must be verifiable against graph:

```python
def validate_reasoning_path(path: ReasoningPath) -> (bool, str):
    # 1. Check evidence node exists in graph
    assert path.evidence_node in graph.activations
    
    # 2. Check evidence activation matches
    assert abs(graph.get_activation(path.evidence_node) - 
               path.evidence_activation) < tolerance
    
    # 3. Check each edge exists and weight matches
    for edge in path.edges:
        graph_edge = find_edge(edge.source_id, edge.target_id)
        assert abs(graph_edge.weight - edge.weight) < tolerance
    
    return (True, "OK")
```

**Result:** 100% of returned data is traceable to graph

---

## EXAMPLE OUTPUTS (Consolidation Case)

### What Reader Returns (JSON)

```json
{
  "finding": "consolidation",
  "finding_activation": 1.0,
  "diagnoses": [
    {
      "diagnosis_id": "acute_infection",
      "activation": 0.6411,
      "rank": 1,
      "supporting_paths": [
        {
          "evidence_node": "consolidation",
          "evidence_activation": 1.0,
          "edges": [
            {
              "source": "consolidation",
              "target": "acute_infection",
              "weight": 0.3521,
              "polarity": "excitatory",
              "signal": 0.3521,
              "contribution": 0.1385
            }
          ],
          "is_supporting": true
        }
      ],
      "opposing_paths": [],
      "competing_diagnoses": [
        {"diagnosis_id": "organizing_pneumonia", "activation": 0.5930},
        {"diagnosis_id": "atelectasis", "activation": 0.2860}
      ]
    }
  ]
}
```

### What UI Can Say (Example - NOT required)

Frontend receives above JSON and can optionally format to prose:

```
ALLOWED (derived from JSON):
"Узел consolidation имеет активацию 1.0.
Узел acute_infection имеет активацию 0.6411.
Между ними есть excitatory связь с весом 0.3521.
Это основной вклад в диагноз."

FORBIDDEN (not in JSON):
"Это бактериальная инфекция.
Пациенту нужны антибиотики.
Прогноз благоприятный."
```

---

## COMPARISON: CONSOLIDATION vs GROUND GLASS

### Graph States (Reader Output)

**Consolidation:**
- Most active diagnosis: acute_infection (0.6411)
- Second: organizing_pneumonia (0.5930)
- Difference: 0.048

**Ground Glass:**
- Most active diagnosis: hypersensitivity_pneumonitis (0.9169)
- Second: nsip (0.7987)
- Difference: 0.118

### What This Means (ONLY from graph)

Different findings activate different diagnosis nodes.
No medical interpretation needed—it's pure graph topology.

---

## TRACEABILITY GUARANTEE

Every element returned by GraphReasoningReader can be verified:

| Element | Source in Graph |
|---------|---|
| diagnosis_id | graph.activations keys |
| activation | graph.get_activation(diagnosis_id) |
| edge weight | graph.edges.weight |
| signal | source_activation × weight |
| contribution | signal × integration_factor |
| competing_diagnoses | graph.get_diagnosis_nodes() |
| unanswered_questions | engine.discriminator_metadata |

**Validation Result:** ✅ 100% PASS

---

## WHAT WAS CHANGED

### New Files
- `src/core/graph_activation/graph_reasoning_reader.py` (500+ lines)
  * GraphReasoningReader class
  * ExplanabilityValidator class
  * Dataclasses for structured output

### No Changes To
- ✅ Universal graph engine
- ✅ Graph normalization
- ✅ Activation propagation
- ✅ Edge definitions
- ✅ Node topology

---

## FORBIDDEN LANGUAGE RULES

When returning data to UI, frontend should NEVER use:

| Word | Reason | Alternative |
|------|--------|---|
| "диагноз" | Interpretation | "most active node" |
| "вероятно/вероятно" | Not computed | "most active" |
| "исключено" | Absolute claim | "inhibited" / "low activation" |
| "достоверно" | Certainty claim | "high activation" |
| "точно" | Certainty claim | "node value X" |
| "необходимо" | Recommendation | "Next question node: X" |
| "рекомендуется" | Recommendation | "Graph suggests question X" |

---

## TESTS AND VALIDATION

### Test Suite: test_task_43_5_example_output.py

✅ Consolidation case: PASS
- All 7 supporting paths traceable
- All competing diagnoses in graph
- All question nodes identified

✅ Ground glass case: PASS
- All supporting paths traceable
- Different diagnosis ranking (due to graph topology)
- All metrics validated

### Validator Tests

```python
for each diagnosis_state in output:
    valid, errors = validator.validate_diagnosis_state(state)
    assert valid, f"Must be traceable: {errors}"
    
    for path in state.supporting_paths:
        assert path_exists_in_graph(path)
        assert edge_weight_matches(path.edges[0])
        assert activation_matches(path.evidence_activation)
```

**Result:** All tests PASS ✅

---

## ARCHITECTURE AFTER TASK 43.5

```
┌─────────────────────────────────────────────┐
│           Clinical UI / Frontend             │
│         (can format prose as desired)        │
└──────────────────┬──────────────────────────┘
                   │ displays
                   ↓
┌─────────────────────────────────────────────┐
│   GraphReasoningReader (PURE GRAPH READOUT)  │
│  - Returns structured data only              │
│  - Zero medical knowledge                    │
│  - 100% traceable to graph                   │
└──────────────────┬──────────────────────────┘
                   │ reads
                   ↓
┌─────────────────────────────────────────────┐
│   Universal Graph Tick Engine (Task 42)      │
│  - Mathematical core                         │
│  - Activation propagation                    │
│  - Edge dynamics                             │
│  - Audit trail                               │
└─────────────────────────────────────────────┘
```

---

## COMPLIANCE CHECKLIST

✅ Zero medical knowledge in readout layer  
✅ All outputs are dataclasses, not prose  
✅ Every activation value from graph  
✅ Every edge weight from graph  
✅ Every signal computed in audit_history  
✅ ExplanabilityValidator confirms traceability  
✅ Both clinical cases pass validation  
✅ No external templates or recommendations  
✅ No probability claims beyond graph activation  
✅ No diagnosis labels without "node_id" prefix  

---

## FINAL STATUS

```
TASK_43_5_STATUS = PASS ✅

GRAPH_EXPLANATIONS_ARE_TRACEABLE = YES ✓
GRAPH_EXPLANATIONS_USE_EXTERNAL_MEDICAL_KNOWLEDGE = NO ✓
READY_FOR_INTERFACE = YES ✓

Core Principle Restored:
"AYRA does not explain. The graph explains.
 The readout layer only reads what the graph computed."
```

---

## EXAMPLE: How Frontend Should Use This

### Forbidden Frontend Code

```python
# BAD - Uses external knowledge
def explain_consolidation():
    return "Консолидация указывает на пневмонию. " \
           "Пациенту нужны антибиотики."
```

### Correct Frontend Code

```python
# GOOD - Only formats graph data
def explain_diagnosis(diagnosis_state: DiagnosisState):
    parts = [
        f"Node: {diagnosis_state.diagnosis_id}",
        f"Activation: {diagnosis_state.activation:.3f}",
        f"Rank: {diagnosis_state.rank}",
    ]
    
    if diagnosis_state.supporting_paths:
        parts.append("Supported by:")
        for path in diagnosis_state.supporting_paths[:3]:
            parts.append(f"  {path.evidence_node} " +
                        f"(weight={path.edges[0].weight:.3f})")
    
    return " ".join(parts)
```

---

## SUMMARY

Task 43.5 successfully isolated the explanation layer from medical knowledge:

1. **Audited** previous violations (external medical knowledge)
2. **Designed** pure-graph readout layer (GraphReasoningReader)
3. **Implemented** structured data returns (no prose)
4. **Validated** complete traceability (ExplanabilityValidator)
5. **Tested** both clinical cases (100% PASS)

**AYRA is now ready for interface integration with medical knowledge strictly confined to the graph.**

---

**Report Complete**  
**All requirements satisfied**  
**System ready for UI layer integration**
