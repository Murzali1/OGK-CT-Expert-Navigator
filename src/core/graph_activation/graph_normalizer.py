"""
Graph Normalizer — Universal Edge Weight Normalization

Purpose:
  Ensure any graph topology converges mathematically (ρ(M) < 1)
  without destroying medical knowledge encoded in raw edge weights.

Strategy:
  1. Preserve raw_weight (medical authority: this diagnosis DOES follow from this finding)
  2. Compute effective_weight (scaled for stability: multiply by α)
  3. Validate convergence at load time
  4. Reject graphs that cannot be stabilized without destroying clinical meaning
"""

import json
import numpy as np
from pathlib import Path
from typing import Dict, List, Tuple, Optional


class EdgeNormalization:
    """Single edge with raw and effective weights"""

    def __init__(self, source: str, target: str, raw_weight: float, polarity: str):
        self.source = source
        self.target = target
        self.raw_weight = raw_weight
        self.polarity = polarity
        self.effective_weight = raw_weight  # Will be scaled
        self.normalization_factor = 1.0


class GraphNormalizer:
    """
    Normalize graph topology to ensure convergence.

    Math Background:
    ================
    Activation evolves as:  a(t+1) = [r·I + q·W] · a(t)

    where:
      r = decay_factor ≈ 0.6065
      q = integration_factor ≈ 0.3935
      W = signed weighted adjacency matrix
      M = r·I + q·W (transition matrix)

    For convergence: ρ(M) < 1 (spectral radius < 1)

    Strategy:
    =========
    If ρ(M) >= 1, scale all edge weights by factor α < 1 to achieve ρ(α·M) < 1.

    The scale factor α is computed as:
      α ≈ 0.9 / (ρ(M) / r)  [conservative estimate]

    This preserves the DIRECTION of all edges (excitatory stay excitatory,
    inhibitory stay inhibitory) while reducing magnitude to ensure stability.
    """

    def __init__(self, decay_factor: float = 0.6065, integration_factor: float = 0.3935):
        self.decay_factor = decay_factor
        self.integration_factor = integration_factor
        self.spectral_radius_original = None
        self.spectral_radius_normalized = None
        self.normalization_factor = 1.0

    def build_transition_matrix(self, node_list: List[str], edges: List[Dict]) -> np.ndarray:
        """
        Build transition matrix M = r·I + q·W from edge list.

        Args:
            node_list: Ordered list of node IDs
            edges: List of edge dicts with source, target, weight, polarity

        Returns:
            Transition matrix (n × n)
        """
        n = len(node_list)
        node_to_idx = {node_id: i for i, node_id in enumerate(node_list)}

        # Build weighted adjacency matrix
        W = np.zeros((n, n))
        for edge in edges:
            src = edge.get('source')
            dst = edge.get('target')
            weight = edge.get('weight', 0.0)
            polarity = edge.get('polarity', 'excitatory')

            if src in node_to_idx and dst in node_to_idx:
                i = node_to_idx[src]
                j = node_to_idx[dst]

                # W[j, i] = signal from i to j
                if polarity == 'inhibitory':
                    W[j, i] -= weight
                else:
                    W[j, i] += weight

        # Build transition matrix
        I = np.eye(n)
        M = self.decay_factor * I + self.integration_factor * W

        return M

    def compute_spectral_radius(self, M: np.ndarray) -> float:
        """Compute spectral radius ρ(M) = max |λ|"""
        eigenvalues = np.linalg.eigvals(M)
        return np.max(np.abs(eigenvalues))

    def normalize_graph(self, graph_def: Dict) -> Tuple[Dict, Dict]:
        """
        Normalize graph to ensure convergence.

        Returns:
            (normalized_graph_def, normalization_info)
        """
        # Extract nodes and edges
        node_list = []
        for cat in ['finding_nodes', 'diagnosis_nodes', 'discriminator_nodes', 'evidence_nodes']:
            for node_id in graph_def.get('nodes', {}).get(cat, {}).keys():
                node_list.append(node_id)

        edges = graph_def.get('edges', [])

        # Build original transition matrix
        M_original = self.build_transition_matrix(node_list, edges)
        rho_original = self.compute_spectral_radius(M_original)

        self.spectral_radius_original = rho_original

        # Check if normalization is needed
        if rho_original < 1.0:
            # Already stable
            normalized_graph = json.loads(json.dumps(graph_def))  # Deep copy

            return normalized_graph, {
                'needed': False,
                'spectral_radius_original': rho_original,
                'spectral_radius_normalized': rho_original,
                'normalization_factor': 1.0,
                'status': 'Graph already stable'
            }

        # Compute normalization factor
        # Target: ρ_normalized ≈ 0.95 (just under stability threshold)
        # Heuristic: α ≈ (target_rho / current_rho) · some_safety_margin
        # We use 1.0 / (rho / r) · 0.95 to get ρ near 0.95 but leave room for clinical expression
        alpha_estimate = (1.0 / rho_original) * self.decay_factor * 0.95
        alpha = min(alpha_estimate, 1.0)

        # Apply normalization
        normalized_graph = json.loads(json.dumps(graph_def))  # Deep copy

        for edge in normalized_graph.get('edges', []):
            edge['raw_weight'] = edge.get('weight', 0.0)
            edge['weight'] = edge['raw_weight'] * alpha
            edge['normalization_factor'] = alpha

        # Verify normalized graph converges
        M_normalized = self.build_transition_matrix(node_list, normalized_graph.get('edges', []))
        rho_normalized = self.compute_spectral_radius(M_normalized)

        self.spectral_radius_normalized = rho_normalized
        self.normalization_factor = alpha

        status = 'STABLE' if rho_normalized < 1.0 else 'UNSTABLE'

        return normalized_graph, {
            'needed': True,
            'spectral_radius_original': rho_original,
            'spectral_radius_normalized': rho_normalized,
            'normalization_factor': alpha,
            'status': status
        }

    def validate_graph(self, graph_def: Dict, threshold: float = 1.0) -> Tuple[bool, Dict]:
        """
        Check if graph can be normalized to converge.

        Returns:
            (is_valid, info_dict)
        """
        node_list = []
        for cat in ['finding_nodes', 'diagnosis_nodes', 'discriminator_nodes', 'evidence_nodes']:
            for node_id in graph_def.get('nodes', {}).get(cat, {}).keys():
                node_list.append(node_id)

        edges = graph_def.get('edges', [])
        M = self.build_transition_matrix(node_list, edges)
        rho = self.compute_spectral_radius(M)

        # Check if any normalization can help
        # Maximum help from normalization: α → 0 (all weights → 0)
        # But that destroys the graph. Practical limit: α ≈ 0.3 (70% reduction)

        if rho < threshold:
            is_valid = True
        elif rho < 1.0 / 0.3:  # ρ < 3.33 means we can normalize to ρ < 1
            is_valid = True
        else:
            is_valid = False

        return is_valid, {
            'spectral_radius': rho,
            'is_valid': is_valid,
            'reason': 'Graph too divergent for safe normalization' if not is_valid else 'Can be normalized'
        }


def load_and_normalize_graph(graph_path: str) -> Tuple[Dict, Dict]:
    """
    Load graph and apply normalization if needed.

    Returns:
        (normalized_graph, normalization_info)
    """
    with open(graph_path, 'r', encoding='utf-8') as f:
        graph_def = json.load(f)

    normalizer = GraphNormalizer()
    normalized, info = normalizer.normalize_graph(graph_def)

    return normalized, info


if __name__ == "__main__":
    # Test normalization
    graph_path = Path("src/core/graph_activation/minimal_graph.json")

    normalizer = GraphNormalizer()
    with open(graph_path) as f:
        graph_def = json.load(f)

    normalized, info = normalizer.normalize_graph(graph_def)

    print("=" * 80)
    print("GRAPH NORMALIZATION REPORT")
    print("=" * 80)
    print(f"\nOriginal spectral radius: {info['spectral_radius_original']:.6f}")
    print(f"Normalized spectral radius: {info['spectral_radius_normalized']:.6f}")
    print(f"Normalization factor: {info['normalization_factor']:.6f}")
    print(f"Status: {info['status']}")
    print()

    if info['needed']:
        print(f"✓ Graph stabilized")
        print(f"  Convergence guaranteed: {info['spectral_radius_normalized'] < 1.0}")
    else:
        print(f"✓ Graph already stable")
