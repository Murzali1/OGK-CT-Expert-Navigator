"""
Graph State Management

Maintains activation levels for all nodes in the graph.
Pure state container - no logic here, just data tracking.
"""

import json
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, field


@dataclass
class NodeActivation:
    """Activation state of a single node."""
    node_id: str
    node_type: str  # 'finding', 'diagnosis', 'discriminator'
    activation: float = 0.0  # [0, 1]
    is_known: bool = False
    label_ru: str = ""

    def clamp(self):
        """Clamp activation to [0, 1]."""
        self.activation = max(0.0, min(1.0, self.activation))


class GraphState:
    """Maintains complete activation state of the graph."""

    def __init__(self, graph_json_path: Optional[str] = None):
        """Initialize graph state from JSON definition.

        Args:
            graph_json_path: Path to graph definition JSON.
                           Defaults to minimal_graph.json in same directory.
        """
        if graph_json_path is None:
            current_dir = Path(__file__).parent
            graph_json_path = current_dir / "minimal_graph.json"

        self.graph_path = Path(graph_json_path)
        self.activations: Dict[str, NodeActivation] = {}
        self.edges: List[Dict] = []
        self.adjacency: Dict[str, List[Dict]] = {}  # node_id → list of outgoing edges

        self._load_graph()

    def _load_graph(self) -> None:
        """Load graph structure from JSON."""
        if not self.graph_path.exists():
            raise FileNotFoundError(f"Graph file not found: {self.graph_path}")

        with open(self.graph_path, 'r', encoding='utf-8') as f:
            graph_def = json.load(f)

        # Apply normalization for mathematical stability
        from src.core.graph_activation.graph_normalizer import GraphNormalizer
        normalizer = GraphNormalizer()
        normalized_graph, norm_info = normalizer.normalize_graph(graph_def)

        if norm_info['needed']:
            print(f"[GraphState] Normalizing graph: α = {norm_info['normalization_factor']:.4f}")
            print(f"  ρ(M) original: {norm_info['spectral_radius_original']:.4f}")
            print(f"  ρ(M) normalized: {norm_info['spectral_radius_normalized']:.4f}")
            graph_def = normalized_graph

        # Load nodes
        all_nodes = {}

        # Finding nodes
        for node_id, node_def in graph_def.get('nodes', {}).get('finding_nodes', {}).items():
            all_nodes[node_id] = (node_def, 'finding')

        # Diagnosis nodes
        for node_id, node_def in graph_def.get('nodes', {}).get('diagnosis_nodes', {}).items():
            all_nodes[node_id] = (node_def, 'diagnosis')

        # Discriminator nodes
        for node_id, node_def in graph_def.get('nodes', {}).get('discriminator_nodes', {}).items():
            all_nodes[node_id] = (node_def, 'discriminator')

        # Evidence nodes (paired evidence for YES/NO answers)
        for node_id, node_def in graph_def.get('nodes', {}).get('evidence_nodes', {}).items():
            all_nodes[node_id] = (node_def, 'evidence')

        # Create activation objects
        for node_id, (node_def, node_type) in all_nodes.items():
            self.activations[node_id] = NodeActivation(
                node_id=node_id,
                node_type=node_type,
                activation=node_def.get('activation', 0.0),
                is_known=node_def.get('is_known', False),
                label_ru=node_def.get('label_ru', node_id)
            )

        # Load edges
        self.edges = graph_def.get('edges', [])

        # Build adjacency list (outgoing edges from each node)
        for edge in self.edges:
            source = edge.get('source')
            if source not in self.adjacency:
                self.adjacency[source] = []
            self.adjacency[source].append(edge)

    def get_activation(self, node_id: str) -> float:
        """Get current activation of a node."""
        if node_id not in self.activations:
            return 0.0
        return self.activations[node_id].activation

    def set_activation(self, node_id: str, value: float) -> None:
        """Set activation of a node (will be clamped to [0, 1])."""
        if node_id in self.activations:
            self.activations[node_id].activation = max(0.0, min(1.0, value))

    def add_activation(self, node_id: str, delta: float) -> None:
        """Add delta to node activation (result will be clamped)."""
        if node_id in self.activations:
            current = self.activations[node_id].activation
            self.activations[node_id].activation = max(0.0, min(1.0, current + delta))

    def mark_known(self, node_id: str) -> None:
        """Mark a discriminator node as known/answered."""
        if node_id in self.activations:
            self.activations[node_id].is_known = True

    def get_nodes_by_type(self, node_type: str) -> List[str]:
        """Get all node IDs of a given type."""
        return [
            node_id for node_id, activation in self.activations.items()
            if activation.node_type == node_type
        ]

    def get_diagnosis_nodes(self) -> List[str]:
        """Get all diagnosis node IDs."""
        return self.get_nodes_by_type('diagnosis')

    def get_discriminator_nodes(self) -> List[str]:
        """Get all discriminator node IDs."""
        return self.get_nodes_by_type('discriminator')

    def get_finding_nodes(self) -> List[str]:
        """Get all finding node IDs."""
        return self.get_nodes_by_type('finding')

    def get_outgoing_edges(self, source_node_id: str) -> List[Dict]:
        """Get all outgoing edges from a node."""
        return self.adjacency.get(source_node_id, [])

    def get_incoming_edges(self, target_node_id: str) -> List[Dict]:
        """Get all incoming edges to a node."""
        incoming = []
        for edge in self.edges:
            if edge.get('target') == target_node_id:
                incoming.append(edge)
        return incoming

    def reset_activations(self) -> None:
        """Reset all node activations to 0 (except is_known flags)."""
        for activation in self.activations.values():
            activation.activation = 0.0

    def get_state_snapshot(self) -> Dict:
        """Get current state as dictionary for logging/tracing."""
        return {
            node_id: {
                'activation': activation.activation,
                'type': activation.node_type,
                'is_known': activation.is_known,
                'label': activation.label_ru
            }
            for node_id, activation in self.activations.items()
        }
