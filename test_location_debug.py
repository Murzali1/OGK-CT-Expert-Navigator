"""
Test script to verify Location Evidence Adapter debug logging.

Test case:
- ground_glass
- right (unilateral)
- upper
- subpleural
- focal
- asymmetric

Expected derived findings:
- focal_process
- unilateral_process
- asymmetric_distribution
- upper_predominance
- subpleural_distribution

Expected score effects:
- UIP suppressed
- NSIP suppressed
- HP suppressed
"""

import logging
from src.core.workflow_engine import WorkflowEngine
from src.core.location_context import LocationContext, LocationState

# Configure logging to see DEBUG output
logging.basicConfig(
    level=logging.INFO,
    format='%(message)s'
)

print("\n" + "="*80)
print("LOCATION EVIDENCE ADAPTER DEBUG TEST")
print("="*80)
print("\n🔬 TEST CASE: Focal unilateral ground glass in right upper lobe, subpleural")
print("\nInputs:")
print("  - Finding: ground_glass_predominance")
print("  - Laterality: right (unilateral)")
print("  - Location: upper, subpleural, focal, asymmetric")
print("\n" + "="*80 + "\n")

# Initialize workflow
workflow = WorkflowEngine()

# Create location state with all 5 fields answered
location_state = LocationState()
location_state.location_context = LocationContext(
    laterality="right",          # unilateral
    cranio_caudal="upper",       # upper
    axial_distribution="subpleural",
    extent="focal",
    symmetry="asymmetric"
)
location_state.answered_fields = {
    "laterality",
    "cranio_caudal",
    "axial_distribution",
    "extent",
    "symmetry"
}

print(f"Location complete? {location_state.is_location_complete()}")
print(f"Answered fields count: {len(location_state.answered_fields)}\n")

# Execute workflow with this location
findings = {"ground_glass_predominance"}

print("Executing workflow...\n")
result = workflow.execute_workflow(findings, location_state=location_state)

print("\n" + "="*80)
print("WORKFLOW RESULT SUMMARY")
print("="*80)

# Extract some results
next_q = result.get("next_question", {})
print(f"\nNext question type: {next_q.get('type')}")
print(f"Next question target: {next_q.get('target_feature')}")

differential = result.get("differential", {})
print(f"\nPrimary candidate: {differential.get('primary_candidate')}")

evidence_response = differential.get("evidence_scores", {})
scores = evidence_response.get("scores", {})
if scores:
    print("\nFinal evidence scores:")
    for diagnosis, score in sorted(scores.items(), key=lambda x: x[1], reverse=True):
        print(f"  {diagnosis}: {score:.1f}")

print("\n" + "="*80)
