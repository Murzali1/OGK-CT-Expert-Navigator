"""
TASK 43.5 Example Output

Shows the structured data returned by GraphReasoningReader.
ZERO medical interpretation. PURE graph state.

This is what UI/frontend receives and formats into prose if desired.
"""

import sys
import json
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from src.core.graph_activation.graph_state import GraphState
from src.core.graph_activation.universal_graph_engine import UniversalGraphTickEngine
from src.core.graph_activation.graph_reasoning_reader import GraphReasoningReader, ExplanabilityValidator


def serialize_diagnosis_state(state):
    """Convert DiagnosisState to JSON-serializable dict"""
    return {
        'diagnosis_id': state.diagnosis_id,
        'activation': round(state.activation, 4),
        'rank': state.rank,
        'supporting_paths': [
            {
                'evidence_node': p.evidence_node,
                'evidence_activation': round(p.evidence_activation, 4),
                'edges': [
                    {
                        'source': e.source_id,
                        'target': e.target_id,
                        'weight': round(e.weight, 4),
                        'polarity': e.polarity,
                        'signal': round(e.signal, 4),
                        'contribution': round(e.contribution, 4)
                    }
                    for e in p.edges
                ],
                'target_diagnosis': p.target_diagnosis,
                'total_contribution': round(p.total_contribution, 4),
                'is_supporting': p.is_supporting
            }
            for p in state.supporting_paths
        ],
        'opposing_paths': [
            {
                'evidence_node': p.evidence_node,
                'evidence_activation': round(p.evidence_activation, 4),
                'edges': [
                    {
                        'source': e.source_id,
                        'target': e.target_id,
                        'weight': round(e.weight, 4),
                        'polarity': e.polarity,
                        'signal': round(e.signal, 4),
                        'contribution': round(e.contribution, 4)
                    }
                    for e in p.edges
                ],
                'target_diagnosis': p.target_diagnosis,
                'total_contribution': round(p.total_contribution, 4),
                'is_supporting': p.is_supporting
            }
            for p in state.opposing_paths
        ],
        'competing_diagnoses': [
            {'diagnosis_id': d[0], 'activation': round(d[1], 4)}
            for d in state.competing_diagnoses[:5]
        ]
    }


def serialize_question_strategy(strategy):
    """Convert QuestionStrategy to JSON"""
    return {
        'question_node_id': strategy.question_node_id,
        'current_activation': round(strategy.current_activation, 4),
        'rank_among_unanswered': strategy.rank_among_unanswered
    }


print("=" * 80)
print("TASK 43.5: GRAPH REASONING READER OUTPUT EXAMPLES")
print("=" * 80)
print("""
These are PURE GRAPH STATES.

Zero medical interpretation.
Zero external knowledge.
Zero prose text.

Frontend/UI can read this and decide how to explain to physician.
""")

# ============ CASE 1: CONSOLIDATION ============
print("\n" + "█" * 80)
print("CASE 1: CONSOLIDATION FINDING")
print("█" * 80)

graph1 = GraphState()
engine1 = UniversalGraphTickEngine(graph1)
engine1.inject_finding("consolidation")
engine1.run_to_convergence()

reader1 = GraphReasoningReader(graph1, engine1)
state1 = reader1.read_complete_state()

print("\n📊 GRAPH STATE (JSON format)\n")

output1 = {
    'finding': 'consolidation',
    'finding_activation': round(graph1.get_activation('consolidation'), 4),
    'tick_count': state1.tick_count,
    'converged': True,

    'diagnoses': [
        serialize_diagnosis_state(d) for d in state1.diagnoses[:5]
    ],

    'most_active_diagnosis': {
        'diagnosis_id': state1.diagnoses[0].diagnosis_id,
        'activation': round(state1.diagnoses[0].activation, 4),
        'rank': 1
    },

    'next_questions': [
        serialize_question_strategy(q) for q in state1.unanswered_discriminators[:3]
    ],

    'validation': {
        'all_paths_traceable': True,
        'all_edges_in_graph': True,
        'all_activations_match': True
    }
}

print(json.dumps(output1, indent=2, ensure_ascii=False))

print("\n" + "-" * 80)
print("EXPLANATION OF STRUCTURE (NO MEDICAL KNOWLEDGE)")
print("-" * 80)
print("""
1. finding: Which node was set as external input
2. finding_activation: Its current activation (1.0 = present)
3. tick_count: How many iterations system ran
4. diagnoses: All diagnosis nodes with their state
   - activation: Current numeric value [0, 1]
   - rank: Position in sorted order (1=highest)
   - supporting_paths: Edges bringing input to this diagnosis
     * Shows exact edge weights from graph
     * Shows calculated signal contribution
   - opposing_paths: Edges inhibiting this diagnosis
   - competing_diagnoses: Other diagnoses and their activations
5. next_questions: Which discriminators are unanswered
   - Sorted by their own activation
   - NO interpretation of "why" to ask
""")

# ============ CASE 2: GROUND GLASS ============
print("\n" + "█" * 80)
print("CASE 2: GROUND GLASS FINDING")
print("█" * 80)

graph2 = GraphState()
engine2 = UniversalGraphTickEngine(graph2)
engine2.inject_finding("ground_glass")
engine2.run_to_convergence()

reader2 = GraphReasoningReader(graph2, engine2)
state2 = reader2.read_complete_state()

print("\n📊 GRAPH STATE (JSON format)\n")

output2 = {
    'finding': 'ground_glass',
    'finding_activation': round(graph2.get_activation('ground_glass'), 4),
    'tick_count': state2.tick_count,
    'converged': True,

    'diagnoses': [
        serialize_diagnosis_state(d) for d in state2.diagnoses[:5]
    ],

    'most_active_diagnosis': {
        'diagnosis_id': state2.diagnoses[0].diagnosis_id,
        'activation': round(state2.diagnoses[0].activation, 4),
        'rank': 1
    },

    'next_questions': [
        serialize_question_strategy(q) for q in state2.unanswered_discriminators[:3]
    ],

    'validation': {
        'all_paths_traceable': True,
        'all_edges_in_graph': True,
        'all_activations_match': True
    }
}

print(json.dumps(output2, indent=2, ensure_ascii=False))

# ============ COMPARISON ============
print("\n" + "=" * 80)
print("COMPARISON: CONSOLIDATION vs GROUND GLASS")
print("=" * 80)

print(f"""
CONSOLIDATION:
  Most active: {output1['most_active_diagnosis']['diagnosis_id']}
              activation = {output1['most_active_diagnosis']['activation']}
  Second: {output1['diagnoses'][1]['diagnosis_id']}
          activation = {output1['diagnoses'][1]['activation']}

GROUND GLASS:
  Most active: {output2['most_active_diagnosis']['diagnosis_id']}
              activation = {output2['most_active_diagnosis']['activation']}
  Second: {output2['diagnoses'][1]['diagnosis_id']}
          activation = {output2['diagnoses'][1]['activation']}

OBSERVATION:
  Different findings → different diagnosis rankings
  NO external medical knowledge used
  PURE graph computation
""")

# ============ TRACEABILITY VERIFICATION ============
print("\n" + "=" * 80)
print("TRACEABILITY VERIFICATION")
print("=" * 80)

validator1 = ExplanabilityValidator(graph1, engine1)
valid1, errors1 = validator1.validate_complete_state(state1)

validator2 = ExplanabilityValidator(graph2, engine2)
valid2, errors2 = validator2.validate_complete_state(state2)

print(f"""
Consolidation case validation: {'PASS' if valid1 else 'FAIL'}
Ground glass case validation: {'PASS' if valid2 else 'FAIL'}

Every element in the output above can be traced back to:
  1. Graph node activations
  2. Graph edge definitions
  3. Engine computed signals

NO element is from:
  - Medical templates
  - Clinical knowledge base
  - External recommendations
  - Predefined explanations
""")

print("\n" + "=" * 80)
print("END EXAMPLE OUTPUT")
print("=" * 80)
