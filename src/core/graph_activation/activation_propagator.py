"""
Activation Propagation

Spreads activation signals through graph edges.
Implements basic signal propagation with excitatory/inhibitory edges.
"""

from typing import Dict, List, Tuple
from dataclasses import dataclass
from .graph_state import GraphState


@dataclass
class SignalTrace:
    """Record of a single signal transmission."""
    source: str
    target: str
    weight: float
    polarity: str
    source_activation: float
    transmitted_signal: float
    description: str


class ActivationPropagator:
    """Propagates activation signals through graph edges."""

    def __init__(self, graph_state: GraphState):
        """Initialize propagator with graph state.

        Args:
            graph_state: GraphState object to update
        """
        self.graph_state = graph_state
        self.traces: List[SignalTrace] = []

    def propagate(self, num_passes: int = 1) -> List[SignalTrace]:
        """Propagate activation through graph for specified passes.

        Algorithm:
        1. For each pass:
           - For each node with activation > 0:
             - For each outgoing edge:
               - Compute transmitted signal = activation × weight × sign(polarity)
               - Add signal to target node
           - Clamp all activations to [0, 1]
        2. Record all signal transmissions for tracing

        Args:
            num_passes: Number of propagation passes (1-2 typical)

        Returns:
            List of SignalTrace objects documenting all signals
        """
        self.traces = []

        for pass_num in range(num_passes):
            # Get current state
            source_activations = dict(self.graph_state.activations)

            # For each active node
            for source_node_id, source_activation_obj in source_activations.items():
                source_activation = source_activation_obj.activation

                if source_activation <= 0.0:
                    continue  # Skip inactive nodes

                # Get outgoing edges
                edges = self.graph_state.get_outgoing_edges(source_node_id)

                for edge in edges:
                    target_node_id = edge.get('target')
                    weight = edge.get('weight', 0.0)
                    polarity = edge.get('polarity', 'excitatory')
                    relation = edge.get('relation', 'unknown')
                    description = edge.get('description', '')

                    # Compute transmitted signal
                    polarity_sign = 1.0 if polarity == 'excitatory' else -1.0
                    transmitted_signal = source_activation * weight * polarity_sign

                    # Record trace
                    trace = SignalTrace(
                        source=source_node_id,
                        target=target_node_id,
                        weight=weight,
                        polarity=polarity,
                        source_activation=source_activation,
                        transmitted_signal=transmitted_signal,
                        description=description
                    )
                    self.traces.append(trace)

                    # Apply signal to target
                    if transmitted_signal > 0:
                        # Excitatory signal
                        self.graph_state.add_activation(target_node_id, transmitted_signal)
                    else:
                        # Inhibitory signal (negative, so add reduces activation)
                        self.graph_state.add_activation(target_node_id, transmitted_signal)

            # Clamp all activations after each pass
            for node_id in self.graph_state.activations:
                self.graph_state.activations[node_id].clamp()

        return self.traces

    def get_activation_summary(self) -> Dict[str, Dict[str, float]]:
        """Get summary of node activations grouped by type.

        Returns:
            Dict with 'findings', 'diagnoses', 'discriminators' keys,
            each containing node_id → activation mapping
        """
        findings = {}
        diagnoses = {}
        discriminators = {}

        for node_id, activation_obj in self.graph_state.activations.items():
            node_type = activation_obj.node_type
            value = {
                'activation': activation_obj.activation,
                'label': activation_obj.label_ru,
                'is_known': activation_obj.is_known
            }

            if node_type == 'finding':
                findings[node_id] = value
            elif node_type == 'diagnosis':
                diagnoses[node_id] = value
            elif node_type == 'discriminator':
                discriminators[node_id] = value

        return {
            'findings': findings,
            'diagnoses': diagnoses,
            'discriminators': discriminators
        }

    def print_traces(self) -> None:
        """Print all transmission traces for debugging."""
        print("\n" + "="*100)
        print("ACTIVATION PROPAGATION TRACES")
        print("="*100)

        for i, trace in enumerate(self.traces, 1):
            polarity_marker = "→" if trace.polarity == 'excitatory' else "⊣"
            print(f"\n[{i}] {trace.source} {polarity_marker} {trace.target}")
            print(f"    Source activation:   {trace.source_activation:.3f}")
            print(f"    Edge weight:         {trace.weight:.2f}")
            print(f"    Polarity:            {trace.polarity}")
            print(f"    Transmitted signal:  {trace.transmitted_signal:+.3f}")
            print(f"    Description:         {trace.description}")

    def print_summary(self) -> None:
        """Print summary of activation levels."""
        print("\n" + "="*100)
        print("ACTIVATION SUMMARY")
        print("="*100)

        summary = self.get_activation_summary()

        print("\nFINDING NODES:")
        for node_id, info in summary['findings'].items():
            known = "✓" if info['is_known'] else " "
            print(f"  [{known}] {node_id:35s} = {info['activation']:.3f} ({info['label']})")

        print("\nDIAGNOSIS NODES (ranked):")
        sorted_diagnoses = sorted(
            summary['diagnoses'].items(),
            key=lambda x: x[1]['activation'],
            reverse=True
        )
        for rank, (node_id, info) in enumerate(sorted_diagnoses, 1):
            print(f"  {rank}. {node_id:35s} = {info['activation']:.3f} ({info['label']})")

        print("\nDISCRIMINATOR NODES (ranked, unknown only):")
        unknown_discriminators = [
            (node_id, info) for node_id, info in summary['discriminators'].items()
            if not info['is_known']
        ]
        sorted_discriminators = sorted(
            unknown_discriminators,
            key=lambda x: x[1]['activation'],
            reverse=True
        )
        for rank, (node_id, info) in enumerate(sorted_discriminators[:10], 1):
            print(f"  {rank}. {node_id:35s} = {info['activation']:.3f} ({info['label']})")
