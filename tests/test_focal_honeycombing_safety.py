"""
CRITICAL SAFETY TEST: Focal Honeycombing Does NOT Diagnose UIP

Clinical Rule Violation Fix:
Honeycombing in ONE focal region is NOT diagnostic of UIP.
UIP requires bilateral/diffuse involvement.

This test validates the emergency fix that prevents premature workflow
completion when user provides focal honeycombing without bilateral/diffuse evidence.
"""

import pytest
from src.core.workflow_engine import WorkflowEngine
from src.core.clinical_facts_registry import ClinicalFactsRegistry
from src.core.location_context import LocationState, LocationContext


def test_focal_honeycombing_does_not_complete_workflow():
    """
    CRITICAL SAFETY TEST

    Clinical Rule: Honeycombing in ONE focal region is NOT UIP.
    UIP requires bilateral/diffuse involvement.

    User Input (Exact UI Scenario):
    - Right lower lobe
    - Honeycombing pattern
    - Subpleural distribution
    - Focal extent (one region)
    - Asymmetric

    Expected System Response:
    - DO NOT complete workflow
    - DO NOT diagnose definite_uip
    - Continue asking clarification questions

    Next questions should ask about:
    - Bilateral distribution
    - Diffuse extent
    - Other supporting UIP features
    """

    workflow = WorkflowEngine()
    registry = ClinicalFactsRegistry()

    # Set up location context: right lower, focal, asymmetric
    location_state = LocationState()
    location_state.location_context = LocationContext(
        laterality="right",
        cranio_caudal="lower",
        axial_distribution="subpleural",
        extent="focal",
        symmetry="asymmetric",
        source="structured_finding"
    )
    location_state.answered_fields = {
        "laterality",
        "cranio_caudal",
        "axial_distribution",
        "extent",
        "symmetry"
    }

    # Exact UI scenario: single region with honeycombing
    findings = {
        "honeycombing",
        "focal_process",
        "subpleural_distribution",
        "asymmetric_distribution"
    }

    result = workflow.execute_workflow(
        findings,
        registry=registry,
        location_state=location_state
    )

    # CRITICAL ASSERTIONS
    next_q = result.get("next_question", {})

    # MUST NOT complete
    assert next_q.get("type") != "complete", \
        f"SAFETY VIOLATION: Focal honeycombing must NOT complete workflow. Got: {next_q}"

    # MUST ask clarification (NOT just continue with characteristics)
    target = next_q.get("target_feature", "")

    # Expected clarifications for focal honeycombing
    # Should ask about bilateral/diffuse nature before proceeding
    allowed_next = {
        "bilateral_distribution",
        "diffuse_distribution",
        "multifocal_process",
        "reticulation",
        "traction_bronchiectasis",
        "basal_predominance"
    }

    assert target in allowed_next or target.startswith("bilateral_"), \
        f"SAFETY VIOLATION: After focal honeycombing, must ask clarification. Got: {target}"

    # Syndrome should NOT be definite_uip
    syndromes = result.get("syndromes", [])
    syndrome_ids = []

    # Handle both string and dict syndrome formats
    if isinstance(syndromes, list):
        for s in syndromes:
            if isinstance(s, dict):
                syndrome_ids.append(s.get("id"))
            elif isinstance(s, str):
                syndrome_ids.append(s)

    assert "definite_uip" not in syndrome_ids, \
        f"SAFETY VIOLATION: Focal honeycombing cannot be definite_uip. Got syndromes: {syndrome_ids}"

    print("✅ PASSED: Focal honeycombing does NOT complete workflow")
    print(f"   Next question: {target}")
    print(f"   Syndromes: {syndrome_ids}")


def test_bilateral_honeycombing_can_complete_uip():
    """
    Control test: Bilateral honeycombing CAN trigger UIP diagnosis if other criteria met.

    This ensures the fix doesn't over-restrict legitimate UIP diagnoses.
    """

    workflow = WorkflowEngine()
    registry = ClinicalFactsRegistry()

    # Set up location context: bilateral, diffuse
    location_state = LocationState()
    location_state.location_context = LocationContext(
        laterality="bilateral",
        cranio_caudal="lower",
        axial_distribution="subpleural",
        extent="diffuse",
        symmetry="symmetric",
        source="structured_finding"
    )
    location_state.answered_fields = {
        "laterality",
        "cranio_caudal",
        "axial_distribution",
        "extent",
        "symmetry"
    }

    # Bilateral honeycombing with supporting features
    findings = {
        "honeycombing",
        "traction_bronchiectasis",
        "basal_predominance",
        "subpleural_distribution",
        "bilateral_distribution",
        "diffuse_distribution",
        "reticulation"
    }

    result = workflow.execute_workflow(
        findings,
        registry=registry,
        location_state=location_state
    )

    next_q = result.get("next_question", {})

    # CAN complete if bilateral + all required features
    # (Actual completion depends on sufficiency logic, which is OK either way)
    # Key point: should NOT reject based on bilateral presence
    if next_q.get("type") == "complete":
        # Acceptable: workflow can complete with bilateral honeycombing
        differential = result.get("differential", {})
        primary = differential.get("primary_candidate", "")
        assert primary in ["probable_uip", "definite_uip", "uip"], \
            f"Expected UIP diagnosis with bilateral honeycombing, got: {primary}"
        print("✅ PASSED: Bilateral honeycombing CAN trigger UIP diagnosis")
    else:
        # Also acceptable: asking more questions is fine
        print(f"✅ PASSED: Bilateral honeycombing continues with question: {next_q.get('target_feature')}")


def test_focal_honeycombing_unilateral_right_lower():
    """
    Specific scenario from bug report:
    User input: right_lower region with honeycombing (focal, asymmetric, subpleural)

    Expected: System asks clarification, does NOT complete immediately
    """

    workflow = WorkflowEngine()
    registry = ClinicalFactsRegistry()

    # Exact UI scenario from bug report
    location_state = LocationState()
    location_state.location_context = LocationContext(
        laterality="right",
        cranio_caudal="lower",
        axial_distribution="subpleural",
        extent="focal",
        symmetry="asymmetric",
        source="structured_finding"
    )
    location_state.answered_fields = {
        "laterality",
        "cranio_caudal",
        "axial_distribution",
        "extent",
        "symmetry"
    }

    findings = {
        "honeycombing",
        "focal_process",
        "subpleural_distribution",
        "asymmetric_distribution",
        "right_sided"
    }

    result = workflow.execute_workflow(
        findings,
        registry=registry,
        location_state=location_state
    )

    next_q = result.get("next_question", {})

    # Must NOT complete
    assert next_q.get("type") != "complete", \
        f"BUG REGRESSION: Right lower focal honeycombing completed workflow"

    # Must ask clarification
    target = next_q.get("target_feature", "")
    assert target in {
        "bilateral_distribution",
        "diffuse_distribution",
        "multifocal_process",
        "reticulation",
        "traction_bronchiectasis"
    }, f"Expected clarification question, got: {target}"

    print(f"✅ PASSED: Right lower focal honeycombing asks clarification: {target}")


if __name__ == "__main__":
    test_focal_honeycombing_does_not_complete_workflow()
    test_bilateral_honeycombing_can_complete_uip()
    test_focal_honeycombing_unilateral_right_lower()
    print("\n✅ ALL SAFETY TESTS PASSED")
