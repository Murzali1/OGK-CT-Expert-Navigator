"""
Graph Activation System - Experimental Pure-Graph Reasoning Engine

This module implements a clinical reasoning system based purely on graph activation,
without procedural question-selection logic.

Core components:
- GraphState: Manages node activation levels
- ActivationPropagator: Spreads signals through edges
- DiagnosisCompetition: Ranks active diagnosis nodes
- DiscriminatorActivation: Selects questions by max activation
- AnswerFeedback: Processes answers and updates state

The system operates on a pre-defined graph where:
- All nodes (findings, diagnoses, discriminators) exist beforehand
- Questions emerge from discriminator node activation
- No clinical logic is hardcoded - only activation math
"""

from .graph_normalizer import GraphNormalizer
from .graph_state import GraphState, NodeActivation
from .activation_propagator import ActivationPropagator, SignalTrace
from .diagnosis_competition import DiagnosisCompetition
from .discriminator_activation import DiscriminatorActivation
from .answer_feedback import AnswerFeedback

__all__ = [
    'GraphNormalizer',
    'GraphState',
    'NodeActivation',
    'ActivationPropagator',
    'SignalTrace',
    'DiagnosisCompetition',
    'DiscriminatorActivation',
    'AnswerFeedback',
]
