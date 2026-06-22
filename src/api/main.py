"""FastAPI integration layer for OGK CT Expert Navigator.

Provides REST API endpoints for diagnostic workflow.
"""

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import List, Dict, Optional, Any
from pathlib import Path
import sys

# Import clinical engines
sys.path.insert(0, str(Path(__file__).parent.parent.parent))
from src.core.workflow_engine import WorkflowEngine
from src.core.clinical_facts_registry import ClinicalFactsRegistry
from src.core.location_context import LocationState, LocationContext

# Initialize FastAPI app
app = FastAPI(
    title="OGK CT Expert Navigator",
    description="Clinical diagnostic workflow API",
    version="1.0.0"
)

# Configure CORS to allow frontend communication
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:8080"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize workflow engine
patterns_dir = Path(__file__).parent.parent / "data" / "patterns"
rules_dir = Path(__file__).parent.parent / "data" / "rules"
workflow_engine = WorkflowEngine(
    patterns_dir=str(patterns_dir),
    rules_dir=str(rules_dir)
)


# ============================================================================
# Request/Response Models
# ============================================================================

class StatusResponse(BaseModel):
    """Basic status response."""
    status: str
    service: str


class HealthResponse(BaseModel):
    """Health status of all engines."""
    workflow_engine: str
    question_engine: str
    syndrome_engine: str
    differential_engine: str
    report_engine: str


class LocationContextModel(BaseModel):
    """Serialized Location Context for multi-step analysis."""
    laterality: Optional[str] = None
    cranio_caudal: Optional[str] = None
    axial_distribution: Optional[str] = None
    extent: Optional[str] = None
    symmetry: Optional[str] = None
    subpleural_sparing: Optional[bool] = None
    source: str = "user_input"
    confidence: float = 0.0


class LocationStateModel(BaseModel):
    """Serialized Location State for multi-step analysis."""
    answered_fields: List[str] = Field(default_factory=list)
    location_context: LocationContextModel = Field(default_factory=LocationContextModel)


class AnalysisRequest(BaseModel):
    """Request for diagnostic analysis."""
    findings: List[str] = Field(..., description="List of confirmed finding IDs")
    registry_state: Optional[Dict[str, Dict]] = Field(None, description="Serialized Clinical Facts Registry for multi-step analysis")
    location_state: Optional[LocationStateModel] = Field(None, description="Serialized Location State for multi-step analysis")
    location_response: Optional[Dict[str, Any]] = Field(None, description="User's response to location question")

    class Config:
        example = {
            "findings": [
                "reticulation",
                "traction_bronchiectasis",
                "honeycombing"
            ],
            "registry_state": None,
            "location_state": None,
            "location_response": None
        }


class AnswerOption(BaseModel):
    """Single answer option for a diagnostic question."""
    label: str = Field(..., description="Display text for the button")
    value: str = Field(..., description="ID value to add to findings when selected")
    type: str = Field(..., description="Answer type: negative|positive|characteristic|uncertain")


class NextQuestion(BaseModel):
    """Next recommended diagnostic question."""
    question: Optional[str] = None
    target_feature: Optional[str] = None
    priority: Optional[str] = None
    reason: Optional[str] = None
    type: Optional[str] = None  # 'characteristic' | 'primary' | 'complete'
    parent_pattern: Optional[str] = None  # If type='characteristic', which pattern
    allowed_answers: List[AnswerOption] = Field(default_factory=list, description="Possible answer options from Knowledge Base")


class Differential(BaseModel):
    """Differential diagnosis analysis."""
    primary_candidate: Optional[str] = None
    alternative_candidates: List[str] = []
    supporting_findings: Dict[str, List[str]] = {}
    conflicting_findings: Dict[str, List[str]] = {}
    recommended_checks: List[str] = []


class Report(BaseModel):
    """Radiological report."""
    description: str
    differential_diagnosis: str
    impression: str
    diagnostic_justification: str


class WorkflowStatus(BaseModel):
    """Workflow execution status."""
    total_findings: int
    syndromes_detected: int
    report_valid: bool
    execution_status: str


class RegistryState(BaseModel):
    """Serialized Clinical Facts Registry for session persistence."""
    facts: Dict[str, Dict] = Field(default_factory=dict, description="Registered clinical facts")
    known_count: int = Field(0, description="Number of known facts")


class DiagnosticLock(BaseModel):
    """Early workflow termination status."""
    locked: bool = Field(..., description="True when leading diagnosis cannot be overtaken")
    leader: Optional[str] = Field(None, description="Leading diagnosis")
    gap_to_leader: Optional[float] = Field(None, description="Score gap to closest competitor")
    reason: Optional[str] = Field(None, description="Why locked or unlocked")
    closest_competitor: Optional[str] = Field(None, description="Diagnosis closest to leader")


class AnalysisResponse(BaseModel):
    """Complete diagnostic analysis response."""
    next_question: NextQuestion
    syndromes: List[str]
    differential: Differential
    report: Report
    workflow_status: WorkflowStatus
    registry_state: Optional[RegistryState] = Field(None, description="Current registry state for session persistence")
    location_state: Optional[LocationStateModel] = Field(None, description="Current location state for session persistence")
    diagnostic_lock: Optional[DiagnosticLock] = Field(None, description="Early termination lock status")


# ============================================================================
# Endpoints
# ============================================================================

@app.get("/",
          response_model=StatusResponse,
          tags=["Status"],
          summary="Service status",
          description="Check if service is running")
async def get_status():
    """Get service status."""
    return {
        "status": "ok",
        "service": "OGK CT Expert Navigator"
    }


@app.post("/health",
          response_model=HealthResponse,
          tags=["Health"],
          summary="Engine health check",
          description="Check health status of all diagnostic engines")
async def health_check():
    """Check health of all diagnostic engines."""
    try:
        status = workflow_engine.get_workflow_status()
        return {
            "workflow_engine": status.get("workflow_engine", "unknown"),
            "question_engine": status.get("question_engine", "unknown"),
            "syndrome_engine": status.get("syndrome_engine", "unknown"),
            "differential_engine": status.get("differential_engine", "unknown"),
            "report_engine": status.get("report_engine", "unknown")
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Health check failed: {str(e)}")


@app.post("/analyze",
          response_model=AnalysisResponse,
          tags=["Analysis"],
          summary="Diagnostic analysis",
          description="Run complete diagnostic workflow on findings",
          responses={
              400: {"description": "Invalid request"},
              422: {"description": "Validation error"}
          })
async def analyze(request: AnalysisRequest):
    """Execute diagnostic workflow on provided findings.

    Runs through all engines:
    1. Question Engine - selects next question
    2. Syndrome Engine - detects syndromes
    3. Differential Engine - generates differential
    4. Report Engine - produces report

    Maintains Clinical Facts Registry across requests to prevent duplicate questions.
    """
    # Validate input before try block
    if not request.findings:
        raise HTTPException(
            status_code=400,
            detail="findings list cannot be empty"
        )

    try:

        # Convert list to set
        findings_set = set(request.findings)

        # Initialize or restore Clinical Facts Registry
        registry = ClinicalFactsRegistry()
        if request.registry_state:
            # Restore registry from previous request
            for concept_name, fact_data in request.registry_state.items():
                from src.core.clinical_facts_registry import ClinicalFact, FactStatus
                fact = ClinicalFact(
                    concept_name=concept_name,
                    status=FactStatus(fact_data.get("status", "unknown")),
                    severity=fact_data.get("severity"),
                    source=fact_data.get("source")
                )
                registry.facts[concept_name] = fact

        # Initialize or restore Location State
        location_state = LocationState()
        if request.location_state:
            # Restore location state from previous request
            location_context_data = request.location_state.location_context
            location_state.location_context = LocationContext(
                laterality=location_context_data.laterality,
                cranio_caudal=location_context_data.cranio_caudal,
                axial_distribution=location_context_data.axial_distribution,
                extent=location_context_data.extent,
                symmetry=location_context_data.symmetry,
                subpleural_sparing=location_context_data.subpleural_sparing,
                source=location_context_data.source,
                confidence=location_context_data.confidence
            )
            location_state.answered_fields = set(request.location_state.answered_fields)

        # Process location response if provided
        if request.location_response:
            location_field = request.location_response.get("location_field")
            location_value = request.location_response.get("value")

            if location_field and location_value is not None:
                # Update location context with the response
                if location_field == "laterality":
                    location_state.location_context.laterality = location_value
                elif location_field == "cranio_caudal":
                    location_state.location_context.cranio_caudal = location_value
                elif location_field == "axial_distribution":
                    location_state.location_context.axial_distribution = location_value
                elif location_field == "extent":
                    location_state.location_context.extent = location_value
                elif location_field == "symmetry":
                    location_state.location_context.symmetry = location_value
                elif location_field == "subpleural_sparing":
                    location_state.location_context.subpleural_sparing = location_value

                # Mark field as answered
                location_state.answered_fields.add(location_field)

        # Execute workflow with registry and location_state
        workflow_result = workflow_engine.execute_workflow(findings_set, registry=registry, location_state=location_state)

        # Validate output
        if not workflow_engine.validate_workflow_output(workflow_result):
            raise HTTPException(
                status_code=500,
                detail="Workflow validation failed"
            )

        # Extract components
        next_question_dict = workflow_result.get("next_question", {})
        syndromes = workflow_result.get("syndromes", [])
        differential_dict = workflow_result.get("differential", {})
        report_dict = workflow_result.get("report", {})
        workflow_status_dict = workflow_result.get("workflow_status", {})
        registry = workflow_result.get("registry")
        location_state = workflow_result.get("location_state")
        diagnostic_lock_dict = workflow_result.get("diagnostic_lock", {})

        # Serialize registry for session persistence
        registry_state_dict = None
        if registry:
            registry_state_dict = {
                concept: {
                    "status": fact.status.value,
                    "severity": fact.severity,
                    "source": fact.source
                }
                for concept, fact in registry.facts.items()
            }

        # Serialize location_state for session persistence
        location_state_dict = None
        if location_state:
            location_context_data = location_state.location_context
            location_state_dict = {
                "answered_fields": sorted(list(location_state.answered_fields)),
                "location_context": {
                    "laterality": location_context_data.laterality,
                    "cranio_caudal": location_context_data.cranio_caudal,
                    "axial_distribution": location_context_data.axial_distribution,
                    "extent": location_context_data.extent,
                    "symmetry": location_context_data.symmetry,
                    "subpleural_sparing": location_context_data.subpleural_sparing,
                    "source": location_context_data.source,
                    "confidence": location_context_data.confidence
                }
            }

        # Build response
        allowed_answers = next_question_dict.get("allowed_answers", [])

        return {
            "next_question": {
                "question": next_question_dict.get("question"),
                "target_feature": next_question_dict.get("target_feature"),
                "priority": next_question_dict.get("priority"),
                "reason": next_question_dict.get("reason"),
                "type": next_question_dict.get("type"),
                "parent_pattern": next_question_dict.get("parent_pattern"),
                "allowed_answers": [
                    {
                        "label": ans.get("label") if isinstance(ans, dict) else ans.get("label"),
                        "value": ans.get("value") if isinstance(ans, dict) else ans.get("value"),
                        "type": ans.get("type") if isinstance(ans, dict) else ans.get("type")
                    }
                    for ans in allowed_answers
                ] if allowed_answers else []
            },
            "syndromes": syndromes,
            "differential": {
                "primary_candidate": differential_dict.get("primary_candidate"),
                "alternative_candidates": differential_dict.get("alternative_candidates", []),
                "supporting_findings": differential_dict.get("supporting_findings", {}),
                "conflicting_findings": differential_dict.get("conflicting_findings", {}),
                "recommended_checks": differential_dict.get("recommended_checks", [])
            },
            "report": {
                "description": report_dict.get("description", ""),
                "differential_diagnosis": report_dict.get("differential_diagnosis", ""),
                "impression": report_dict.get("impression", ""),
                "diagnostic_justification": report_dict.get("diagnostic_justification", "")
            },
            "workflow_status": {
                "total_findings": workflow_status_dict.get("total_findings", 0),
                "syndromes_detected": workflow_status_dict.get("syndromes_detected", 0),
                "report_valid": workflow_status_dict.get("report_valid", False),
                "execution_status": workflow_status_dict.get("execution_status", "unknown")
            },
            "registry_state": {
                "facts": registry_state_dict or {},
                "known_count": len(registry_state_dict or {})
            } if registry else None,
            "location_state": location_state_dict,
            "diagnostic_lock": {
                "locked": diagnostic_lock_dict.get("locked", False),
                "leader": diagnostic_lock_dict.get("leader"),
                "gap_to_leader": diagnostic_lock_dict.get("gap_to_leader"),
                "reason": diagnostic_lock_dict.get("reason"),
                "closest_competitor": diagnostic_lock_dict.get("closest_competitor")
            } if diagnostic_lock_dict else None
        }

    except ValueError as e:
        raise HTTPException(status_code=400, detail=f"Invalid findings: {str(e)}")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Analysis failed: {str(e)}")


# ============================================================================
# Error Handlers
# ============================================================================

@app.exception_handler(ValueError)
async def value_error_handler(request, exc):
    """Handle value errors."""
    return {
        "error": "Validation error",
        "detail": str(exc)
    }


@app.exception_handler(Exception)
async def general_exception_handler(request, exc):
    """Handle general exceptions."""
    return {
        "error": "Internal server error",
        "detail": str(exc)
    }


# ============================================================================
# Application Info
# ============================================================================

@app.get("/docs", tags=["Documentation"])
async def get_docs():
    """Get API documentation."""
    return {
        "title": "OGK CT Expert Navigator",
        "version": "1.0.0",
        "docs_url": "/docs",
        "redoc_url": "/redoc"
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "src.api.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True
    )
