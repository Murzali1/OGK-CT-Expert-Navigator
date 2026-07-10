"""
Discriminator Activation and Selection

Activates discriminator nodes based on competing diagnoses.
Selects the next question as the highest-activated unknown discriminator.
"""

from typing import List, Tuple, Optional, Dict
from .graph_state import GraphState
from .diagnosis_competition import DiagnosisCompetition


class DiscriminatorActivation:
    """Manages discriminator node activation and question selection."""

    def __init__(self, graph_state: GraphState, competition: DiagnosisCompetition):
        """Initialize discriminator manager.

        Args:
            graph_state: GraphState object
            competition: DiagnosisCompetition instance
        """
        self.graph_state = graph_state
        self.competition = competition

    def propagate_diagnosis_to_discriminators(self) -> List[Dict]:
        """Propagate diagnosis activation to discriminator nodes.

        This is a special propagation that runs AFTER initial finding→diagnosis propagation.
        Only considers edges FROM diagnosis nodes TO discriminator nodes.

        Returns:
            List of signal traces for this propagation
        """
        traces = []

        # Get competing diagnoses
        competing = self.competition.get_competing_diagnoses(top_n=None)

        if not competing:
            return traces

        # For each active diagnosis node
        for diag_node_id, diag_activation in competing:
            if diag_activation <= 0.0:
                continue

            # Get outgoing edges to discriminator nodes
            edges = self.graph_state.get_outgoing_edges(diag_node_id)

            for edge in edges:
                target_node_id = edge.get('target')
                target_type = self.graph_state.activations.get(target_node_id)

                # Only propagate to discriminator nodes
                if not target_type or target_type.node_type != 'discriminator':
                    continue

                weight = edge.get('weight', 0.0)
                polarity = edge.get('polarity', 'excitatory')

                # Compute signal
                polarity_sign = 1.0 if polarity == 'excitatory' else -1.0
                signal = diag_activation * weight * polarity_sign

                # Record
                trace = {
                    'source': diag_node_id,
                    'target': target_node_id,
                    'weight': weight,
                    'polarity': polarity,
                    'source_activation': diag_activation,
                    'signal': signal
                }
                traces.append(trace)

                # Apply to discriminator
                if signal > 0:
                    self.graph_state.add_activation(target_node_id, signal)
                else:
                    self.graph_state.add_activation(target_node_id, signal)

        # Clamp all discriminator activations
        for node_id in self.graph_state.get_discriminator_nodes():
            self.graph_state.activations[node_id].clamp()

        return traces

    def select_next_question(self) -> Optional[str]:
        """Select next question as highest-activated unknown discriminator.

        Returns:
            discriminator_node_id of selected question, or None if no unknown discriminators
        """
        discriminator_nodes = self.graph_state.get_discriminator_nodes()

        # Get unknown discriminators with activation > 0
        candidates = [
            (node_id, self.graph_state.get_activation(node_id))
            for node_id in discriminator_nodes
            if not self.graph_state.activations[node_id].is_known
            and self.graph_state.get_activation(node_id) > 0.0
        ]

        if not candidates:
            return None

        # Sort by activation descending
        candidates.sort(key=lambda x: x[1], reverse=True)

        # Return highest-activated
        return candidates[0][0]

    def get_discriminator_ranking(self) -> List[Tuple[str, float, bool]]:
        """Get ranking of all discriminator nodes.

        Returns:
            List of (node_id, activation, is_known) tuples, sorted by activation DESC
        """
        discriminator_nodes = self.graph_state.get_discriminator_nodes()

        ranking = [
            (node_id, self.graph_state.get_activation(node_id),
             self.graph_state.activations[node_id].is_known)
            for node_id in discriminator_nodes
        ]

        ranking.sort(key=lambda x: x[1], reverse=True)
        return ranking

    def print_discriminator_state(self) -> None:
        """Print current discriminator activation state."""
        print("\n" + "="*100)
        print("DISCRIMINATOR ACTIVATION STATE")
        print("="*100)

        ranking = self.get_discriminator_ranking()

        print("\nDiscriminator nodes (ranked):")
        print("(✓ = known/answered, space = unknown)\n")

        unknown_count = 0
        for rank, (node_id, activation, is_known) in enumerate(ranking, 1):
            marker = "✓" if is_known else " "
            activation_obj = self.graph_state.activations.get(node_id)
            label = activation_obj.label_ru if activation_obj else node_id

            print(f"  {rank:2d}. [{marker}] {node_id:35s} = {activation:.3f} ({label})")

            if not is_known:
                unknown_count += 1

        print(f"\nUnknown discriminators available for questions: {unknown_count}")

    def print_question_selection_trace(self) -> None:
        """Print trace of how next question was selected."""
        print("\n" + "="*100)
        print("NEXT QUESTION SELECTION TRACE")
        print("="*100)

        # Get next question
        next_question_id = self.select_next_question()

        if not next_question_id:
            print("\n❌ No next question selected")
            print("   Reason: No unknown discriminators with activation > 0")
            return

        print(f"\n✅ Selected next question: {next_question_id}")

        # Show ranking
        ranking = self.get_discriminator_ranking()
        top_unknown = [
            (node_id, activation)
            for node_id, activation, is_known in ranking
            if not is_known and activation > 0
        ][:5]

        if top_unknown:
            print("\nTop candidate discriminators (unknown only):")
            for rank, (node_id, activation) in enumerate(top_unknown, 1):
                activation_obj = self.graph_state.activations.get(node_id)
                label = activation_obj.label_ru if activation_obj else node_id
                marker = "→" if node_id == next_question_id else " "
                print(f"  {marker} {rank}. {node_id:35s} = {activation:.3f} ({label})")
