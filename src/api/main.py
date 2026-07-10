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
    allow_origins=["http://localhost:8080", "http://127.0.0.1:8080"],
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


class StructuredFinding(BaseModel):
    """Structured finding with embedded location context (new workflow)."""
    id: Optional[str] = Field(None, description="Unique ID for this finding (from frontend)")
    region_id: Optional[str] = Field(None, description="Lung region ID selected on map (e.g., 'left_upper')")
    pattern: str = Field(..., description="Pattern/finding ID (e.g., 'ground_glass')")
    location_context: LocationContextModel = Field(..., description="Location context for this finding")
    derived_location_features: List[str] = Field(default_factory=list, description="Features derived from location")
    characteristics: Dict[str, Any] = Field(default_factory=dict, description="Pattern characteristics")
    source: Optional[str] = Field("map_click", description="Source of finding (map_click, user_input, etc)")

    # MULTI-TRACK WORKFLOW: Local state per finding
    finding_state: str = Field("active", description="State: 'active' | 'complete' | 'skipped'")
    questions_answered: int = Field(0, description="Number of questions answered for this finding")
    local_sufficiency: Optional[Dict[str, Any]] = Field(None, description="Per-finding sufficiency evaluation")


class AnalysisRequest(BaseModel):
    """Request for diagnostic analysis."""
    findings: Optional[List[str]] = Field(None, description="List of confirmed finding IDs (legacy)")
    structured_findings: Optional[List[StructuredFinding]] = Field(None, description="Structured findings with location context (new)")
    registry_state: Optional[Dict[str, Dict]] = Field(None, description="Serialized Clinical Facts Registry for multi-step analysis")
    location_state: Optional[LocationStateModel] = Field(None, description="Serialized Location State for multi-step analysis")
    location_response: Optional[Dict[str, Any]] = Field(None, description="User's response to location question")
    active_finding_id: Optional[str] = Field(None, description="SPRINT 5: ID of currently active finding for per-finding question isolation")

    class Config:
        example = {
            "findings": [
                "reticulation",
                "traction_bronchiectasis",
                "honeycombing"
            ],
            "structured_findings": None,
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


class DebugState(BaseModel):
    """Temporary debug state for tracing location-derived features."""
    raw_findings: List[str] = Field(default_factory=list, description="Current confirmed findings")
    location_context: Dict[str, Any] = Field(default_factory=dict, description="Answered location context")
    derived_location_features: List[str] = Field(default_factory=list, description="Features derived from location by LocationEvidenceAdapter")
    known_facts: Dict[str, str] = Field(default_factory=dict, description="Clinical facts registered in ClinicalFactsRegistry")
    evidence_scores: Dict[str, float] = Field(default_factory=dict, description="Current evidence scores from DiagnosticEvidenceEngine")
    primary_candidate: Optional[str] = Field(None, description="Leading diagnosis after evidence scoring")
    next_question_target: Optional[str] = Field(None, description="Next question's target feature")


class DebugStructuredFinding(BaseModel):
    """Debug info for structured findings received from frontend."""
    selected_pattern: Optional[str] = Field(None, description="Pattern selected by user")
    selected_region: Optional[str] = Field(None, description="Lung region selected on map")
    selected_location_context: Optional[Dict[str, Any]] = Field(None, description="Location context derived from region")
    structured_finding_created: Optional[Dict[str, Any]] = Field(None, description="Structured finding object created on frontend")
    derived_location_features: List[str] = Field(default_factory=list, description="Location-derived features (14 total)")
    backend_received_structured_findings: List[Dict[str, Any]] = Field(default_factory=list, description="Structured findings received by backend")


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

    # MULTI-TRACK WORKFLOW FIELDS
    active_finding_index: int = Field(0, description="Index of currently active structured_finding (for multi-finding workflow)")
    completed_findings_count: int = Field(0, description="Number of findings marked complete")
    current_finding_track: Optional[Dict[str, Any]] = Field(None, description="Current finding's track info (pattern, questions_asked, budget, status)")

    # SPRINT 7: Finding Completion
    completion_offered: bool = Field(False, description="Whether completion card should be shown to radiologist")
    completion_data: Optional[Dict[str, Any]] = Field(None, description="Data for completion card display (pattern, confidence, characteristics, etc)")

    debug_state: Optional[DebugState] = Field(None, description="[TEMPORARY] Debug trace of location-derived features")
    debug_structured_finding: Optional[DebugStructuredFinding] = Field(None, description="[TEMPORARY] Debug trace of location-first structured finding workflow")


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


@app.get("/health",
          tags=["Health"],
          summary="Simple health check (for Playwright)",
          description="Quick GET health check for test infrastructure")
async def health_get():
    """Simple GET health check for E2E tests."""
    return {"status": "ok"}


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
    # CRITICAL DEBUG: Request parsing check
    print("\n" + "="*100)
    print("BACKEND: REQUEST PARSING DEBUG")
    print("="*100)
    print(f"request type: {type(request)}")
    print(f"request.dict() keys: {list(request.dict().keys())}")
    print(f"request.structured_findings: {request.structured_findings}")
    print(f"request.structured_findings type: {type(request.structured_findings)}")
    print(f"request.structured_findings length: {len(request.structured_findings) if request.structured_findings else 0}")
    if request.structured_findings and len(request.structured_findings) > 0:
        sf = request.structured_findings[0]
        print(f"First structured_finding: {sf}")
        print(f"  - pattern: {sf.pattern}")
        print(f"  - region_id: {getattr(sf, 'region_id', 'MISSING')}")
        print(f"  - location_context: {sf.location_context}")
    print("="*100 + "\n")

    # HARD RESET: MANDATORY structured_findings validation
    print("\n" + "="*100)
    print("BACKEND: LOCATION-FIRST WORKFLOW STRICT VALIDATION")
    print("="*100)
    print(f"Structured findings present: {request.structured_findings is not None and len(request.structured_findings) > 0}")
    print(f"Structured findings value: {request.structured_findings}")
    print(f"Legacy findings present: {request.findings is not None and len(request.findings) > 0}")
    print(f"Legacy findings value: {request.findings}")
    print("="*100 + "\n")

    # Accept either structured_findings (new) or legacy findings
    if (not request.structured_findings or len(request.structured_findings) == 0) and \
       (not request.findings or len(request.findings) == 0):
        print("[VALIDATION FAILURE] No findings provided (neither structured_findings nor legacy findings)")
        raise HTTPException(
            status_code=400,
            detail="findings_required: Either structured_findings or findings must be provided."
        )

    try:
        # DEBUG: Log incoming request
        print("\n" + "="*100)
        print("BACKEND: LOCATION-FIRST REQUEST PROCESSING")
        print("="*100)
        print(f"Structured findings count: {len(request.structured_findings)}")
        for i, sf in enumerate(request.structured_findings):
            print(f"\nStructured Finding {i}:")
            print(f"  pattern: {sf.pattern}")
            print(f"  location_context: {sf.location_context}")
            print(f"  source: {getattr(sf, 'source', 'unknown')}")
            print(f"  derived_location_features: {len(sf.derived_location_features) if sf.derived_location_features else 0} features")
        print("="*100 + "\n")

        # HARD RESET: Use structured_findings as PRIMARY source of truth
        # Legacy findings array is IGNORED when structured_findings exists
        findings_set = set()
        for sf in request.structured_findings:
            findings_set.add(sf.pattern)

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

        # NEW: Process structured findings (location-first workflow)
        # If structured findings provided, extract findings and populate location context
        if request.structured_findings:
            print("[STRUCTURED FINDINGS PROCESSING] Processing structured findings as PRIMARY source")

            try:
                # CRITICAL: Import LocationEvidenceAdapter to derive location features
                print("[STRUCTURED FINDINGS PROCESSING] Importing LocationEvidenceAdapter...")
                from src.core.location_evidence_adapter import LocationEvidenceAdapter
                adapter = LocationEvidenceAdapter()
                print("[STRUCTURED FINDINGS PROCESSING] LocationEvidenceAdapter imported successfully")

                for i, struct_finding in enumerate(request.structured_findings):
                    print(f"[STRUCTURED FINDINGS PROCESSING] Processing finding {i}...")

                    # Add pattern to findings
                    findings_set.add(struct_finding.pattern)
                    print(f"  Finding {i}: pattern={struct_finding.pattern}")

                    # Pre-populate location_state from structured finding
                    location_ctx = struct_finding.location_context

                    # CRITICAL PATCH: If location_context is empty but region_id exists, extract from zone mapping
                    laterality = location_ctx.laterality
                    cranio_caudal = location_ctx.cranio_caudal
                    extent = location_ctx.extent

                    if not laterality and hasattr(struct_finding, 'region_id') and struct_finding.region_id:
                        # Extract from region_id (frontend zone mapping)
                        # RADIOLOGICAL ORIENTATION: LEFT screen = RIGHT patient, RIGHT screen = LEFT patient
                        zone_mapping = {
                            # LEFT screen side zones map to RIGHT patient lung
                            'right_lower': {'laterality': 'right', 'cranio_caudal': 'lower', 'extent': 'focal'},
                            'right_upper': {'laterality': 'right', 'cranio_caudal': 'upper', 'extent': 'focal'},
                            # RIGHT screen side zones map to LEFT patient lung
                            'left_lower': {'laterality': 'left', 'cranio_caudal': 'lower', 'extent': 'focal'},
                            'left_upper': {'laterality': 'left', 'cranio_caudal': 'upper', 'extent': 'focal'},
                            'left_middle': {'laterality': 'left', 'cranio_caudal': 'middle', 'extent': 'focal'},
                        }
                        zone_mapping_result = zone_mapping.get(struct_finding.region_id)
                        if zone_mapping_result:
                            laterality = zone_mapping_result['laterality']
                            cranio_caudal = zone_mapping_result['cranio_caudal']
                            extent = zone_mapping_result['extent']
                            print(f"  [PATCH] Extracted from region_id {struct_finding.region_id}: {zone_mapping_result}")

                    print(f"  Creating LocationContext from location_ctx...")
                    location_state.location_context = LocationContext(
                        laterality=laterality,
                        cranio_caudal=cranio_caudal,
                        axial_distribution=location_ctx.axial_distribution,
                        extent=extent,
                        symmetry=location_ctx.symmetry,
                        source="structured_finding"
                    )
                    print(f"  LocationContext created")

                    # Mark all location fields as answered
                    location_state.answered_fields = {
                        "laterality", "cranio_caudal", "axial_distribution", "extent", "symmetry"
                    }
                    print(f"    Location context populated: laterality={location_ctx.laterality}, cranio_caudal={location_ctx.cranio_caudal}")

                    # CRITICAL: Derive location features from location context
                    print(f"  Deriving location features...")
                    derived_features = adapter.convert_to_evidence_findings(location_ctx.dict() if hasattr(location_ctx, 'dict') else location_ctx)
                    print(f"    Derived location features: {derived_features}")

                    # Add derived features to findings_set (PRIMARY PIPELINE)
                    if derived_features:
                        for feature in derived_features:
                            findings_set.add(feature)
                            print(f"      Added to findings_set: {feature}")

                            # Also register in ClinicalFactsRegistry so they're marked as known facts
                            from src.core.clinical_facts_registry import ClinicalFact, FactStatus
                            fact = ClinicalFact(
                                concept_name=feature,
                                status=FactStatus.PRESENT,
                                severity=None,
                                source="location_evidence"
                            )
                            registry.facts[feature] = fact

                print(f"[STRUCTURED FINDINGS PROCESSING] ✓ Final findings_set ({len(findings_set)} items): {findings_set}")

                # Import legacy findings array (for backward compatibility and multi-finding support)
                if request.findings:
                    print(f"[STRUCTURED FINDINGS PROCESSING] Importing legacy findings array ({len(request.findings)} items)")
                    for legacy_finding in request.findings:
                        if not legacy_finding.startswith("location_"):
                            findings_set.add(legacy_finding)
                            print(f"  Added legacy finding: {legacy_finding}")

            except Exception as e:
                import traceback
                print("\n" + "="*100)
                print("STRUCTURED FINDINGS PROCESSING ERROR")
                print("="*100)
                print(f"Exception: {repr(e)}")
                print(f"Exception type: {type(e)}")
                traceback.print_exc()
                print("="*100 + "\n")
                raise

        # FALLBACK: Process legacy findings if no structured findings provided
        if not request.structured_findings or len(request.structured_findings) == 0:
            if request.findings:
                print("[LEGACY FINDINGS PROCESSING] No structured findings - using legacy findings array")
                for finding in request.findings:
                    if finding and not finding.startswith("location_"):
                        findings_set.add(finding)
                        print(f"  Added finding: {finding}")
                print(f"[LEGACY FINDINGS PROCESSING] ✓ Final findings_set ({len(findings_set)} items): {findings_set}")

        # Otherwise, restore from request.location_state if provided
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
        print("\n" + "="*100)
        print("BACKEND: EXECUTING WORKFLOW WITH COMBINED FINDINGS")
        print("="*100)
        print(f"findings_set ({len(findings_set)} items): {sorted(findings_set)}")
        print(f"registry facts ({len(registry.facts)} items): {sorted(registry.facts.keys())[:10]}...")
        print(f"location_state complete: {location_state.is_location_complete()}")
        print("="*100 + "\n")

        # SPRINT 5: Extract per-finding findings if active_finding_id provided
        per_finding_findings = findings_set  # Default to global
        if request.active_finding_id and request.structured_findings:
            print("\n" + "="*100)
            print("[SPRINT 5] ACTIVE FINDING ISOLATION")
            print("="*100)
            print(f"active_finding_id: {request.active_finding_id}")
            per_finding_findings = workflow_engine._extract_active_finding_findings(
                request.structured_findings,
                request.active_finding_id
            )
            print(f"Global findings ({len(findings_set)}): {sorted(findings_set)}")
            print(f"Per-finding findings ({len(per_finding_findings)}): {sorted(per_finding_findings)}")

            # CRITICAL: Update location_state to match ACTIVE finding's location context
            # (not the last finding that was processed in the loop)
            print("[SPRINT 5] Updating location_state to match active finding...")
            active_finding = None
            for sf in request.structured_findings:
                if hasattr(sf, 'id') and sf.id == request.active_finding_id:
                    active_finding = sf
                    break

            if active_finding and hasattr(active_finding, 'location_context'):
                active_loc = active_finding.location_context
                location_state.location_context = LocationContext(
                    laterality=active_loc.laterality,
                    cranio_caudal=active_loc.cranio_caudal,
                    axial_distribution=active_loc.axial_distribution,
                    extent=active_loc.extent,
                    symmetry=active_loc.symmetry,
                    source="structured_finding"
                )
                print(f"[SPRINT 5] Location updated to: {active_loc.laterality} {active_loc.cranio_caudal}")

            print("="*100 + "\n")
        else:
            print("\n[SPRINT 5] No active_finding_id - using global findings\n")

        try:
            workflow_result = workflow_engine.execute_workflow(
                per_finding_findings,  # Use per-finding findings if available
                registry=registry,
                location_state=location_state,
                structured_findings=request.structured_findings,
                active_finding_id=request.active_finding_id
            )
        except Exception as e:
            print("\n" + "="*100)
            print("WORKFLOW EXECUTION ERROR")
            print("="*100)
            print(f"Exception: {repr(e)}")
            print(f"Exception type: {type(e).__name__}")
            import traceback
            traceback.print_exc()
            print("="*100 + "\n")
            raise HTTPException(
                status_code=500,
                detail=f"Workflow execution failed: {str(e)}"
            )

        # Validate output
        if not workflow_engine.validate_workflow_output(workflow_result):
            raise HTTPException(
                status_code=500,
                detail="Workflow validation failed"
            )

        # SPRINT 6: Multi-track diagnostics for multiple findings
        if request.structured_findings and len(request.structured_findings) > 1:
            print("\n" + "="*100)
            print("[SPRINT 6] MULTI-TRACK REPORT AGGREGATION")
            print("="*100)
            print(f"Structured findings count: {len(request.structured_findings)}")

            try:
                # Run per-track diagnostics
                per_track_results = workflow_engine._run_per_finding_diagnostics(
                    request.structured_findings,
                    registry,
                    location_state
                )

                # Aggregate into multi-track report
                aggregated_report = workflow_engine._aggregate_multi_track_report(
                    per_track_results,
                    request.structured_findings
                )

                # Extract components with multi-track report
                next_question_dict = workflow_result.get("next_question", {})
                syndromes = []  # Multi-track doesn't use global syndromes
                differential_dict = {}  # Multi-track doesn't use global differential
                report_dict = aggregated_report  # Use aggregated report
                workflow_status_dict = workflow_result.get("workflow_status", {})

                print("[SPRINT 6] Report aggregated with per-track impressions")
                print("="*100 + "\n")
            except Exception as e:
                print("\n[MULTI-TRACK REPORT AGGREGATION] ERROR DETECTED")
                print("="*100)
                print(f"Exception type: {type(e).__name__}")
                print(f"Exception message: {str(e)}")
                print("="*100)
                import traceback
                traceback.print_exc()
                print("="*100 + "\n")
                raise

        else:
            # Single finding or no findings: use original global diagnostics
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

        # [TEMPORARY DEBUG] Build debug_state showing location-derived features
        debug_state_dict = None
        try:
            # Extract evidence scores
            evidence_scores = {}
            evidence_list = differential_dict.get("evidence_scores_list", [])
            for score_obj in evidence_list:
                if hasattr(score_obj, "diagnosis") and hasattr(score_obj, "score"):
                    evidence_scores[score_obj.diagnosis] = score_obj.score
                elif isinstance(score_obj, dict):
                    evidence_scores[score_obj.get("diagnosis")] = score_obj.get("score", 0.0)

            # Extract location context (only answered fields)
            location_context_debug = {}
            if location_state and location_state.location_context:
                ctx = location_state.location_context
                if ctx.laterality:
                    location_context_debug["laterality"] = ctx.laterality
                if ctx.cranio_caudal:
                    location_context_debug["cranio_caudal"] = ctx.cranio_caudal
                if ctx.axial_distribution:
                    location_context_debug["axial_distribution"] = ctx.axial_distribution
                if ctx.extent:
                    location_context_debug["extent"] = ctx.extent
                if ctx.symmetry:
                    location_context_debug["symmetry"] = ctx.symmetry

            # Extract known facts from registry
            known_facts_debug = {}
            if registry and registry.facts:
                for concept_name, fact in registry.facts.items():
                    known_facts_debug[concept_name] = fact.status.value if hasattr(fact.status, "value") else str(fact.status)

            debug_state_dict = {
                "raw_findings": sorted(list(findings_set)),
                "location_context": location_context_debug,
                "derived_location_features": list(known_facts_debug.keys())[:20],  # Top 20 derived features
                "known_facts": known_facts_debug,
                "evidence_scores": evidence_scores,
                "primary_candidate": differential_dict.get("primary_candidate"),
                "next_question_target": next_question_dict.get("target_feature")
            }
        except Exception as e:
            # Debug state is optional, don't fail if it can't be built
            import traceback
            print(f"[DEBUG] Error building debug_state: {e}")
            traceback.print_exc()
            debug_state_dict = None

        # DEBUG: Build structured finding debug info
        debug_structured_finding_dict = {}

        # CRITICAL: Store reference to structured findings IMMEDIATELY
        structured_findings_list = request.structured_findings or []
        print(f"[DEBUG_SECTION] Captured structured_findings_list: {len(structured_findings_list)} findings")

        try:
            # Extract active structured finding (last one in the list)
            active_structured_finding = None
            if structured_findings_list and len(structured_findings_list) > 0:
                active_structured_finding = structured_findings_list[-1]
                print(f"[DEBUG_SECTION] Active finding: {active_structured_finding.pattern}")

            # FIRST: Derive location features from location context
            # This will be used to populate all three places in the debug output
            derived_features_dict = {}  # Map structured finding to its derived features

            if structured_findings_list:
                print(f"[DEBUG_SECTION] Processing {len(structured_findings_list)} structured findings for derivation")
                try:
                    from src.core.location_evidence_adapter import LocationEvidenceAdapter
                    adapter = LocationEvidenceAdapter()
                    print(f"[DEBUG_SECTION] LocationEvidenceAdapter imported successfully")
                except Exception as import_err:
                    print(f"[DEBUG_SECTION] ERROR importing LocationEvidenceAdapter: {import_err}")
                    adapter = None

                for i, sf in enumerate(structured_findings_list):
                    try:
                        # Derive features from location context if not provided
                        if sf.derived_location_features and len(sf.derived_location_features) > 0:
                            # Frontend provided derived features
                            derived_features_dict[i] = list(sf.derived_location_features)
                        else:
                            # Backend derives from location context
                            try:
                                if adapter:
                                    derived_features = adapter.convert_to_evidence_findings(sf.location_context.dict() if hasattr(sf.location_context, 'dict') else sf.location_context)
                                    derived_features_dict[i] = list(derived_features) if derived_features else []
                                    print(f"[DEBUG_SECTION] Finding {i}: derived {len(derived_features_dict[i])} features")
                                else:
                                    print(f"[DEBUG_SECTION] Finding {i}: adapter not available, using empty list")
                                    derived_features_dict[i] = []
                            except Exception as derive_err:
                                print(f"[DEBUG_SECTION] Error deriving features for finding {i}: {derive_err}")
                                import traceback
                                traceback.print_exc()
                                derived_features_dict[i] = []
                    except Exception as e:
                        print(f"[DEBUG_SECTION] Error processing structured finding {i}: {e}")
                        import traceback
                        traceback.print_exc()
                        derived_features_dict[i] = []

            # SECOND: Build backend_received_structured_findings array with derived features
            debug_structured_finding_dict["backend_received_structured_findings"] = []
            print(f"[DEBUG_SECTION] Building backend_received array from {len(structured_findings_list)} findings")
            if structured_findings_list:
                for i, sf in enumerate(structured_findings_list):
                    try:
                        location_ctx_dict = sf.location_context.dict() if sf.location_context else None
                        # Use derived features if available
                        features_for_this_finding = derived_features_dict.get(i, [])
                        found_dict = {
                            "pattern": sf.pattern,
                            "location_context": location_ctx_dict,
                            "derived_location_features": features_for_this_finding
                        }
                        debug_structured_finding_dict["backend_received_structured_findings"].append(found_dict)
                        print(f"[DEBUG_SECTION] Added finding {i} to backend_received: pattern={sf.pattern}")
                    except Exception as e:
                        print(f"[DEBUG_SECTION] Error serializing structured finding {i}: {e}")
                        import traceback
                        traceback.print_exc()

            # THIRD: If active finding exists, populate all debug fields with derived features
            if active_structured_finding:
                try:
                    # Get derived features for the active finding
                    active_index = len(structured_findings_list) - 1 if structured_findings_list else 0
                    derived_features = derived_features_dict.get(active_index, [])
                    print(f"[DEBUG_SECTION] Active finding index: {active_index}, derived features count: {len(derived_features)}")

                    # selected_pattern
                    debug_structured_finding_dict["selected_pattern"] = active_structured_finding.pattern

                    # selected_region - Extract region_id from structured finding
                    debug_structured_finding_dict["selected_region"] = getattr(active_structured_finding, "region_id", None)

                    # selected_location_context
                    if active_structured_finding.location_context:
                        debug_structured_finding_dict["selected_location_context"] = active_structured_finding.location_context.dict()
                    else:
                        debug_structured_finding_dict["selected_location_context"] = None

                    # structured_finding_created - Include all metadata WITH derived features
                    structured_finding_dict = {
                        "id": getattr(active_structured_finding, "id", None),
                        "region_id": getattr(active_structured_finding, "region_id", None),
                        "pattern": active_structured_finding.pattern,
                        "derived_location_features": derived_features,  # Use derived features!
                    }
                    if active_structured_finding.location_context:
                        structured_finding_dict["location_context"] = active_structured_finding.location_context.dict()
                    if active_structured_finding.characteristics:
                        structured_finding_dict["characteristics"] = active_structured_finding.characteristics
                    structured_finding_dict["source"] = getattr(active_structured_finding, "source", "map_click")
                    debug_structured_finding_dict["structured_finding_created"] = structured_finding_dict

                    # derived_location_features - Final list for debug
                    debug_structured_finding_dict["derived_location_features"] = derived_features
                    print(f"[DEBUG_SECTION] Populated all debug fields. selected_pattern={debug_structured_finding_dict.get('selected_pattern')}")

                except Exception as e:
                    print(f"[DEBUG_SECTION] Error populating debug fields from active finding: {e}")
                    import traceback
                    traceback.print_exc()

            print("\n" + "="*100)
            print("BACKEND: DEBUG STRUCTURED FINDING INFO")
            print("="*100)
            print(f"selected_pattern: {debug_structured_finding_dict.get('selected_pattern')}")
            print(f"selected_region: {debug_structured_finding_dict.get('selected_region')}")
            print(f"selected_location_context: {debug_structured_finding_dict.get('selected_location_context') is not None}")
            print(f"structured_finding_created: {debug_structured_finding_dict.get('structured_finding_created') is not None}")
            derived_count = len(debug_structured_finding_dict.get('derived_location_features', []))
            print(f"derived_location_features count: {derived_count}")
            if derived_count > 0:
                print(f"  Features: {debug_structured_finding_dict.get('derived_location_features')}")
            print(f"backend_received_structured_findings count: {len(debug_structured_finding_dict.get('backend_received_structured_findings', []))}")
            print("="*100 + "\n")

        except Exception as e:
            import traceback
            print(f"[DEBUG] Unexpected error in debug_structured_finding: {e}")
            traceback.print_exc()
            # Ensure debug_structured_finding_dict is at least an empty dict, not None
            debug_structured_finding_dict = {}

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
                "diagnostic_justification": report_dict.get("diagnostic_justification", ""),
                "multi_track_statement": report_dict.get("multi_track_statement", ""),
                "validation_status": report_dict.get("validation_status", {})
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
            } if diagnostic_lock_dict else None,
            # SPRINT 7: Finding completion
            "completion_offered": workflow_result.get("completion_offered", False),
            "completion_data": workflow_result.get("completion_data"),
            "debug_state": debug_state_dict,  # [TEMPORARY] Location-derived features trace
            "debug_structured_finding": debug_structured_finding_dict  # [TEMPORARY] Location-first structured finding trace
        }

    except ValueError as e:
        raise HTTPException(status_code=400, detail=f"Invalid findings: {str(e)}")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Analysis failed: {str(e)}")


# ============================================================================
# Graph Engine Integration (TASK 44: AYRA Alpha)
# ============================================================================

from . import graph_engine_integration

app.include_router(graph_engine_integration.router)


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
