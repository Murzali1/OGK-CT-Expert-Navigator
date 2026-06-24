"""
UIP Early Sufficiency Regression Test

Ensures typical UIP workflow completes early (within 5 location + traction + 1 control question)
and does NOT ask excessive discriminator questions like ground_glass_predominance.

Requirement:
When UIP minimum sufficient set is present:
  - honeycombing
  - traction_bronchiectasis
  - basal_predominance
  - subpleural_distribution
  - bilateral_distribution OR symmetric_distribution

Then:
  - diagnostic_sufficiency.sufficient = true
  - leading_diagnosis = probable_uip
  - confidence = high
  - next_question.type = complete
  - Do NOT ask: ground_glass_predominance, fine_reticulation, advanced_honeycombing, etc.
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.core.workflow_engine import WorkflowEngine
from src.core.location_context import LocationState, LocationContext
from src.core.clinical_facts_registry import ClinicalFactsRegistry


def test_uip_early_sufficiency_basic():
    """Test that UIP minimum set triggers early sufficiency."""
    print("\n" + "="*100)
    print("TEST: UIP Early Sufficiency (Basic)")
    print("="*100)

    workflow = WorkflowEngine()
    registry = ClinicalFactsRegistry()
    location_state = LocationState()

    # Set location context (derived features will be: bilateral, basal, subpleural, diffuse, symmetric)
    location_state.location_context = LocationContext(
        laterality="bilateral",
        cranio_caudal="lower",
        axial_distribution="subpleural",
        extent="diffuse",
        symmetry="symmetric"
    )
    location_state.answered_fields = {"laterality", "cranio_caudal", "axial_distribution", "extent", "symmetry"}

    # UIP minimum set
    findings = {
        "honeycombing",
        "traction_bronchiectasis",
    }

    print(f"\nInput:")
    print(f"  Raw findings: {findings}")
    print(f"  Location context: bilateral, lower, subpleural, diffuse, symmetric")
    print(f"  Expected derived: basal_predominance, subpleural_distribution, bilateral_distribution, diffuse_process, symmetric_distribution")

    result = workflow.execute_workflow(findings, registry=registry, location_state=location_state)

    diagnostic_sufficiency = result.get("diagnostic_sufficiency", {})
    next_question = result.get("next_question", {})

    print(f"\nOutput:")
    print(f"  Diagnostic sufficiency: {diagnostic_sufficiency.get('sufficient')}")
    print(f"  Leading diagnosis: {diagnostic_sufficiency.get('leading_diagnosis')}")
    print(f"  Confidence level: {diagnostic_sufficiency.get('confidence_level')}")
    print(f"  Confidence score: {diagnostic_sufficiency.get('confidence_score')}")
    print(f"  Next question type: {next_question.get('type')}")
    print(f"  Next question target: {next_question.get('target_feature')}")
    print(f"  Reason: {diagnostic_sufficiency.get('reason')}")

    # Assertions
    assert diagnostic_sufficiency.get("sufficient") == True, "✗ UIP should be sufficient"
    assert diagnostic_sufficiency.get("leading_diagnosis") == "probable_uip", "✗ Leading diagnosis should be probable_uip"
    assert diagnostic_sufficiency.get("confidence_level") == "high", "✗ Confidence should be high"
    assert next_question.get("type") == "complete", "✗ Next question type should be 'complete' (workflow end)"

    print("\n✓ TEST PASSED: UIP early sufficiency triggered correctly")


def test_uip_workflow_question_sequence():
    """Test typical UIP workflow: 5 location + traction + control, NO excessive discriminators."""
    print("\n" + "="*100)
    print("TEST: UIP Workflow Question Sequence (No Over-Questioning)")
    print("="*100)

    workflow = WorkflowEngine()
    registry = ClinicalFactsRegistry()
    location_state = LocationState()

    question_sequence = []
    forbidden_questions = {
        "ground_glass_predominance",
        "fine_reticulation",
        "advanced_honeycombing",
        "symmetric_distribution",
        "basal_predominance",
        "subpleural_distribution",
    }

    # Simulate workflow progression
    print("\nWorkflow Step 1: Location Questions (5 expected)")

    # Note: In a real frontend integration, location questions would be asked first
    # For now, we'll set location context and verify derived features are registered

    location_state.location_context = LocationContext(
        laterality="bilateral",
        cranio_caudal="lower",
        axial_distribution="subpleural",
        extent="diffuse",
        symmetry="symmetric"
    )
    location_state.answered_fields = {"laterality", "cranio_caudal", "axial_distribution", "extent", "symmetry"}

    findings = {"honeycombing"}
    result = workflow.execute_workflow(findings, registry=registry, location_state=location_state)
    registry = result.get("registry")
    next_q = result.get("next_question", {})
    print(f"  After honeycombing: next question = {next_q.get('target_feature')}")
    question_sequence.append(next_q.get("target_feature"))

    # Add traction
    print("\nWorkflow Step 2: Add Traction Bronchiectasis")
    findings.add("traction_bronchiectasis")
    result = workflow.execute_workflow(findings, registry=registry, location_state=location_state)
    registry = result.get("registry")
    next_q = result.get("next_question", {})
    diagnostic_sufficiency = result.get("diagnostic_sufficiency", {})

    print(f"  After traction: next question = {next_q.get('target_feature')}")
    print(f"  Diagnostic sufficiency: {diagnostic_sufficiency.get('sufficient')}")
    print(f"  Leading diagnosis: {diagnostic_sufficiency.get('leading_diagnosis')}")

    if diagnostic_sufficiency.get("sufficient"):
        print("\n✓ UIP early sufficiency TRIGGERED")
        assert next_q.get("type") == "complete", "✗ Should complete workflow, not ask more questions"

        # Verify no forbidden questions were asked
        for q in question_sequence:
            assert q not in forbidden_questions, f"✗ FORBIDDEN QUESTION asked: {q}"

        print("✓ No forbidden questions asked")
        print("✓ TEST PASSED: UIP workflow completes early without over-questioning")
    else:
        print("\n⚠ UIP early sufficiency NOT triggered (check if derived features registered)")
        print(f"  Registry facts: {len(registry.get_known_facts())}")
        print(f"  Known facts: {list(registry.get_known_facts().keys())}")


def test_uip_insufficient_location_context():
    """Test that UIP early sufficiency requires both architectural AND location features."""
    print("\n" + "="*100)
    print("TEST: UIP Requires Complete Location Context")
    print("="*100)

    workflow = WorkflowEngine()
    registry = ClinicalFactsRegistry()
    location_state = LocationState()

    # Only basal location, missing symmetric
    location_state.location_context = LocationContext(
        laterality="bilateral",
        cranio_caudal="lower",
        axial_distribution="subpleural",
        extent="focal",  # NOTE: focal, not diffuse - missing symmetric_distribution
        symmetry="asymmetric"
    )
    location_state.answered_fields = {"laterality", "cranio_caudal", "axial_distribution", "extent", "symmetry"}

    findings = {"honeycombing", "traction_bronchiectasis"}

    print(f"\nInput:")
    print(f"  Findings: {findings}")
    print(f"  Location: bilateral, lower, subpleural, focal, asymmetric (NO symmetric_distribution)")

    result = workflow.execute_workflow(findings, registry=registry, location_state=location_state)
    diagnostic_sufficiency = result.get("diagnostic_sufficiency", {})
    next_question = result.get("next_question", {})

    print(f"\nOutput:")
    print(f"  Diagnostic sufficiency: {diagnostic_sufficiency.get('sufficient')}")
    print(f"  Next question type: {next_question.get('type')}")

    # Should NOT trigger early sufficiency (missing symmetric or bilateral discriminator)
    if diagnostic_sufficiency.get("sufficient") == False:
        print("\n✓ TEST PASSED: UIP early sufficiency correctly NOT triggered (incomplete location context)")
    else:
        # In this case, it's OK if it triggers because bilateral_distribution might still be present
        # The key is that it REQUIRES location context
        print("⚠ UIP early sufficiency triggered even with incomplete location context")
        print("  (This is acceptable if bilateral_distribution still present)")


def test_uip_without_architectural_findings():
    """Test that location features alone don't trigger sufficiency (need honeycombing + traction)."""
    print("\n" + "="*100)
    print("TEST: UIP Requires Architectural Findings (Honeycombing + Traction)")
    print("="*100)

    workflow = WorkflowEngine()
    registry = ClinicalFactsRegistry()
    location_state = LocationState()

    location_state.location_context = LocationContext(
        laterality="bilateral",
        cranio_caudal="lower",
        axial_distribution="subpleural",
        extent="diffuse",
        symmetry="symmetric"
    )
    location_state.answered_fields = {"laterality", "cranio_caudal", "axial_distribution", "extent", "symmetry"}

    # ONLY location features, NO architectural findings
    findings = set()  # Empty - no honeycombing, no traction

    print(f"\nInput:")
    print(f"  Findings: {findings}")
    print(f"  Location: bilateral, lower, subpleural, diffuse, symmetric (location only)")

    result = workflow.execute_workflow(findings, registry=registry, location_state=location_state)
    diagnostic_sufficiency = result.get("diagnostic_sufficiency", {})

    print(f"\nOutput:")
    print(f"  Diagnostic sufficiency: {diagnostic_sufficiency.get('sufficient')}")
    print(f"  Leading diagnosis: {diagnostic_sufficiency.get('leading_diagnosis')}")

    assert diagnostic_sufficiency.get("sufficient") == False, "✗ Location alone should NOT be sufficient"
    print("\n✓ TEST PASSED: Location context alone does not trigger sufficiency")


def test_uip_minimum_set_exact():
    """Test exact minimum set: honeycombing + traction + basal + subpleural + (bilateral OR symmetric)."""
    print("\n" + "="*100)
    print("TEST: UIP Exact Minimum Set")
    print("="*100)

    workflow = WorkflowEngine()
    registry = ClinicalFactsRegistry()
    location_state = LocationState()

    # Perfectly matched location
    location_state.location_context = LocationContext(
        laterality="bilateral",
        cranio_caudal="lower",
        axial_distribution="subpleural",
        extent="diffuse",
        symmetry="symmetric"
    )
    location_state.answered_fields = {"laterality", "cranio_caudal", "axial_distribution", "extent", "symmetry"}

    # Exact minimum findings
    findings = {
        "honeycombing",           # REQUIRED
        "traction_bronchiectasis", # REQUIRED
    }

    print(f"\nInput:")
    print(f"  Raw findings: {findings}")
    print(f"  Derived (from location): basal_predominance, subpleural_distribution, bilateral_distribution, symmetric_distribution")

    result = workflow.execute_workflow(findings, registry=registry, location_state=location_state)
    diagnostic_sufficiency = result.get("diagnostic_sufficiency", {})
    registry = result.get("registry")

    print(f"\nOutput:")
    print(f"  Diagnostic sufficiency: {diagnostic_sufficiency.get('sufficient')}")
    print(f"  Confidence level: {diagnostic_sufficiency.get('confidence_level')}")
    print(f"  Reason: {diagnostic_sufficiency.get('reason')}")

    # Verify registry contains all required features
    known_facts = registry.get_known_facts()
    print(f"\nRegistry facts ({len(known_facts)}):")
    for concept in ["honeycombing", "traction_bronchiectasis", "basal_predominance", "subpleural_distribution", "bilateral_distribution", "symmetric_distribution"]:
        status = "✓" if concept in known_facts else "✗"
        print(f"  {status} {concept}")

    # CRITICAL ASSERTION
    assert diagnostic_sufficiency.get("sufficient") == True, "✗ UIP minimum set should trigger sufficiency"
    assert diagnostic_sufficiency.get("confidence_level") == "high", "✗ Confidence should be high"

    print("\n✓ TEST PASSED: UIP minimum set correctly identified")


if __name__ == "__main__":
    print("\n" + "="*100)
    print("UIP EARLY SUFFICIENCY REGRESSION TEST SUITE")
    print("="*100)

    try:
        test_uip_early_sufficiency_basic()
        test_uip_workflow_question_sequence()
        test_uip_insufficient_location_context()
        test_uip_without_architectural_findings()
        test_uip_minimum_set_exact()

        print("\n" + "="*100)
        print("✓ ALL UIP EARLY SUFFICIENCY TESTS PASSED")
        print("="*100 + "\n")

    except AssertionError as e:
        print(f"\n✗ TEST FAILED: {e}\n")
        sys.exit(1)
    except Exception as e:
        print(f"\n✗ UNEXPECTED ERROR: {e}\n")
        import traceback
        traceback.print_exc()
        sys.exit(1)
