"""
Graph Engine Integration API

Provides endpoints for AYRA Alpha to interact with Graph Engine.
Returns structured data from GraphReasoningReader.
No medical interpretation - pure graph state readout.
"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import List, Dict, Optional
import sys
from pathlib import Path

# Add graph activation module to path
graph_module_path = Path(__file__).parent.parent / "core" / "graph_activation"
sys.path.insert(0, str(graph_module_path))

from graph_state import GraphState
from universal_graph_engine import UniversalGraphTickEngine
from graph_reasoning_reader import GraphReasoningReader, ExplanabilityValidator

router = APIRouter(prefix="/api/graph", tags=["graph_engine"])

# ===== Global Graph Engine State =====
# In production, this would use proper session management
current_graph = None
current_engine = None
current_reader = None
current_validator = None


def initialize_graph_engine():
    """Initialize a new graph engine instance"""
    global current_graph, current_engine, current_reader, current_validator

    current_graph = GraphState()
    current_engine = UniversalGraphTickEngine(current_graph)
    current_reader = GraphReasoningReader(current_graph, current_engine)
    current_validator = ExplanabilityValidator(current_graph, current_engine)

    return {
        'status': 'initialized',
        'nodes': len(current_graph.activations),
        'edges': len(current_graph.edges)
    }


# ===== Request/Response Models =====

class FindingInput(BaseModel):
    """Findings detected by the UI"""
    finding_id: str  # e.g., "consolidation", "ground_glass"
    is_present: bool = True


class AnswerInput(BaseModel):
    """Answer to a discriminator question"""
    discriminator_id: str  # e.g., "air_bronchogram"
    answer: str  # "YES", "NO", or "UNCERTAIN"


class DiagnosisStateResponse(BaseModel):
    """Single diagnosis state"""
    diagnosis_id: str
    activation: float
    rank: int
    supporting_paths_count: int
    opposing_paths_count: int
    top_competing: List[Dict[str, float]]


class QuestionStateResponse(BaseModel):
    """Next question recommendation"""
    question_id: str
    current_activation: float
    rank: int


class GraphStateResponse(BaseModel):
    """Complete graph state response"""
    tick_count: int
    diagnoses: List[DiagnosisStateResponse]
    next_questions: List[QuestionStateResponse]

    # For debugging
    dev_mode: bool = False
    debug_data: Optional[Dict] = None


class WhyResponse(BaseModel):
    """Explanation for why a question was selected"""
    question_id: str
    top_diagnoses: List[str]
    separation_potential: str
    supporting_findings: List[str]


# ===== Endpoints =====

@router.post("/initialize")
async def initialize():
    """Initialize a new case"""
    try:
        result = initialize_graph_engine()
        return {
            'status': 'success',
            'data': result
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/inject-finding")
async def inject_finding(finding: FindingInput):
    """Inject a finding into the graph"""
    try:
        if current_engine is None:
            initialize_graph_engine()

        current_engine.inject_finding(finding.finding_id, finding.is_present)

        # Run to convergence
        converged, ticks, delta = current_engine.run_to_convergence()

        # Get updated state
        state = current_reader.read_complete_state()

        return {
            'status': 'success',
            'converged': converged,
            'ticks': ticks,
            'delta': delta,
            'state': _serialize_state(state)
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/answer-question")
async def answer_question(answer: AnswerInput):
    """Answer a discriminator question"""
    try:
        if current_engine is None:
            initialize_graph_engine()

        # Inject answer (which updates metadata and evidence nodes)
        current_engine.inject_evidence(answer.discriminator_id, answer.answer)

        # Run to convergence
        converged, ticks, delta = current_engine.run_to_convergence()

        # Get updated state
        state = current_reader.read_complete_state()

        return {
            'status': 'success',
            'converged': converged,
            'ticks': ticks,
            'delta': delta,
            'state': _serialize_state(state)
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/state")
async def get_state():
    """Get current graph state"""
    try:
        if current_reader is None:
            initialize_graph_engine()

        state = current_reader.read_complete_state()
        return {
            'status': 'success',
            'state': _serialize_state(state)
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/why/{question_id}")
async def explain_question(question_id: str):
    """Explain why a question was selected (pure graph data)"""
    try:
        if current_reader is None:
            initialize_graph_engine()

        state = current_reader.read_complete_state()

        # Find top diagnoses
        top_diagnoses = [d.diagnosis_id for d in state.diagnoses[:2]]

        # Find what distinguishes them
        # This is pure data from the graph, no interpretation

        return {
            'status': 'success',
            'question_id': question_id,
            'top_active_diagnoses': top_diagnoses,
            'explanation': {
                'question_node': question_id,
                'activation': next(
                    (q.current_activation for q in state.unanswered_discriminators
                     if q.question_node_id == question_id),
                    None
                ),
                'message': 'This question has the highest activation among unanswered questions. '
                          'UI layer should format explanation based on this data, not generate it.'
            }
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/reset")
async def reset():
    """Reset the graph to initial state"""
    try:
        if current_engine is not None:
            current_engine.reset_case()

        return {'status': 'success', 'message': 'Graph reset to initial state'}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/debug/state")
async def debug_get_full_state():
    """Get full state for developer mode"""
    try:
        if current_reader is None:
            initialize_graph_engine()

        state = current_reader.read_complete_state()

        # Validate
        validator = ExplanabilityValidator(current_graph, current_engine)
        valid, errors = validator.validate_complete_state(state)

        return {
            'status': 'success',
            'state': _serialize_state(state),
            'validation': {
                'valid': valid,
                'errors': errors
            },
            'audit_sample': {
                'total_records': state.audit_snippet.get('total_audit_records'),
                'tick_count': state.tick_count
            }
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ===== Serialization Helpers =====

def _serialize_state(state):
    """Convert GraphReasoningState to JSON-serializable dict"""
    return {
        'tick_count': state.tick_count,
        'converged': state.converged,
        'diagnoses': [
            {
                'diagnosis_id': d.diagnosis_id,
                'activation': round(d.activation, 4),
                'rank': d.rank,
                'supporting_paths': len(d.supporting_paths),
                'opposing_paths': len(d.opposing_paths),
                'competing': [
                    {'id': c[0], 'activation': round(c[1], 4)}
                    for c in d.competing_diagnoses[:3]
                ]
            }
            for d in state.diagnoses[:8]  # Top 8 diagnoses
        ],
        'next_questions': [
            {
                'question_id': q.question_node_id,
                'activation': round(q.current_activation, 4),
                'rank': q.rank_among_unanswered
            }
            for q in state.unanswered_discriminators[:3]  # Top 3 questions
        ]
    }


# Initialize on startup
initialize_graph_engine()
