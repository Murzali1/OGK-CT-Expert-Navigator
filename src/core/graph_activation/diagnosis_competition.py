"""
Diagnosis Competition

Identifies and ranks competing diagnosis nodes based on activation.
"""

from typing import List, Tuple, Dict
from .graph_state import GraphState


class DiagnosisCompetition:
    """Manages competition between diagnosis nodes."""

    def __init__(self, graph_state: GraphState):
        """Initialize competition manager.

        Args:
            graph_state: GraphState object
        """
        self.graph_state = graph_state

    def get_competing_diagnoses(self, top_n: int = 3) -> List[Tuple[str, float]]:
        """Get top competing diagnosis nodes by activation.

        Returns:
            List of (diagnosis_node_id, activation) tuples, sorted by activation DESC
        """
        diagnosis_nodes = self.graph_state.get_diagnosis_nodes()

        activated = [
            (node_id, self.graph_state.get_activation(node_id))
            for node_id in diagnosis_nodes
            if self.graph_state.get_activation(node_id) > 0.0
        ]

        # Sort by activation descending
        activated.sort(key=lambda x: x[1], reverse=True)

        return activated[:top_n]

    def get_primary_diagnosis(self) -> Tuple[str, float]:
        """Get the diagnosis node with highest activation.

        Returns:
            (diagnosis_node_id, activation) tuple, or (None, 0.0) if none active
        """
        competing = self.get_competing_diagnoses(top_n=1)
        if competing:
            return competing[0]
        return (None, 0.0)

    def print_competition_state(self) -> None:
        """Print current diagnosis competition state."""
        print("\n" + "="*100)
        print("DIAGNOSIS COMPETITION STATE")
        print("="*100)

        competing = self.get_competing_diagnoses(top_n=10)

        if not competing:
            print("\nNo active diagnoses")
            return

        print(f"\nActive competing diagnoses ({len(competing)}):")
        for rank, (diag_id, activation) in enumerate(competing, 1):
            diag_obj = self.graph_state.activations.get(diag_id)
            label = diag_obj.label_ru if diag_obj else diag_id
            print(f"  {rank}. {diag_id:35s} = {activation:.3f} ({label})")

    def get_all_diagnoses_summary(self) -> Dict[str, Dict]:
        """Get summary of all diagnosis nodes."""
        diagnosis_nodes = self.graph_state.get_diagnosis_nodes()

        summary = {}
        for node_id in sorted(diagnosis_nodes):
            activation_obj = self.graph_state.activations.get(node_id)
            summary[node_id] = {
                'activation': activation_obj.activation,
                'label': activation_obj.label_ru,
                'is_active': activation_obj.activation > 0.0
            }

        return summary
