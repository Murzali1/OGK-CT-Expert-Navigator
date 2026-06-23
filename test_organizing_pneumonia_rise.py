"""
Test that organizing_pneumonia rises when consolidation is added.

Scenario 1: ground_glass + focal/subpleural location
  Expected: localized_scar_pattern leads

Scenario 2: ground_glass + consolidation + focal/subpleural location
  Expected: organizing_pneumonia should rise significantly
           (consolidation +8 + ground_glass +5 + focal +3 + subpleural +3 = +19)
"""

from src.core.workflow_engine import WorkflowEngine
from src.core.location_context import LocationContext, LocationState

def test_scenario(findings, location_label, location_context):
    """Test a scenario and show differential ranking."""
    print("\n" + "="*80)
    print(f"Scenario: {location_label}")
    print(f"Findings: {findings}")
    print("="*80)

    workflow = WorkflowEngine()

    location_state = LocationState()
    location_state.location_context = location_context
    location_state.answered_fields = {
        "laterality",
        "cranio_caudal",
        "axial_distribution",
        "extent",
        "symmetry"
    }

    result = workflow.execute_workflow(findings, location_state=location_state)

    differential = result.get("differential", {})
    primary = differential.get("primary_candidate")

    # Extract evidence scores
    evidence_list = differential.get("evidence_scores_list", [])

    print(f"\nPrimary candidate: {primary}")
    print(f"\nEvidence scores (sorted by current value):")
    for score in sorted(evidence_list, key=lambda x: x.score, reverse=True):
        print(f"  {score.diagnosis}: {score.score:.1f}")

    next_q = result.get("next_question", {})
    print(f"\nNext question: {next_q.get('target_feature')}")

    return primary, [s.score for s in sorted(evidence_list, key=lambda x: x.score, reverse=True)]

# Test scenario 1: Ground glass alone with focal/subpleural location
print("\nTEST: Organizing Pneumonia Evidence Weights")

location_focal_subpleural = LocationContext(
    laterality="right",
    cranio_caudal="upper",
    axial_distribution="subpleural",
    extent="focal",
    symmetry="asymmetric"
)

findings_ggo_only = {"ground_glass_predominance"}
primary1, scores1 = test_scenario(
    findings_ggo_only,
    "Ground glass only + focal/subpleural location",
    location_focal_subpleural
)

# Test scenario 2: Ground glass + consolidation with focal/subpleural location
findings_ggo_consolidation = {"ground_glass_predominance", "consolidation"}
primary2, scores2 = test_scenario(
    findings_ggo_consolidation,
    "Ground glass + consolidation + focal/subpleural location",
    location_focal_subpleural
)

# Analysis
print("\n" + "="*80)
print("ANALYSIS")
print("="*80)

print(f"\nScenario 1 (GGO only):")
print(f"  Primary: {primary1}")

print(f"\nScenario 2 (GGO + consolidation):")
print(f"  Primary: {primary2}")

print(f"\nExpected behavior:")
print(f"  Scenario 1: localized_fibrotic_scar_pattern leads (focal/subpleural boost)")
print(f"  Scenario 2: organizing_pneumonia should rise significantly")
print(f"             (consolidation +8 + ground_glass +5 + focal +3 + subpleural +3)")
print(f"\n  If organizing_pneumonia rises to compete with or exceed scar_pattern,")
print(f"  the evidence weights are working correctly.")

print("\n" + "="*80)
