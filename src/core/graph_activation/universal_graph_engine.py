"""
Universal Graph Tick Engine

Implements the finalized mathematical model from Tasks 39B and 39C.

Core principle:
  - Every node uses ONE universal activation equation
  - All nodes update SIMULTANEOUSLY each tick
  - Permanent edges carry weighted signals (no decay)
  - Transient activation decays based on time without signals
  - NO node-type-specific behavior
  - NO procedural question selection
  - Graph state determines next question through readout only
"""

import math
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple
from enum import Enum


class AnswerState(Enum):
    """Fixed global answer states for all discriminators"""
    UNANSWERED = "UNANSWERED"
    ANSWERED_YES = "ANSWERED_YES"
    ANSWERED_NO = "ANSWERED_NO"
    ANSWERED_UNCERTAIN = "ANSWERED_UNCERTAIN"


class Polarity(Enum):
    """Edge polarity (permanent, unchanging)"""
    EXCITATORY = 1.0
    INHIBITORY = -1.0


@dataclass
class UniversalNodeState:
    """
    UNIVERSAL node state - used for ALL nodes.

    Every node in the graph uses exactly this state.
    No semantic activation components.
    No node-type-specific fields.
    """
    node_id: str
    activation: float = 0.0
    previous_activation: float = 0.0
    label_ru: str = ""
    node_type: str = ""  # For readout filtering only, never in computation


@dataclass
class PermanentEdge:
    """
    Permanent edge (set at graph initialization, never changes).

    Weight and polarity are fixed.
    No calendar-time decay.
    """
    source_id: str
    target_id: str
    weight: float  # ∈ [0, 1]
    polarity: Polarity
    relation: str = ""  # For documentation only


@dataclass
class DiscriminatorMetadata:
    """
    Case-specific metadata for discriminators.

    This is NOT part of the graph.
    It manages UI interaction only.
    It MUST NOT affect activation computation.
    """
    discriminator_id: str
    state: AnswerState = AnswerState.UNANSWERED
    answered_at: Optional[float] = None
    answer_value: Optional[str] = None  # YES, NO, or UNCERTAIN


@dataclass
class ActivationRecord:
    """Audit record for one tick of one node"""
    tick: int
    node_id: str
    previous_activation: float
    incoming_positive_signal: float
    incoming_negative_signal: float
    net_incoming_signal: float
    new_activation: float
    activation_delta: float
    incoming_edges: List[Dict] = field(default_factory=list)


class UniversalGraphTickEngine:
    """
    Universal graph tick engine.

    Implements the finalized mathematical model with:
    - One universal update equation for all nodes
    - Synchronous simultaneous updates
    - Fixed permanent edges (no decay with time)
    - Transient activation decay based on signal presence
    - Bounded [0, 1] activations
    - Complete audit trail
    """

    def __init__(self, graph_state):
        """
        Initialize with graph state.

        Args:
            graph_state: GraphState object containing nodes and edges
        """
        self.graph_state = graph_state
        self.tick_count = 0
        self.audit_history: List[ActivationRecord] = []
        self.discriminator_metadata: Dict[str, DiscriminatorMetadata] = {}

        # Case-execution parameters
        self.max_ticks = 1000
        self.convergence_threshold = 1e-6
        self.decay_constant_lambda = 0.5  # day^-1, converted to per-tick

        # Precompute decay factors for typical Δt values
        # Δt = 1 reasoning step (abstract, not calendar time)
        self.decay_factor = math.exp(-self.decay_constant_lambda)  # e^(-0.5) ≈ 0.6065
        self.integration_factor = 1.0 - self.decay_factor  # ≈ 0.3935

        # Initialize discriminator metadata for all discriminator nodes
        for node_id, node in self.graph_state.activations.items():
            if node.node_type == "discriminator":
                self.discriminator_metadata[node_id] = DiscriminatorMetadata(
                    discriminator_id=node_id
                )

        # External persistent inputs (evidence that doesn't decay)
        # Maps node_id → external_input_value (1.0 for presence, 0.0 for absence)
        self.case_input_vector: Dict[str, float] = {}

    def universal_update_equation(self,
                                 old_activation: float,
                                 incoming_signal: float) -> float:
        """
        UNIVERSAL NODE UPDATE EQUATION

        Applied to EVERY node identically.
        No node-type checks.
        No special cases.

        Formula from Task 39C:

        a(n, t+Δt) = clamp(
          a(n, t) × e^(-λ) +
          incoming_signal × (1 - e^(-λ)),
          0, 1
        )

        Args:
            old_activation: Previous activation value ∈ [0, 1]
            incoming_signal: Sum of all incoming signals (can be negative)

        Returns:
            New activation value ∈ [0, 1]
        """
        new_activation = (
            old_activation * self.decay_factor +
            incoming_signal * self.integration_factor
        )
        return self._clamp(new_activation, 0.0, 1.0)

    @staticmethod
    def _clamp(value: float, min_val: float, max_val: float) -> float:
        """Clamp value to [min_val, max_val]"""
        return max(min_val, min(max_val, value))

    def calculate_incoming_signal(self, node_id: str,
                                 activation_snapshot: Dict[str, float]) -> Tuple[float, float, float]:
        """
        Calculate incoming signal to a node.

        Sum all incoming edges, separating positive and negative contributions.
        Also adds external input if this node has persistent evidence.

        Args:
            node_id: Target node
            activation_snapshot: Current activations (read-only snapshot from previous tick)

        Returns:
            Tuple of (positive_signal, negative_signal, net_signal)
        """
        positive_signal = 0.0
        negative_signal = 0.0

        incoming_edges = self.graph_state.get_incoming_edges(node_id)

        for edge in incoming_edges:
            source_id = edge.get('source')
            source_activation = activation_snapshot.get(source_id, 0.0)
            weight = edge.get('weight', 0.0)
            polarity = edge.get('polarity', 'excitatory')

            # Calculate signal
            signal = source_activation * weight

            if polarity == 'excitatory':
                positive_signal += signal
            else:  # inhibitory
                negative_signal += signal

        # Add external input (case evidence) as strong positive signal
        # Treat it as an external excitatory source
        if node_id in self.case_input_vector:
            external_value = self.case_input_vector[node_id]
            # External input contributes directly as signal (no edge weight needed)
            positive_signal += external_value

        net_signal = positive_signal - negative_signal
        return positive_signal, negative_signal, net_signal

    def tick(self) -> Tuple[bool, float]:
        """
        Execute one universal graph tick.

        Synchronous update:
        1. Snapshot current activations (read-only)
        2. Calculate incoming signal for every node
        3. Apply universal equation to every node
        4. Commit all new activations simultaneously
        5. Record audit information

        Returns:
            Tuple of (converged, max_activation_delta)
            converged: True if max delta < threshold
            max_activation_delta: Largest activation change this tick
        """
        if self.tick_count >= self.max_ticks:
            return True, 0.0  # Stop after max ticks

        # Step 1: Snapshot current activations (read-only)
        activation_snapshot = {}
        for node_id, node in self.graph_state.activations.items():
            activation_snapshot[node_id] = node.activation

        # Step 2 & 3: Calculate new activations for all nodes
        new_activations = {}
        signals_trace = {}

        for node_id, node in self.graph_state.activations.items():
            old_activation = activation_snapshot[node_id]
            positive_signal, negative_signal, net_signal = self.calculate_incoming_signal(
                node_id, activation_snapshot
            )

            # Apply universal equation
            new_activation = self.universal_update_equation(old_activation, net_signal)
            new_activations[node_id] = new_activation

            signals_trace[node_id] = {
                'positive': positive_signal,
                'negative': negative_signal,
                'net': net_signal,
                'incoming_edges': self.graph_state.get_incoming_edges(node_id)
            }

        # Step 4: Commit all new activations simultaneously
        max_delta = 0.0
        for node_id, new_activation in new_activations.items():
            old_activation = activation_snapshot[node_id]
            delta = abs(new_activation - old_activation)
            max_delta = max(max_delta, delta)

            # Update node
            self.graph_state.activations[node_id].previous_activation = old_activation
            self.graph_state.activations[node_id].activation = new_activation

        # Step 5: Record audit information
        for node_id, new_activation in new_activations.items():
            old_activation = activation_snapshot[node_id]
            trace = signals_trace[node_id]

            record = ActivationRecord(
                tick=self.tick_count,
                node_id=node_id,
                previous_activation=old_activation,
                incoming_positive_signal=trace['positive'],
                incoming_negative_signal=trace['negative'],
                net_incoming_signal=trace['net'],
                new_activation=new_activation,
                activation_delta=abs(new_activation - old_activation),
                incoming_edges=self._format_edge_trace(node_id, trace['incoming_edges'], activation_snapshot)
            )
            self.audit_history.append(record)

        self.tick_count += 1

        # Check convergence
        converged = max_delta < self.convergence_threshold

        return converged, max_delta

    def _format_edge_trace(self, target_id: str, edges: List, activation_snapshot: Dict) -> List[Dict]:
        """Format edge contributions for audit trail"""
        trace = []
        for edge in edges:
            source_id = edge.get('source')
            source_activation = activation_snapshot.get(source_id, 0.0)
            weight = edge.get('weight', 0.0)
            polarity = edge.get('polarity', 'excitatory')
            signal = source_activation * weight

            trace.append({
                'source': source_id,
                'target': target_id,
                'weight': weight,
                'polarity': polarity,
                'source_activation': source_activation,
                'signal': signal
            })
        return trace

    def run_to_convergence(self) -> Tuple[bool, int, float]:
        """
        Run graph ticks until convergence or max ticks reached.

        Returns:
            Tuple of (converged, ticks_run, final_max_delta)
        """
        converged = False
        ticks = 0
        final_delta = 0.0

        while not converged and ticks < self.max_ticks:
            converged, delta = self.tick()
            ticks += 1
            final_delta = delta

        return converged, ticks, final_delta

    def inject_finding(self, finding_id: str, is_present: bool = True) -> None:
        """
        Inject a clinical finding (persistent evidence).

        Findings are external inputs that persist throughout the case
        and don't decay.

        Args:
            finding_id: Finding node ID (e.g., "consolidation", "ground_glass")
            is_present: True for presence, False for absence
        """
        if finding_id in self.graph_state.activations:
            if is_present:
                self.case_input_vector[finding_id] = 1.0
                self.graph_state.activations[finding_id].activation = 1.0
            else:
                self.case_input_vector.pop(finding_id, None)
                self.graph_state.activations[finding_id].activation = 0.0

    def reapply_all_evidence(self) -> None:
        """
        Reapply all stored external inputs from case_input_vector.

        Used after reset_case() to restore evidence without full recomputation.
        """
        for node_id, value in self.case_input_vector.items():
            if node_id in self.graph_state.activations:
                self.graph_state.activations[node_id].activation = value

    def change_answer(self, discriminator_id: str, new_answer: str) -> None:
        """
        Change an answer (requires full reset for deterministic result).

        This method ensures that changing an answer yields the same result
        as if the correct answer had been given initially (order-independence).

        Steps:
        1. Record all current evidence
        2. Reset graph completely
        3. Reapply all evidence with new answer
        4. Converge

        Args:
            discriminator_id: Which discriminator's answer to change
            new_answer: New answer (YES, NO, or UNCERTAIN)
        """
        # Store current evidence (except the one being changed)
        stored_evidence = {}
        for disc_id, metadata in self.discriminator_metadata.items():
            if disc_id != discriminator_id and metadata.state != AnswerState.UNANSWERED:
                stored_evidence[disc_id] = metadata.answer_value

        # Reset completely
        self.reset_case()

        # Reapply old evidence
        for disc_id, answer in stored_evidence.items():
            self.inject_evidence(disc_id, answer)

        # Apply new answer
        self.inject_evidence(discriminator_id, new_answer)

        # Converge
        self.run_to_convergence()

    def inject_evidence(self, node_or_discriminator_id: str, answer: str) -> None:
        """
        Inject external case evidence into the graph.

        For discriminators: activates paired evidence nodes based on answer.
        YES → evidence_*_present activated
        NO → evidence_*_absent activated
        UNCERTAIN → no evidence injected

        Evidence is PERSISTENT (added to case_input_vector) and won't decay.

        Args:
            node_or_discriminator_id: Node ID or discriminator ID
            answer: Normalized answer (YES, NO, or UNCERTAIN)
        """
        if answer not in ['YES', 'NO', 'UNCERTAIN']:
            raise ValueError(f"Invalid answer: {answer}. Must be YES, NO, or UNCERTAIN")

        # Mark discriminator as answered in metadata
        if node_or_discriminator_id in self.discriminator_metadata:
            metadata = self.discriminator_metadata[node_or_discriminator_id]
            metadata.state = AnswerState[f"ANSWERED_{answer}"]
            metadata.answer_value = answer

        # Inject evidence through paired nodes (persistent)
        if answer == 'YES':
            evidence_node_id = f"{node_or_discriminator_id}_present"
            if evidence_node_id in self.graph_state.activations:
                self.case_input_vector[evidence_node_id] = 1.0
                self.graph_state.activations[evidence_node_id].activation = 1.0

            evidence_node_id_absent = f"{node_or_discriminator_id}_absent"
            if evidence_node_id_absent in self.graph_state.activations:
                self.case_input_vector[evidence_node_id_absent] = 0.0
                self.graph_state.activations[evidence_node_id_absent].activation = 0.0

        elif answer == 'NO':
            evidence_node_id = f"{node_or_discriminator_id}_absent"
            if evidence_node_id in self.graph_state.activations:
                self.case_input_vector[evidence_node_id] = 1.0
                self.graph_state.activations[evidence_node_id].activation = 1.0

            evidence_node_id_present = f"{node_or_discriminator_id}_present"
            if evidence_node_id_present in self.graph_state.activations:
                self.case_input_vector[evidence_node_id_present] = 0.0
                self.graph_state.activations[evidence_node_id_present].activation = 0.0

        elif answer == 'UNCERTAIN':
            # UNCERTAIN does not inject directional evidence
            evidence_node_id_present = f"{node_or_discriminator_id}_present"
            evidence_node_id_absent = f"{node_or_discriminator_id}_absent"

            # Remove from persistent input
            self.case_input_vector.pop(evidence_node_id_present, None)
            self.case_input_vector.pop(evidence_node_id_absent, None)

            if evidence_node_id_present in self.graph_state.activations:
                self.graph_state.activations[evidence_node_id_present].activation = 0.0
            if evidence_node_id_absent in self.graph_state.activations:
                self.graph_state.activations[evidence_node_id_absent].activation = 0.0

    def reset_case(self) -> None:
        """
        Reset all case-specific state.

        Preserves:
          - Permanent graph structure
          - Edge weights
          - Node definitions

        Clears:
          - All node activations
          - Discriminator answer metadata
          - Audit history
          - Tick counter
          - External input vector (case evidence)
        """
        # Clear activations
        for node in self.graph_state.activations.values():
            node.activation = 0.0
            node.previous_activation = 0.0

        # Reset discriminator metadata
        for metadata in self.discriminator_metadata.values():
            metadata.state = AnswerState.UNANSWERED
            metadata.answered_at = None
            metadata.answer_value = None

        # Clear external input vector
        self.case_input_vector.clear()

        # Clear audit history
        self.audit_history.clear()
        self.tick_count = 0
