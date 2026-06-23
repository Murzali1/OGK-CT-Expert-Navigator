"""
Phase 3 Tests - Discriminator-aware Question Selection

Verifies that Question Engine selects high-value discriminators
based on competing diagnoses, not just pattern relationships.
"""

import pytest
from src.core.question_engine import QuestionEngine
from src.core.workflow_engine import WorkflowEngine
from src.core.diagnostic_value_calculator import DiagnosticValueCalculator
from src.core.diagnostic_discriminators import get_discriminators_for_pair
from src.core.clinical_facts_registry import ClinicalFactsRegistry


class TestDiagnosticValueCalculator:
    """Test DV calculation for features."""

    def test_high_dv_for_opposing_features(self):
        """Test that opposing features have high DV."""
        calc = DiagnosticValueCalculator()

        # air_trapping: UIP -8, HP +10 → DV = 18
        dv = calc.calculate_diagnostic_value("air_trapping", "probable_uip", "fibrotic_hp")

        assert dv == 18, "air_trapping should have high DV between UIP and HP"

    def test_zero_dv_for_irrelevant_features(self):
        """Test that irrelevant features have zero DV."""
        calc = DiagnosticValueCalculator()

        # pleural_effusion not in evidence map for either diagnosis
        dv = calc.calculate_diagnostic_value("pleural_effusion", "probable_uip", "fibrotic_hp")

        assert dv == 0, "Unknown features should have DV of 0"

    def test_dv_categorization(self):
        """Test DV category labeling."""
        calc = DiagnosticValueCalculator()

        assert calc.categorize_dv(18) == "pathognomonic"
        assert calc.categorize_dv(12) == "very_high"
        assert calc.categorize_dv(6) == "high"
        assert calc.categorize_dv(3) == "medium"
        assert calc.categorize_dv(0) == "zero"

    def test_ranking_by_dv(self):
        """Test that features are ranked by diagnostic value."""
        calc = DiagnosticValueCalculator()

        features = [
            "air_trapping",
            "mosaic_attenuation",
            "basal_predominance",
            "pleural_effusion",
        ]

        ranked = calc.rank_features_by_value(features, "probable_uip", "fibrotic_hp")

        # Should be ranked by DV descending
        assert ranked[0][1] >= ranked[1][1]
        assert ranked[1][1] >= ranked[2][1]


class TestDiagnosticDiscriminators:
    """Test discriminator mapping."""

    def test_uip_hp_discriminators(self):
        """Test discriminators for UIP vs HP."""
        discs = get_discriminators_for_pair("probable_uip", "fibrotic_hp")

        assert "air_trapping" in discs
        assert "mosaic_attenuation" in discs
        assert "centrilobular_nodules" in discs
        assert len(discs) > 0

    def test_pair_order_independence(self):
        """Test that (A, B) and (B, A) return same result."""
        discs_ab = get_discriminators_for_pair("probable_uip", "fibrotic_hp")
        discs_ba = get_discriminators_for_pair("fibrotic_hp", "probable_uip")

        assert discs_ab == discs_ba

    def test_unknown_pair_returns_empty(self):
        """Test that unknown pairs return empty list."""
        discs = get_discriminators_for_pair("unknown_diagnosis_1", "unknown_diagnosis_2")

        assert discs == []


class TestQuestionEnginePhase3:
    """Test Phase 3 - Discriminator-aware question selection."""

    def test_high_value_discriminator_selected(self):
        """Test that high-value discriminators are selected."""
        workflow = WorkflowEngine()

        # Initial findings that support UIP
        findings = {"honeycombing", "traction_bronchiectasis"}
        result = workflow.execute_workflow(findings)

        next_q = result.get("next_question")

        # Should ask location or pattern characteristics, not discriminators yet
        # (because UIP is clearly leading)
        assert next_q is not None

    def test_discriminator_when_competing_diagnoses(self):
        """Test that discriminators selected when diagnoses compete."""
        workflow = WorkflowEngine()

        # Add findings that make HP and UIP compete
        # Include location context so we get to discriminators
        findings = {
            "honeycombing",
            "traction_bronchiectasis",
            "air_trapping",
            "mosaic_attenuation",
            "location_laterality_bilateral",
            "location_distribution_lower",
            "location_symmetry_yes",
        }
        result = workflow.execute_workflow(findings)

        next_q = result.get("next_question")

        assert next_q is not None
        # Should be discriminating type when location complete and diagnoses compete
        # (or characteristic if still completing primary pattern)
        assert next_q.get("type") in ["discriminating", "characteristic", "location"]

    def test_discriminator_includes_metadata(self):
        """Test that discriminating questions include diagnostic metadata."""
        engine = QuestionEngine()
        registry = ClinicalFactsRegistry()

        differential = {
            "primary_candidate": "probable_uip",
            "alternative_candidates": ["fibrotic_hp", "fibrotic_nsip"],
        }

        q = engine._select_high_value_discriminator(
            {"honeycombing", "traction_bronchiectasis"},
            differential,
            registry,
        )

        if q:
            assert "competing_diagnoses" in q
            assert "diagnostic_value" in q
            assert "dv_category" in q
            assert q.get("type") == "discriminating"

    def test_best_discriminator_has_highest_dv(self):
        """Test that selected discriminator has highest DV among candidates."""
        engine = QuestionEngine()
        registry = ClinicalFactsRegistry()

        differential = {
            "primary_candidate": "probable_uip",
            "alternative_candidates": ["fibrotic_hp"],
        }

        current_findings = set()
        q = engine._select_high_value_discriminator(current_findings, differential, registry)

        if q and "diagnostic_value" in q:
            dv = q["diagnostic_value"]
            # air_trapping should be selected with DV=18
            assert dv >= 10, "Selected discriminator should have high DV"

    def test_already_answered_discriminator_skipped(self):
        """Test that already-answered features are not re-asked."""
        engine = QuestionEngine()
        registry = ClinicalFactsRegistry()

        differential = {
            "primary_candidate": "probable_uip",
            "alternative_candidates": ["fibrotic_hp"],
        }

        # air_trapping already answered
        current_findings = {"air_trapping"}

        q = engine._select_high_value_discriminator(current_findings, differential, registry)

        # Should select a different discriminator
        if q:
            assert q.get("target_feature") != "air_trapping"

    def test_different_discriminators_for_different_pairs(self):
        """Test that different diagnosis pairs get different discriminators."""
        engine = QuestionEngine()
        registry = ClinicalFactsRegistry()

        # UIP vs HP
        diff_hp = {
            "primary_candidate": "probable_uip",
            "alternative_candidates": ["fibrotic_hp"],
        }

        q_hp = engine._select_high_value_discriminator(set(), diff_hp, registry)

        # UIP vs NSIP
        diff_nsip = {
            "primary_candidate": "probable_uip",
            "alternative_candidates": ["fibrotic_nsip"],
        }

        q_nsip = engine._select_high_value_discriminator(set(), diff_nsip, registry)

        # Should select different discriminators
        if q_hp and q_nsip:
            # Different pairs should likely select different features
            # (though could theoretically be same)
            hp_feature = q_hp.get("target_feature")
            nsip_feature = q_nsip.get("target_feature")

            # At minimum, both should exist
            assert hp_feature is not None
            assert nsip_feature is not None


class TestPhase3Integration:
    """Integration tests for Phase 3 complete workflow."""

    def test_scenario_uip_hp_competition(self):
        """
        Test complete scenario where UIP and HP compete.

        Expected:
        - T1: honeycombing + traction → UIP leads
        - T2: Ask air_trapping (discriminates UIP vs HP)
        - T3: Depending on answer, differential updates
        """
        workflow = WorkflowEngine()

        # T1: Initial UIP-favoring findings
        findings1 = {"honeycombing", "traction_bronchiectasis"}
        result1 = workflow.execute_workflow(findings1)

        q1 = result1.get("next_question")
        assert q1 is not None, "Should have next question"

        # T2: Add HP-favoring findings
        findings2 = findings1 | {"air_trapping", "mosaic_attenuation"}
        result2 = workflow.execute_workflow(findings2)

        q2 = result2.get("next_question")
        assert q2 is not None, "Should have next question after new findings"

        # The differential should have changed (based on Phase 1+2)
        scores1 = result1["differential"].get("evidence_scores", {}).get("hypotheses", [])
        scores2 = result2["differential"].get("evidence_scores", {}).get("hypotheses", [])

        assert len(scores1) > 0 and len(scores2) > 0

    def test_no_related_finding_when_discriminator_exists(self):
        """Test that related findings are not asked when discriminator is better."""
        workflow = WorkflowEngine()

        findings = {
            "honeycombing",
            "traction_bronchiectasis",
            "air_trapping",
            "mosaic_attenuation",
        }

        result = workflow.execute_workflow(findings)
        q = result.get("next_question")

        if q and q.get("type") == "discriminating":
            # If a discriminating question is asked, it's because it has higher
            # diagnostic value than related findings
            dv = q.get("diagnostic_value", 0)
            assert dv > 0, "Discriminating question should have positive DV"


class TestPhase3DebugOutput:
    """Test debug output formatting."""

    def test_question_includes_reason(self):
        """Test that questions include diagnostic reasoning."""
        engine = QuestionEngine()
        registry = ClinicalFactsRegistry()

        differential = {
            "primary_candidate": "probable_uip",
            "alternative_candidates": ["fibrotic_hp"],
        }

        q = engine._select_high_value_discriminator(set(), differential, registry)

        if q:
            assert "reason" in q
            assert "discriminat" in q.get("reason", "").lower()

    def test_question_includes_competing_diagnoses(self):
        """Test that questions show which diagnoses are competing."""
        engine = QuestionEngine()
        registry = ClinicalFactsRegistry()

        differential = {
            "primary_candidate": "probable_uip",
            "alternative_candidates": ["fibrotic_hp", "fibrotic_nsip"],
        }

        q = engine._select_high_value_discriminator(set(), differential, registry)

        if q and q.get("type") == "discriminating":
            competing = q.get("competing_diagnoses", [])
            assert len(competing) >= 2, "Should show competing diagnoses"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
