"""
Phase 4 Tests - Diagnostic Sufficiency Engine

Verifies that workflow completion is based on diagnostic sufficiency,
not just lack of remaining questions.
"""

import pytest
from src.core.diagnostic_sufficiency_engine import DiagnosticSufficiencyEngine
from src.core.workflow_engine import WorkflowEngine


class TestDiagnosticSufficiencyEngine:
    """Test sufficiency evaluation."""

    def test_case_1_sufficient_uip(self):
        """
        Case 1: UIP with all required features.

        Findings:
        - honeycombing
        - traction_bronchiectasis
        - basal_predominance
        - subpleural_distribution

        Expected:
        - sufficient = true
        - leading_diagnosis = probable_uip
        - confidence_level = high
        """
        engine = DiagnosticSufficiencyEngine()

        findings = {
            "honeycombing",
            "traction_bronchiectasis",
            "basal_predominance",
            "subpleural_distribution",
        }

        result = engine.evaluate_sufficiency(findings, "probable_uip", [])

        assert result["sufficient"] is True
        assert result["leading_diagnosis"] == "probable_uip"
        assert result["confidence_level"] == "high"
        assert len(result["required_features_missing"]) == 0

    def test_case_2_insufficient_nsip(self):
        """
        Case 2: NSIP with incomplete data.

        Findings:
        - reticulation
        - ground_glass

        Missing:
        - symmetric_distribution

        Expected:
        - sufficient = false
        - confidence_level = low|moderate
        """
        engine = DiagnosticSufficiencyEngine()

        findings = {"reticulation", "ground_glass_predominance"}

        result = engine.evaluate_sufficiency(findings, "fibrotic_nsip", [])

        assert result["sufficient"] is False
        assert result["confidence_level"] in ["low", "moderate"]
        assert len(result["required_features_missing"]) > 0

    def test_case_3_insufficient_hp_minimal(self):
        """
        Case 3: HP with minimal data (just air_trapping).

        Findings:
        - air_trapping

        Missing:
        - mosaic_attenuation (required)

        Expected:
        - sufficient = false
        """
        engine = DiagnosticSufficiencyEngine()

        findings = {"air_trapping"}

        result = engine.evaluate_sufficiency(findings, "fibrotic_hp", [])

        assert result["sufficient"] is False
        assert "mosaic_attenuation" in result["required_features_missing"]

    def test_case_4_sufficient_hp(self):
        """
        Case 4: HP with all required features and support.

        Findings:
        - air_trapping
        - mosaic_attenuation
        - upper_mid_predominance
        - centrilobular_nodules

        Expected:
        - sufficient = true
        - leading_diagnosis = fibrotic_hp
        - confidence_level = high
        """
        engine = DiagnosticSufficiencyEngine()

        findings = {
            "air_trapping",
            "mosaic_attenuation",
            "upper_mid_predominance",
            "centrilobular_nodules",
        }

        result = engine.evaluate_sufficiency(findings, "fibrotic_hp", [])

        assert result["sufficient"] is True
        assert result["leading_diagnosis"] == "fibrotic_hp"
        assert result["confidence_level"] == "high"
        assert result["strong_support_count"] >= 2

    def test_critical_exclusions_prevent_sufficiency(self):
        """Test that critical exclusions prevent sufficiency."""
        engine = DiagnosticSufficiencyEngine()

        # UIP with all required features BUT has critical exclusion
        findings = {
            "honeycombing",
            "traction_bronchiectasis",
            "basal_predominance",
            "subpleural_distribution",
            "centrilobular_nodules",  # Critical exclusion for UIP
        }

        result = engine.evaluate_sufficiency(findings, "probable_uip", [])

        assert result["sufficient"] is False
        assert len(result["critical_exclusions_violated"]) > 0

    def test_or_condition_in_required_features(self):
        """Test OR condition handling in required features."""
        engine = DiagnosticSufficiencyEngine()

        # UIP requires "honeycombing OR traction_bronchiectasis"
        # Test with only honeycombing
        findings = {
            "honeycombing",
            "basal_predominance",
            "subpleural_distribution",
        }

        result = engine.evaluate_sufficiency(findings, "probable_uip", [])

        # Should have met the OR condition
        assert "honeycombing OR traction_bronchiectasis" in result["required_features_met"]

    def test_confidence_score_calculation(self):
        """Test that confidence scores increase with more features."""
        engine = DiagnosticSufficiencyEngine()

        # Minimal features
        findings1 = {"honeycombing", "basal_predominance"}
        result1 = engine.evaluate_sufficiency(findings1, "probable_uip", [])
        conf1 = result1["confidence_score"]

        # Complete features with support
        findings2 = {
            "honeycombing",
            "basal_predominance",
            "subpleural_distribution",
            "architectural_distortion",
            "reticulation",
        }
        result2 = engine.evaluate_sufficiency(findings2, "probable_uip", [])
        conf2 = result2["confidence_score"]

        assert conf2 > conf1, "More features should increase confidence"

    def test_strong_support_features_boost_confidence(self):
        """Test that strong support features increase confidence."""
        engine = DiagnosticSufficiencyEngine()

        # Minimal: just required
        findings1 = {
            "honeycombing",
            "basal_predominance",
            "subpleural_distribution",
        }
        result1 = engine.evaluate_sufficiency(findings1, "probable_uip", [])

        # With strong support
        findings2 = {
            "honeycombing",
            "basal_predominance",
            "subpleural_distribution",
            "architectural_distortion",  # Strong support
            "reticulation",  # Strong support
            "bilateral_symmetric",  # Strong support
        }
        result2 = engine.evaluate_sufficiency(findings2, "probable_uip", [])

        assert result2["strong_support_count"] > result1["strong_support_count"]
        assert result2["confidence_score"] > result1["confidence_score"]


class TestWorkflowIntegrationPhase4:
    """Test Phase 4 integration with workflow."""

    def test_sufficiency_in_workflow_result(self):
        """Test that sufficiency is included in workflow result."""
        workflow = WorkflowEngine()

        findings = {
            "honeycombing",
            "traction_bronchiectasis",
            "basal_predominance",
            "subpleural_distribution",
        }

        result = workflow.execute_workflow(findings)

        assert "diagnostic_sufficiency" in result
        assert "sufficient" in result["diagnostic_sufficiency"]
        assert "confidence_level" in result["diagnostic_sufficiency"]
        assert "leading_diagnosis" in result["diagnostic_sufficiency"]

    def test_sufficient_uip_case(self):
        """Test UIP sufficiency case through workflow."""
        workflow = WorkflowEngine()

        findings = {
            "honeycombing",
            "traction_bronchiectasis",
            "basal_predominance",
            "subpleural_distribution",
            "location_laterality_bilateral",
            "location_distribution_lower",
            "location_symmetry_yes",
        }

        result = workflow.execute_workflow(findings)

        sufficiency = result.get("diagnostic_sufficiency", {})
        assert sufficiency.get("sufficient") is True

    def test_insufficient_nsip_case(self):
        """Test NSIP insufficiency case through workflow."""
        workflow = WorkflowEngine()

        findings = {
            "reticulation",
            "ground_glass_predominance",
        }

        result = workflow.execute_workflow(findings)

        sufficiency = result.get("diagnostic_sufficiency", {})
        assert sufficiency.get("sufficient") is False

    def test_sufficient_hp_case(self):
        """Test HP sufficiency case through workflow."""
        workflow = WorkflowEngine()

        findings = {
            "air_trapping",
            "mosaic_attenuation",
            "upper_mid_predominance",
            "centrilobular_nodules",
            "location_laterality_bilateral",
            "location_distribution_upper",
            "location_symmetry_yes",
        }

        result = workflow.execute_workflow(findings)

        sufficiency = result.get("diagnostic_sufficiency", {})
        # HP requires air_trapping + mosaic, has strong support, no critical exclusions
        assert sufficiency.get("sufficient") is True

    def test_workflow_status_includes_sufficiency(self):
        """Test that workflow_status includes sufficiency flag."""
        workflow = WorkflowEngine()

        findings = {
            "honeycombing",
            "traction_bronchiectasis",
            "basal_predominance",
            "subpleural_distribution",
        }

        result = workflow.execute_workflow(findings)

        assert "diagnostic_sufficiency" in result["workflow_status"]


class TestSufficiencyEdgeCases:
    """Test edge cases in sufficiency evaluation."""

    def test_unknown_diagnosis(self):
        """Test evaluation with unknown diagnosis."""
        engine = DiagnosticSufficiencyEngine()

        findings = {"some_finding"}
        result = engine.evaluate_sufficiency(findings, "unknown_diagnosis", [])

        assert result["sufficient"] is False
        assert "No sufficiency profile" in result["reason"]

    def test_empty_findings(self):
        """Test with empty findings set."""
        engine = DiagnosticSufficiencyEngine()

        result = engine.evaluate_sufficiency(set(), "probable_uip", [])

        assert result["sufficient"] is False
        assert len(result["required_features_missing"]) > 0

    def test_negative_findings_exclude(self):
        """Test that negative findings (e.g., no_honeycombing) are handled."""
        engine = DiagnosticSufficiencyEngine()

        # NSIP doesn't require honeycombing, can explicitly have no_honeycombing
        findings = {
            "reticulation",
            "ground_glass_predominance",
            "no_honeycombing",
            "symmetric_distribution",
            "subpleural_sparing",
        }

        result = engine.evaluate_sufficiency(findings, "fibrotic_nsip", [])

        # Negative finding shouldn't prevent NSIP (NSIP doesn't require honeycombing)
        assert "honeycombing OR traction" not in result["required_features_missing"]

    def test_missing_high_value_features(self):
        """Test that missing high-value features are identified."""
        engine = DiagnosticSufficiencyEngine()

        findings = {"honeycombing"}

        missing = engine.get_missing_high_value_features("probable_uip", "fibrotic_hp", findings)

        assert "basal_predominance" in missing
        assert "subpleural_distribution" in missing

    def test_confidence_categorization(self):
        """Test confidence level categorization."""
        engine = DiagnosticSufficiencyEngine()

        # High confidence
        findings_high = {
            "honeycombing",
            "traction_bronchiectasis",
            "basal_predominance",
            "subpleural_distribution",
            "architectural_distortion",
            "reticulation",
        }
        result_high = engine.evaluate_sufficiency(findings_high, "probable_uip", [])
        assert result_high["confidence_level"] == "high"

        # Low confidence
        findings_low = {"honeycombing"}
        result_low = engine.evaluate_sufficiency(findings_low, "probable_uip", [])
        assert result_low["confidence_level"] in ["low", "moderate"]


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
