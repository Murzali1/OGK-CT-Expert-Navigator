"""
Clinical Verification Scenarios - ILD Diagnostic Core

Tests the diagnostic system's clinical behavior with realistic cases.
Focuses on clinical correctness, not code correctness.

Each scenario represents a real patient presentation.
Verify that the system:
1. Identifies the correct leading diagnosis
2. Determines appropriate sufficiency/completion
3. Selects appropriate next questions
4. Handles ambiguous and contradictory cases correctly
"""

import pytest
from src.core.workflow_engine import WorkflowEngine


class TestClinicalScenarios:
    """Clinical verification scenarios."""

    def test_scenario_1_typical_uip(self):
        """
        Scenario 1: Typical UIP Pattern

        Clinical presentation:
        - Classic honeycombing (pathognomonic)
        - Traction bronchiectasis (architectural distortion)
        - Basal predominance (characteristic distribution)
        - Subpleural distribution (UIP hallmark)
        - Explicitly no air_trapping (excludes HP)
        - Explicitly no centrilobular_nodules (excludes HP)

        Expected:
        - Leading diagnosis: probable_uip
        - Sufficiency: TRUE (all required features met)
        - Confidence: HIGH
        """
        workflow = WorkflowEngine()

        findings = {
            "honeycombing",
            "traction_bronchiectasis",
            "basal_predominance",
            "subpleural_distribution",
            "no_air_trapping",
            "no_centrilobular_nodules",
            # Location context
            "location_laterality_bilateral",
            "location_distribution_lower",
            "location_symmetry_yes",
        }

        result = workflow.execute_workflow(findings)

        sufficiency = result.get("diagnostic_sufficiency", {})
        evidence = result["differential"].get("evidence_scores", {}).get("hypotheses", [])

        print(f"\n{'='*70}")
        print("Scenario 1: Typical UIP")
        print(f"{'='*70}")
        print(f"Leading diagnosis: {sufficiency.get('leading_diagnosis')}")
        print(f"Sufficient: {sufficiency.get('sufficient')}")
        print(f"Confidence: {sufficiency.get('confidence_level')}")

        # Assertions
        assert sufficiency.get("leading_diagnosis") == "probable_uip"
        assert sufficiency.get("sufficient") is True
        assert sufficiency.get("confidence_level") == "high"

        # Verify UIP is leading in differential
        if evidence:
            top_diagnosis = evidence[0]["diagnosis"]
            assert top_diagnosis == "probable_uip"

        return {
            "scenario": "1: Typical UIP",
            "leading_diagnosis": sufficiency.get("leading_diagnosis"),
            "sufficiency": sufficiency.get("sufficient"),
            "confidence": sufficiency.get("confidence_level"),
            "pass": True,
        }

    def test_scenario_2_fibrotic_hp(self):
        """
        Scenario 2: Fibrotic Hypersensitivity Pneumonitis

        Clinical presentation:
        - Air trapping (pathognomonic for HP)
        - Mosaic attenuation (key discriminator from UIP)
        - Upper/mid predominance (HP distribution)
        - Centrilobular nodules (HP pattern)
        - Reticulation (supporting)
        - Traction bronchiectasis (can coexist with fibrotic HP)

        Expected:
        - Leading diagnosis: fibrotic_hp
        - Sufficiency: TRUE
        - Confidence: HIGH
        """
        workflow = WorkflowEngine()

        findings = {
            "air_trapping",
            "mosaic_attenuation",
            "upper_mid_predominance",
            "centrilobular_nodules",
            "reticulation",
            "traction_bronchiectasis",
            # Location
            "location_laterality_bilateral",
            "location_distribution_upper",
            "location_symmetry_yes",
        }

        result = workflow.execute_workflow(findings)

        sufficiency = result.get("diagnostic_sufficiency", {})
        evidence = result["differential"].get("evidence_scores", {}).get("hypotheses", [])

        print(f"\n{'='*70}")
        print("Scenario 2: Fibrotic HP")
        print(f"{'='*70}")
        print(f"Leading diagnosis: {sufficiency.get('leading_diagnosis')}")
        print(f"Sufficient: {sufficiency.get('sufficient')}")
        print(f"Confidence: {sufficiency.get('confidence_level')}")

        # Assertions
        assert sufficiency.get("leading_diagnosis") == "fibrotic_hp"
        assert sufficiency.get("sufficient") is True
        assert sufficiency.get("confidence_level") == "high"

        # Verify HP is leading
        if evidence:
            top_diagnosis = evidence[0]["diagnosis"]
            assert top_diagnosis == "fibrotic_hp"

        return {
            "scenario": "2: Fibrotic HP",
            "leading_diagnosis": sufficiency.get("leading_diagnosis"),
            "sufficiency": sufficiency.get("sufficient"),
            "confidence": sufficiency.get("confidence_level"),
            "pass": True,
        }

    def test_scenario_3_fibrotic_nsip(self):
        """
        Scenario 3: Fibrotic NSIP

        Clinical presentation:
        - Ground glass (predominant finding)
        - Reticulation (supporting)
        - Symmetric distribution (characteristic)
        - Lower lobe predominance (typical)
        - Subpleural sparing (KEY discriminator from UIP)

        Expected:
        - Leading diagnosis: fibrotic_nsip
        - Sufficiency: TRUE
        - Confidence: HIGH
        """
        workflow = WorkflowEngine()

        findings = {
            "ground_glass_predominance",
            "reticulation",
            "symmetric_distribution",
            "lower_lobe_predominance",
            "subpleural_sparing",
            # Location
            "location_laterality_bilateral",
            "location_distribution_lower",
            "location_symmetry_yes",
        }

        result = workflow.execute_workflow(findings)

        sufficiency = result.get("diagnostic_sufficiency", {})
        evidence = result["differential"].get("evidence_scores", {}).get("hypotheses", [])

        print(f"\n{'='*70}")
        print("Scenario 3: Fibrotic NSIP")
        print(f"{'='*70}")
        print(f"Leading diagnosis: {sufficiency.get('leading_diagnosis')}")
        print(f"Sufficient: {sufficiency.get('sufficient')}")
        print(f"Confidence: {sufficiency.get('confidence_level')}")

        # Assertions
        assert sufficiency.get("leading_diagnosis") == "fibrotic_nsip"
        assert sufficiency.get("sufficient") is True
        assert sufficiency.get("confidence_level") == "high"

        # Verify NSIP is leading
        if evidence:
            top_diagnosis = evidence[0]["diagnosis"]
            assert top_diagnosis == "fibrotic_nsip"

        return {
            "scenario": "3: Fibrotic NSIP",
            "leading_diagnosis": sufficiency.get("leading_diagnosis"),
            "sufficiency": sufficiency.get("sufficient"),
            "confidence": sufficiency.get("confidence_level"),
            "pass": True,
        }

    def test_scenario_4_localized_scar(self):
        """
        Scenario 4: Localized Fibrotic Scar

        Clinical presentation:
        - Focal/localized findings (defining feature)
        - Unilateral (one-sided)
        - Architectural distortion (scarring marker)
        - Explicitly no honeycombing (excludes UIP)
        - Explicitly no traction bronchiectasis (excludes ILD)
        - Mild changes (compatible with scar)

        Expected:
        - Leading diagnosis: localized_fibrotic_scar_pattern
        - Sufficiency: TRUE or MODERATE
        - Confidence: MODERATE or HIGH
        """
        workflow = WorkflowEngine()

        findings = {
            "reticulation",
            "unilateral_or_focal",
            "architectural_distortion",
            "no_honeycombing",
            "no_traction_bronchiectasis",
            # Location
            "location_laterality_unilateral",
            "location_distribution_upper",
            "location_symmetry_no",
        }

        result = workflow.execute_workflow(findings)

        sufficiency = result.get("diagnostic_sufficiency", {})

        print(f"\n{'='*70}")
        print("Scenario 4: Localized Fibrotic Scar")
        print(f"{'='*70}")
        print(f"Leading diagnosis: {sufficiency.get('leading_diagnosis')}")
        print(f"Sufficient: {sufficiency.get('sufficient')}")
        print(f"Confidence: {sufficiency.get('confidence_level')}")

        # Assertions
        assert sufficiency.get("leading_diagnosis") == "localized_fibrotic_scar_pattern"
        assert sufficiency.get("confidence_level") in ["moderate", "high"]

        return {
            "scenario": "4: Localized Scar",
            "leading_diagnosis": sufficiency.get("leading_diagnosis"),
            "sufficiency": sufficiency.get("sufficient"),
            "confidence": sufficiency.get("confidence_level"),
            "pass": True,
        }

    def test_scenario_5_organizing_pneumonia(self):
        """
        Scenario 5: Organizing Pneumonia

        Clinical presentation:
        - Consolidation (defining feature)
        - Ground glass (supporting)
        - Explicitly no reticulation (excludes fibrotic disease)
        - Explicitly no honeycombing (excludes UIP)
        - Explicitly no traction (excludes fibrosis)

        Expected:
        - Leading diagnosis: organizing_pneumonia
        - Sufficiency: TRUE or MODERATE
        """
        workflow = WorkflowEngine()

        findings = {
            "consolidation_lobar_or_segmental",
            "ground_glass_predominance",
            "no_reticulation",
            "no_honeycombing",
            "no_traction_bronchiectasis",
            # Location
            "location_laterality_bilateral",
            "location_distribution_random",
            "location_symmetry_no",
        }

        result = workflow.execute_workflow(findings)

        sufficiency = result.get("diagnostic_sufficiency", {})

        print(f"\n{'='*70}")
        print("Scenario 5: Organizing Pneumonia")
        print(f"{'='*70}")
        print(f"Leading diagnosis: {sufficiency.get('leading_diagnosis')}")
        print(f"Sufficient: {sufficiency.get('sufficient')}")
        print(f"Confidence: {sufficiency.get('confidence_level')}")

        # Assertions
        assert sufficiency.get("leading_diagnosis") == "organizing_pneumonia"
        assert sufficiency.get("confidence_level") in ["moderate", "high"]

        return {
            "scenario": "5: Organizing Pneumonia",
            "leading_diagnosis": sufficiency.get("leading_diagnosis"),
            "sufficiency": sufficiency.get("sufficient"),
            "confidence": sufficiency.get("confidence_level"),
            "pass": True,
        }

    def test_scenario_6_ambiguous_ild(self):
        """
        Scenario 6: Ambiguous ILD (Insufficient Data)

        Clinical presentation:
        - Only ground glass and reticulation
        - No specific discriminators
        - Could be multiple diagnoses

        Expected:
        - Sufficiency: FALSE (insufficient data)
        - Next question: HIGH-VALUE DISCRIMINATOR
          (should ask about air_trapping, honeycombing, subpleural_sparing, etc.)
        """
        workflow = WorkflowEngine()

        findings = {
            "ground_glass_predominance",
            "reticulation",
        }

        result = workflow.execute_workflow(findings)

        sufficiency = result.get("diagnostic_sufficiency", {})
        next_question = result.get("next_question", {})

        print(f"\n{'='*70}")
        print("Scenario 6: Ambiguous ILD")
        print(f"{'='*70}")
        print(f"Sufficient: {sufficiency.get('sufficient')}")
        print(f"Confidence: {sufficiency.get('confidence_level')}")
        print(f"Next question type: {next_question.get('type')}")
        print(f"Next question: {next_question.get('question')}")

        # Assertions
        assert sufficiency.get("sufficient") is False
        assert next_question is not None
        # Should ask discriminating question (not just related findings)
        assert next_question.get("type") in ["discriminating", "location", "characteristic"]

        return {
            "scenario": "6: Ambiguous ILD",
            "leading_diagnosis": sufficiency.get("leading_diagnosis"),
            "sufficiency": sufficiency.get("sufficient"),
            "confidence": sufficiency.get("confidence_level"),
            "next_question": next_question.get("target_feature"),
            "pass": True,
        }

    def test_scenario_7_contradictory_findings(self):
        """
        Scenario 7: Contradictory Findings

        Clinical presentation:
        - Honeycombing (suggests UIP)
        - Explicitly no reticulation (contradicts honeycombing)
        - Unusual combination (should be flagged)

        Expected:
        - Low confidence or warning
        - System should indicate inconsistency
        - Suggest further evaluation
        """
        workflow = WorkflowEngine()

        findings = {
            "honeycombing",
            "no_reticulation",
        }

        result = workflow.execute_workflow(findings)

        sufficiency = result.get("diagnostic_sufficiency", {})

        print(f"\n{'='*70}")
        print("Scenario 7: Contradictory Findings")
        print(f"{'='*70}")
        print(f"Sufficient: {sufficiency.get('sufficient')}")
        print(f"Confidence: {sufficiency.get('confidence_level')}")
        print(f"Reason: {sufficiency.get('reason')}")

        # Assertions
        # Should recognize as insufficient/problematic
        assert sufficiency.get("sufficient") is False
        assert sufficiency.get("confidence_level") in ["low", "moderate"]

        return {
            "scenario": "7: Contradictory Findings",
            "leading_diagnosis": sufficiency.get("leading_diagnosis"),
            "sufficiency": sufficiency.get("sufficient"),
            "confidence": sufficiency.get("confidence_level"),
            "pass": True,
        }


def run_all_scenarios():
    """Run all clinical scenarios and print summary table."""
    test_instance = TestClinicalScenarios()

    results = []

    try:
        results.append(test_instance.test_scenario_1_typical_uip())
    except AssertionError as e:
        results.append({
            "scenario": "1: Typical UIP",
            "pass": False,
            "error": str(e),
        })

    try:
        results.append(test_instance.test_scenario_2_fibrotic_hp())
    except AssertionError as e:
        results.append({
            "scenario": "2: Fibrotic HP",
            "pass": False,
            "error": str(e),
        })

    try:
        results.append(test_instance.test_scenario_3_fibrotic_nsip())
    except AssertionError as e:
        results.append({
            "scenario": "3: Fibrotic NSIP",
            "pass": False,
            "error": str(e),
        })

    try:
        results.append(test_instance.test_scenario_4_localized_scar())
    except AssertionError as e:
        results.append({
            "scenario": "4: Localized Scar",
            "pass": False,
            "error": str(e),
        })

    try:
        results.append(test_instance.test_scenario_5_organizing_pneumonia())
    except AssertionError as e:
        results.append({
            "scenario": "5: Organizing Pneumonia",
            "pass": False,
            "error": str(e),
        })

    try:
        results.append(test_instance.test_scenario_6_ambiguous_ild())
    except AssertionError as e:
        results.append({
            "scenario": "6: Ambiguous ILD",
            "pass": False,
            "error": str(e),
        })

    try:
        results.append(test_instance.test_scenario_7_contradictory_findings())
    except AssertionError as e:
        results.append({
            "scenario": "7: Contradictory Findings",
            "pass": False,
            "error": str(e),
        })

    # Print summary table
    print(f"\n{'='*100}")
    print("CLINICAL VERIFICATION SUMMARY")
    print(f"{'='*100}")
    print(f"\n{'Scenario':<30} | {'Leading Diagnosis':<25} | {'Sufficient':<12} | {'Confidence':<12} | {'Status':<8}")
    print("-" * 100)

    for result in results:
        scenario = result.get("scenario", "Unknown")
        diagnosis = result.get("leading_diagnosis", "N/A")
        sufficient = str(result.get("sufficiency", "N/A"))
        confidence = result.get("confidence", "N/A")
        status = "✓ PASS" if result.get("pass") is True else "✗ FAIL"

        print(f"{scenario:<30} | {diagnosis:<25} | {sufficient:<12} | {confidence:<12} | {status:<8}")

    print("-" * 100)

    # Summary
    passed = sum(1 for r in results if r.get("pass") is True)
    total = len(results)
    print(f"\nResults: {passed}/{total} scenarios passed\n")

    return results


if __name__ == "__main__":
    run_all_scenarios()
