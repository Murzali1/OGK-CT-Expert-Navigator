"""
Answer Feedback Processing

Processes user answers ("Yes", "No", "Uncertain") and updates graph state.
"""

from typing import Dict, List, Optional
from .graph_state import GraphState


class AnswerFeedback:
    """Processes answers and updates graph activation state."""

    def __init__(self, graph_state: GraphState):
        """Initialize answer processor.

        Args:
            graph_state: GraphState object
        """
        self.graph_state = graph_state

    def process_yes_answer(self, discriminator_node_id: str) -> Dict:
        """Process "Yes" answer to a discriminator question.

        Algorithm:
        1. Mark discriminator as known (answered)
        2. Activate the discriminator node fully
        3. Propagate activation to supporting diagnosis nodes
        4. Inhibit opposing diagnosis nodes

        Args:
            discriminator_node_id: ID of discriminator node that was answered YES

        Returns:
            Dict with updated activations
        """
        result = {
            'discriminator': discriminator_node_id,
            'answer': 'yes',
            'changes': {}
        }

        # Mark as known
        self.graph_state.mark_known(discriminator_node_id)
        self.graph_state.set_activation(discriminator_node_id, 1.0)

        # Get outgoing edges from discriminator
        edges = self.graph_state.get_outgoing_edges(discriminator_node_id)

        # Propagate to diagnosis nodes
        for edge in edges:
            target_node_id = edge.get('target')
            target_type = self.graph_state.activations.get(target_node_id)

            # Only process diagnosis nodes
            if not target_type or target_type.node_type != 'diagnosis':
                continue

            weight = edge.get('weight', 0.0)
            polarity = edge.get('polarity', 'excitatory')

            # Propagate signal
            polarity_sign = 1.0 if polarity == 'excitatory' else -1.0
            signal = 1.0 * weight * polarity_sign  # discriminator activation = 1.0

            old_activation = self.graph_state.get_activation(target_node_id)
            self.graph_state.add_activation(target_node_id, signal)
            new_activation = self.graph_state.get_activation(target_node_id)

            result['changes'][target_node_id] = {
                'before': old_activation,
                'after': new_activation,
                'delta': signal,
                'relation': edge.get('relation', 'unknown')
            }

        return result

    def process_no_answer(self, discriminator_node_id: str) -> Dict:
        """Process "No" answer to a discriminator question.

        Algorithm:
        1. Mark discriminator as known
        2. Keep discriminator at activation = 0 (not present)
        3. Propagate inhibitory signal to supporting diagnosis nodes
        4. Some diagnoses may be strongly excluded (inhibition)

        Args:
            discriminator_node_id: ID of discriminator node that was answered NO

        Returns:
            Dict with updated activations
        """
        result = {
            'discriminator': discriminator_node_id,
            'answer': 'no',
            'changes': {}
        }

        # Mark as known
        self.graph_state.mark_known(discriminator_node_id)
        self.graph_state.set_activation(discriminator_node_id, 0.0)

        # Get outgoing edges from discriminator
        edges = self.graph_state.get_outgoing_edges(discriminator_node_id)

        # For NO answers, we inhibit diagnosis nodes that rely on this finding
        for edge in edges:
            target_node_id = edge.get('target')
            target_type = self.graph_state.activations.get(target_node_id)

            # Only process diagnosis nodes
            if not target_type or target_type.node_type != 'diagnosis':
                continue

            # Get the relation - if this was SUPPORTING the diagnosis, NO answer hurts it
            relation = edge.get('relation', 'unknown')
            weight = edge.get('weight', 0.0)

            # For supporting relations: negative impact
            # For opposing relations: positive impact
            if relation == 'supports':
                # This finding was supporting the diagnosis, so NO answer reduces it
                inhibition_signal = -0.3 * weight  # Moderate inhibition
            elif relation == 'opposes':
                # This finding was opposing the diagnosis, so NO answer removes opposition
                inhibition_signal = 0.2 * weight  # Slight boost
            else:
                inhibition_signal = 0.0

            old_activation = self.graph_state.get_activation(target_node_id)
            self.graph_state.add_activation(target_node_id, inhibition_signal)
            new_activation = self.graph_state.get_activation(target_node_id)

            result['changes'][target_node_id] = {
                'before': old_activation,
                'after': new_activation,
                'delta': inhibition_signal,
                'relation': relation
            }

        return result

    def process_uncertain_answer(self, discriminator_node_id: str) -> Dict:
        """Process "Uncertain" answer to a discriminator question.

        Algorithm:
        1. Mark discriminator as known (don't ask again immediately)
        2. Set activation to 0.5 (moderate/uncertain state)
        3. Propagate moderate signals to diagnosis nodes
        4. Don't strongly commit to either support or opposition

        Args:
            discriminator_node_id: ID of discriminator node that was answered UNCERTAIN

        Returns:
            Dict with updated activations
        """
        result = {
            'discriminator': discriminator_node_id,
            'answer': 'uncertain',
            'changes': {}
        }

        # Mark as known
        self.graph_state.mark_known(discriminator_node_id)
        self.graph_state.set_activation(discriminator_node_id, 0.5)

        # Get outgoing edges from discriminator
        edges = self.graph_state.get_outgoing_edges(discriminator_node_id)

        # For uncertain answers, apply moderate signals
        for edge in edges:
            target_node_id = edge.get('target')
            target_type = self.graph_state.activations.get(target_node_id)

            # Only process diagnosis nodes
            if not target_type or target_type.node_type != 'diagnosis':
                continue

            weight = edge.get('weight', 0.0)
            polarity = edge.get('polarity', 'excitatory')

            # Moderate signal (50% of what YES would give)
            polarity_sign = 1.0 if polarity == 'excitatory' else -1.0
            signal = 0.5 * weight * polarity_sign * 0.5  # 50% intensity

            old_activation = self.graph_state.get_activation(target_node_id)
            self.graph_state.add_activation(target_node_id, signal)
            new_activation = self.graph_state.get_activation(target_node_id)

            result['changes'][target_node_id] = {
                'before': old_activation,
                'after': new_activation,
                'delta': signal,
                'relation': edge.get('relation', 'unknown')
            }

        return result

    def print_answer_feedback(self, feedback: Dict) -> None:
        """Print feedback after answer processing."""
        print("\n" + "="*100)
        print("ANSWER PROCESSING FEEDBACK")
        print("="*100)

        discriminator_obj = self.graph_state.activations.get(feedback['discriminator'])
        disc_label = discriminator_obj.label_ru if discriminator_obj else feedback['discriminator']

        print(f"\nQuestion: {feedback['discriminator']}")
        print(f"Label:    {disc_label}")
        print(f"Answer:   {feedback['answer'].upper()}")

        if feedback['changes']:
            print(f"\nDiagnosis node updates:")
            for diag_id, change in sorted(feedback['changes'].items()):
                diag_obj = self.graph_state.activations.get(diag_id)
                diag_label = diag_obj.label_ru if diag_obj else diag_id
                delta_marker = "↑" if change['delta'] > 0 else "↓" if change['delta'] < 0 else "="
                print(f"  {delta_marker} {diag_id:35s}: {change['before']:.3f} → {change['after']:.3f} "
                      f"(Δ{change['delta']:+.3f}, {change['relation']})")
                print(f"      ({diag_label})")
        else:
            print(f"\nNo diagnosis updates (no edges from this discriminator)")
