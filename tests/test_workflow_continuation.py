"""Regression tests for workflow continuation after negative answers."""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.core.workflow_engine import WorkflowEngine
from src.core.location_context import LocationState, LocationContext
from src.core.clinical_facts_registry import ClinicalFactsRegistry


def test_workflow_continues_after_no_reticulation():
    """
    CRITICAL BUG FIX TEST

    Workflow should continue asking questions after:
    ground_glass + no_reticulation

    Expected next questions:
    - consolidation
    - nodule
    - air_bronchogram
    - cavity
    - halo
    """
    print("\n" + "="*100)
    print("TEST: Workflow Continues After no_reticulation")
    print("="*100)

    workflow = WorkflowEngine()
    registry = ClinicalFactsRegistry()

    location_state = LocationState()
    location_state.location_context = LocationContext(
        laterality="left",
        cranio_caudal="upper",
        axial_distribution="central",
        extent="focal",
        symmetry="asymmetric",
        source="structured_finding"
    )
    location_state.answered_fields = {"laterality", "cranio_caudal", "axial_distribution", "extent", "symmetry"}

    # Step 1: Initial findings = ground_glass
    findings = {"ground_glass"}
    result1 = workflow.execute_workflow(findings, registry=registry, location_state=location_state)
    next_q1 = result1.get("next_question", {})
    print(f"\nAfter ground_glass:")
    print(f"  Question: {next_q1.get('target_feature')}")
    assert next_q1.get("type") != "complete", "Should NOT be complete after initial pattern"

    # Step 2: Answer "no_reticulation"
    findings.add("no_reticulation")
    result2 = workflow.execute_workflow(findings, registry=registry, location_state=location_state)
    next_q2 = result2.get("next_question", {})
    print(f"\nAfter no_reticulation:")
    print(f"  Question: {next_q2.get('target_feature')}")
    print(f"  Type: {next_q2.get('type')}")

    # CRITICAL: Should NOT be complete
    assert next_q2.get("type") != "complete", \
        f"BUG: Workflow stopped after no_reticulation. Got: {next_q2}"

    # Should ask about other discriminators
    next_feature = next_q2.get("target_feature", "")
    allowed_next = {
        "consolidation", "nodule", "air_bronchogram",
        "cavity", "halo", "cavity_with_halo"
    }

    assert next_feature in allowed_next or next_feature.startswith("consolidation_"), \
        f"Should ask about {allowed_next}, got: {next_feature}"

    print(f"\n✓ TEST PASSED: Workflow continues with: {next_feature}")
    print("="*100 + "\n")


def test_multiple_questions_continue():
    """
    Workflow should continue asking multiple questions without stalling.

    Pattern should not be marked complete prematurely.
    """
    print("\n" + "="*100)
    print("TEST: Multiple Questions Continue Without Stalling")
    print("="*100)

    workflow = WorkflowEngine()

    location_state = LocationState()
    location_state.location_context = LocationContext(
        laterality="right",
        cranio_caudal="middle",
        axial_distribution="central",
        extent="multifocal",
        symmetry="symmetric",
        source="structured_finding"
    )
    location_state.answered_fields = {"laterality", "cranio_caudal", "axial_distribution", "extent", "symmetry"}

    findings = {"consolidation"}
    question_count = 0

    # Ask questions repeatedly, ensure workflow continues
    for iteration in range(15):
        result = workflow.execute_workflow(findings, registry=None, location_state=location_state)
        next_q = result.get("next_question", {})

        if next_q.get("type") == "complete":
            print(f"\n✓ Workflow completed at iteration {iteration} after {question_count} questions")
            assert question_count >= 3, f"Should ask at least 3 questions, only got {question_count}"
            break

        target = next_q.get("target_feature", "")
        if target:
            question_count += 1
            print(f"  Q{question_count}: {target}")
            findings.add(target)

    print("="*100 + "\n")


if __name__ == "__main__":
    try:
        test_workflow_continues_after_no_reticulation()
        test_multiple_questions_continue()

        print("\n" + "="*100)
        print("✓ ALL WORKFLOW CONTINUATION TESTS PASSED")
        print("="*100 + "\n")
    except AssertionError as e:
        print(f"\n✗ TEST FAILED: {e}\n")
        sys.exit(1)
