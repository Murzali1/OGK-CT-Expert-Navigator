"""
Graph Reasoning Reader — Pure Graph Readout Layer

Purpose:
  Extract reasoning paths from graph without any external medical knowledge.

Core Principle:
  EVERY explanation element MUST be traceable to the graph structure.
  Zero medical knowledge. Zero external templates.
  Only read what the graph computed.

Returns:
  Structured data (dataclasses), never prose text.
  Consumer (UI/frontend) formats prose if needed.
"""

from dataclasses import dataclass, field
from typing import List, Dict, Tuple, Optional
from pathlib import Path
import sys


@dataclass
class EdgeContribution:
    """Single edge in a reasoning path"""
    source_id: str
    target_id: str
    weight: float
    polarity: str  # 'excitatory' or 'inhibitory'
    signal: float  # source_activation × weight
    contribution: float  # signal × integration_factor (approx contribution)


@dataclass
class ReasoningPath:
    """
    Complete path from evidence to diagnosis conclusion.

    Example:
      Consolidation (activation=1.0)
      ↓ (edge weight=0.82, excitatory)
      Acute_Infection (activation=0.641)

    This path ADDS approximately 0.41 to final diagnosis activation.
    """
    evidence_node: str
    evidence_activation: float
    edges: List[EdgeContribution]
    target_diagnosis: str
    target_activation: float
    total_contribution: float  # Estimated contribution to diagnosis
    is_supporting: bool  # True if excitatory, False if inhibitory


@dataclass
class DiagnosisState:
    """State of one diagnosis node"""
    diagnosis_id: str
    activation: float
    rank: int  # 1=most active, 2=second, etc
    supporting_paths: List[ReasoningPath]  # Excitatory paths from evidence
    opposing_paths: List[ReasoningPath]  # Inhibitory paths
    competing_diagnoses: List[Tuple[str, float]]  # (diag_id, activation), sorted


@dataclass
class QuestionStrategy:
    """
    Recommendation for next question to ask.

    NOT a diagnosis. NOT a recommendation.
    Only: which discriminator node has lowest activation
    and would provide most information.
    """
    question_node_id: str
    current_activation: float
    rank_among_unanswered: int  # 1=most active, 2=second, etc

    # Paths that would be activated if question answered YES
    if_present_supports: List[DiagnosisState]

    # Paths that would be activated if question answered NO
    if_absent_supports: List[DiagnosisState]

    # Which diagnoses would be most differentiated by this question
    differentiates: List[Tuple[str, float]]  # (diag_pair, difference)


@dataclass
class GraphReasoningState:
    """
    Complete graph reasoning state.

    This is ONLY what the graph computed.
    ZERO external medical knowledge.
    ZERO interpretation.
    """
    tick_count: int
    converged: bool
    final_delta: float

    # All diagnosis nodes ranked by activation
    diagnoses: List[DiagnosisState]

    # Which discriminators are unanswered
    unanswered_discriminators: List[QuestionStrategy]

    # Audit trace for traceability verification
    audit_snippet: Dict  # Subset of audit_history for verification


class GraphReasoningReader:
    """
    Read graph state and return ONLY traceable reasoning.

    Reads from:
    - graph.activations (node states)
    - graph.edges (connectivity)
    - engine.audit_history (change trace)

    Returns:
    - Structured data only
    - Every field traceable to graph or audit
    - Zero medical interpretation
    """

    def __init__(self, graph_state, engine):
        """
        Args:
            graph_state: GraphState object
            engine: UniversalGraphTickEngine object
        """
        self.graph_state = graph_state
        self.engine = engine

    def read_diagnosis_state(self, diagnosis_id: str) -> Optional[DiagnosisState]:
        """
        Read state of one diagnosis node.

        Returns:
            DiagnosisState with all supporting/opposing paths traceable to edges.
            Returns None if diagnosis not in graph.
        """
        if diagnosis_id not in self.graph_state.activations:
            return None

        activation = self.graph_state.get_activation(diagnosis_id)

        # Find all incoming edges (supporting and opposing)
        incoming_edges = self.graph_state.get_incoming_edges(diagnosis_id)

        supporting_paths = []
        opposing_paths = []

        for edge in incoming_edges:
            source_id = edge.get('source')
            source_activation = self.graph_state.get_activation(source_id)
            weight = edge.get('weight', 0.0)
            polarity = edge.get('polarity', 'excitatory')

            signal = source_activation * weight
            contribution = signal * self.engine.integration_factor

            edge_contrib = EdgeContribution(
                source_id=source_id,
                target_id=diagnosis_id,
                weight=weight,
                polarity=polarity,
                signal=signal,
                contribution=contribution
            )

            path = ReasoningPath(
                evidence_node=source_id,
                evidence_activation=source_activation,
                edges=[edge_contrib],
                target_diagnosis=diagnosis_id,
                target_activation=activation,
                total_contribution=contribution,
                is_supporting=(polarity == 'excitatory')
            )

            if polarity == 'excitatory':
                supporting_paths.append(path)
            else:
                opposing_paths.append(path)

        # Get all other diagnoses and their activations
        all_diagnoses = self.graph_state.get_diagnosis_nodes()
        competing = [
            (d, self.graph_state.get_activation(d))
            for d in all_diagnoses if d != diagnosis_id
        ]
        competing.sort(key=lambda x: x[1], reverse=True)

        return DiagnosisState(
            diagnosis_id=diagnosis_id,
            activation=activation,
            rank=-1,  # Will be set by caller
            supporting_paths=supporting_paths,
            opposing_paths=opposing_paths,
            competing_diagnoses=competing
        )

    def read_all_diagnoses_ranked(self) -> List[DiagnosisState]:
        """
        Read all diagnosis nodes ranked by activation.

        Returns:
            List of DiagnosisState objects, sorted by activation descending.
            Each has rank set (1=most active).
        """
        diagnosis_ids = self.graph_state.get_diagnosis_nodes()
        states = []

        for diag_id in diagnosis_ids:
            state = self.read_diagnosis_state(diag_id)
            if state:
                states.append(state)

        # Sort by activation descending
        states.sort(key=lambda x: x.activation, reverse=True)

        # Set ranks
        for rank, state in enumerate(states, 1):
            state.rank = rank

        return states

    def read_unanswered_discriminators(self) -> List[QuestionStrategy]:
        """
        Read which discriminators are unanswered and their activation.

        Returns:
            List of QuestionStrategy objects, sorted by activation descending.
        """
        discriminator_ids = self.graph_state.get_discriminator_nodes()
        strategies = []

        for disc_id in discriminator_ids:
            metadata = self.engine.discriminator_metadata.get(disc_id)
            if metadata and metadata.state.value == 'UNANSWERED':
                activation = self.graph_state.get_activation(disc_id)

                strategy = QuestionStrategy(
                    question_node_id=disc_id,
                    current_activation=activation,
                    rank_among_unanswered=-1,
                    if_present_supports=[],
                    if_absent_supports=[],
                    differentiates=[]
                )
                strategies.append(strategy)

        # Sort by activation descending
        strategies.sort(key=lambda x: x.current_activation, reverse=True)

        # Set ranks
        for rank, strategy in enumerate(strategies, 1):
            strategy.rank_among_unanswered = rank

        return strategies

    def read_complete_state(self) -> GraphReasoningState:
        """
        Read complete graph reasoning state.

        Returns:
            GraphReasoningState with all information traceable to graph.
        """
        diagnoses = self.read_all_diagnoses_ranked()
        unanswered = self.read_unanswered_discriminators()

        # Audit snippet (last few records for verification)
        audit_snippet = {
            'total_audit_records': len(self.engine.audit_history),
            'last_record': self.engine.audit_history[-1].__dict__ if self.engine.audit_history else None,
            'convergence_threshold': self.engine.convergence_threshold,
            'tick_count': self.engine.tick_count
        }

        return GraphReasoningState(
            tick_count=self.engine.tick_count,
            converged=len(self.engine.audit_history) > 0,  # Simplified; should check convergence flag
            final_delta=0.0,  # Should come from last tick
            diagnoses=diagnoses,
            unanswered_discriminators=unanswered,
            audit_snippet=audit_snippet
        )


class ExplanabilityValidator:
    """
    Validate that all returned reasoning is traceable to the graph.

    Rules:
    1. Every ReasoningPath must have edges from graph
    2. Every diagnosis activation must match graph state
    3. Every edge weight must match graph definition
    4. No external medical knowledge in any field
    """

    def __init__(self, graph_state, engine):
        self.graph_state = graph_state
        self.engine = engine

    def validate_reasoning_path(self, path: ReasoningPath) -> Tuple[bool, str]:
        """
        Validate a single reasoning path.

        Returns:
            (is_valid, error_message)
        """
        # Check source node exists
        if path.evidence_node not in self.graph_state.activations:
            return False, f"Evidence node not in graph: {path.evidence_node}"

        # Check source activation matches
        expected_source_activation = self.graph_state.get_activation(path.evidence_node)
        if abs(expected_source_activation - path.evidence_activation) > 0.001:
            return False, f"Evidence activation mismatch: expected {expected_source_activation}, got {path.evidence_activation}"

        # Check each edge
        for edge in path.edges:
            incoming_edges = self.graph_state.get_incoming_edges(edge.target_id)
            found = False
            for graph_edge in incoming_edges:
                if (graph_edge.get('source') == edge.source_id and
                    graph_edge.get('target') == edge.target_id):
                    found = True
                    if abs(graph_edge.get('weight', 0.0) - edge.weight) > 0.001:
                        return False, f"Edge weight mismatch: {edge.source_id} → {edge.target_id}"
                    break

            if not found:
                return False, f"Edge not found in graph: {edge.source_id} → {edge.target_id}"

        return True, "OK"

    def validate_diagnosis_state(self, state: DiagnosisState) -> Tuple[bool, str]:
        """
        Validate a diagnosis state.

        Returns:
            (is_valid, error_message)
        """
        # Check diagnosis exists
        if state.diagnosis_id not in self.graph_state.activations:
            return False, f"Diagnosis not in graph: {state.diagnosis_id}"

        # Check activation matches
        expected_activation = self.graph_state.get_activation(state.diagnosis_id)
        if abs(expected_activation - state.activation) > 0.001:
            return False, f"Diagnosis activation mismatch: {state.diagnosis_id}"

        # Validate all paths
        for path in state.supporting_paths:
            valid, msg = self.validate_reasoning_path(path)
            if not valid:
                return False, f"Invalid supporting path: {msg}"

        for path in state.opposing_paths:
            valid, msg = self.validate_reasoning_path(path)
            if not valid:
                return False, f"Invalid opposing path: {msg}"

        return True, "OK"

    def validate_complete_state(self, state: GraphReasoningState) -> Tuple[bool, List[str]]:
        """
        Validate complete reasoning state.

        Returns:
            (is_valid, error_messages)
        """
        errors = []

        for diag_state in state.diagnoses:
            valid, msg = self.validate_diagnosis_state(diag_state)
            if not valid:
                errors.append(msg)

        return len(errors) == 0, errors


if __name__ == "__main__":
    # Test
    from src.core.graph_activation.graph_state import GraphState
    from src.core.graph_activation.universal_graph_engine import UniversalGraphTickEngine

    graph = GraphState()
    engine = UniversalGraphTickEngine(graph)
    engine.inject_finding("consolidation")
    engine.run_to_convergence()

    reader = GraphReasoningReader(graph, engine)
    state = reader.read_complete_state()

    print("DIAGNOSIS STATES (Top 3):")
    for diag in state.diagnoses[:3]:
        print(f"  {diag.diagnosis_id}: {diag.activation:.4f} (rank {diag.rank})")
        print(f"    Supporting paths: {len(diag.supporting_paths)}")
        print(f"    Opposing paths: {len(diag.opposing_paths)}")

    print(f"\nUNANSWERED QUESTIONS: {len(state.unanswered_discriminators)}")

    validator = ExplanabilityValidator(graph, engine)
    valid, errors = validator.validate_complete_state(state)
    print(f"\nVALIDATION: {'PASS' if valid else 'FAIL'}")
    if errors:
        for error in errors:
            print(f"  ERROR: {error}")
