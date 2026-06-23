"""
Integration Tests - Diagnostic Evidence Scoring Engine

Verifies that differential ranking changes after each new finding.

Critical requirement: If ranking stays static, implementation fails.
"""

import pytest
from src.core.diagnostic_evidence_engine import DiagnosticEvidenceEngine
from src.core.workflow_engine import WorkflowEngine


class TestDiagnosticEvidenceEngine:
    """Test evidence scoring and ranking changes."""

    def test_basic_scoring(self):
        """Test that evidence engine calculates scores."""
        engine = DiagnosticEvidenceEngine()

        findings = {"honeycombing", "traction_bronchiectasis"}
        scores = engine.recalculate(findings)

        assert len(scores) > 0
        assert scores[0].diagnosis is not None
        assert scores[0].score > 0

    def test_score_increases_with_supporting_findings(self):
        """Test that score increases when supporting findings added."""
        engine = DiagnosticEvidenceEngine()

        # Initial: just one finding
        findings1 = {"honeycombing"}
        scores1 = engine.recalculate(findings1)
        uip_score1 = next((s.score for s in scores1 if s.diagnosis == "probable_uip"), 0)

        # Add supporting finding
        findings2 = {"honeycombing", "traction_bronchiectasis"}
        scores2 = engine.recalculate(findings2)
        uip_score2 = next((s.score for s in scores2 if s.diagnosis == "probable_uip"), 0)

        assert uip_score2 > uip_score1, "Score should increase with supporting findings"

    def test_score_decreases_with_opposing_findings(self):
        """Test that score decreases when opposing findings added."""
        engine = DiagnosticEvidenceEngine()

        # Initial: UIP-supporting findings
        findings1 = {"honeycombing", "traction_bronchiectasis"}
        scores1 = engine.recalculate(findings1)
        uip_score1 = next((s.score for s in scores1 if s.diagnosis == "probable_uip"), 0)

        # Add opposing finding
        findings2 = {"honeycombing", "traction_bronchiectasis", "air_trapping"}
        scores2 = engine.recalculate(findings2)
        uip_score2 = next((s.score for s in scores2 if s.diagnosis == "probable_uip"), 0)

        assert uip_score2 < uip_score1, "Score should decrease with opposing findings"

    def test_hp_rises_with_hp_findings(self):
        """Test that HP score increases with HP-specific findings."""
        engine = DiagnosticEvidenceEngine()

        # Initial: UIP-favoring findings
        findings1 = {"honeycombing", "traction_bronchiectasis"}
        scores1 = engine.recalculate(findings1)
        hp_score1 = next((s.score for s in scores1 if s.diagnosis == "fibrotic_hp"), 0)
        hp_rank1 = next(
            (i for i, s in enumerate(scores1) if s.diagnosis == "fibrotic_hp"), None
        )

        # Add HP-specific findings
        findings2 = {"honeycombing", "traction_bronchiectasis", "air_trapping", "mosaic_attenuation"}
        scores2 = engine.recalculate(findings2)
        hp_score2 = next((s.score for s in scores2 if s.diagnosis == "fibrotic_hp"), 0)
        hp_rank2 = next(
            (i for i, s in enumerate(scores2) if s.diagnosis == "fibrotic_hp"), None
        )

        assert hp_score2 > hp_score1, "HP score should increase with air_trapping + mosaic_attenuation"
        assert hp_rank2 < hp_rank1, "HP ranking should improve (lower index = higher rank)"

    def test_nsip_rises_with_nsip_findings(self):
        """Test that NSIP score increases with NSIP-specific findings."""
        engine = DiagnosticEvidenceEngine()

        # Initial findings
        findings1 = {"honeycombing"}
        scores1 = engine.recalculate(findings1)
        nsip_score1 = next((s.score for s in scores1 if s.diagnosis == "fibrotic_nsip"), 0)

        # Add NSIP-specific findings
        findings2 = {"honeycombing", "subpleural_sparing", "ground_glass_predominance"}
        scores2 = engine.recalculate(findings2)
        nsip_score2 = next((s.score for s in scores2 if s.diagnosis == "fibrotic_nsip"), 0)

        assert (
            nsip_score2 > nsip_score1
        ), "NSIP score should increase with subpleural_sparing + ground_glass"

    def test_opposing_findings_hurt_diagnosis(self):
        """Test that opposing findings reduce diagnosis score."""
        engine = DiagnosticEvidenceEngine()

        # UIP-supporting findings
        findings1 = {"honeycombing", "basal_predominance"}
        scores1 = engine.recalculate(findings1)
        hp_score1 = next((s.score for s in scores1 if s.diagnosis == "fibrotic_hp"), 0)

        # Add finding that opposes HP
        findings2 = {"honeycombing", "basal_predominance", "lower_lobe_predominance"}
        scores2 = engine.recalculate(findings2)
        hp_score2 = next((s.score for s in scores2 if s.diagnosis == "fibrotic_hp"), 0)

        assert hp_score2 < hp_score1, "HP score should decrease with opposing findings"


class TestWorkflowIntegration:
    """Test workflow integration with evidence engine."""

    def test_evidence_scores_in_workflow_result(self):
        """Test that workflow returns evidence scores."""
        workflow = WorkflowEngine()

        findings = {"honeycombing", "traction_bronchiectasis"}
        result = workflow.execute_workflow(findings)

        assert "evidence_scores" in result["differential"]
        assert "hypotheses" in result["differential"]["evidence_scores"]

    def test_workflow_differential_ranking_changes(self):
        """
        CRITICAL TEST: Differential ranking must change after each finding.

        Scenario:
        T1: honeycombing + traction → UIP leads
        T2: Add air_trapping + mosaic → HP rises significantly
        """
        workflow = WorkflowEngine()

        # T1: Initial findings (UIP-favoring)
        findings1 = {"honeycombing", "traction_bronchiectasis"}
        result1 = workflow.execute_workflow(findings1)
        scores1 = result1["differential"]["evidence_scores"]["hypotheses"]

        uip_rank1 = next((i for i, h in enumerate(scores1) if h["diagnosis"] == "probable_uip"), None)
        hp_rank1 = next((i for i, h in enumerate(scores1) if h["diagnosis"] == "fibrotic_hp"), None)

        # T2: Add HP-specific findings
        findings2 = {
            "honeycombing",
            "traction_bronchiectasis",
            "air_trapping",
            "mosaic_attenuation",
        }
        result2 = workflow.execute_workflow(findings2)
        scores2 = result2["differential"]["evidence_scores"]["hypotheses"]

        uip_rank2 = next((i for i, h in enumerate(scores2) if h["diagnosis"] == "probable_uip"), None)
        hp_rank2 = next((i for i, h in enumerate(scores2) if h["diagnosis"] == "fibrotic_hp"), None)

        # Verify rankings changed
        assert (
            uip_rank2 > uip_rank1
        ), "UIP should rank lower after HP findings added"
        assert (
            hp_rank2 < hp_rank1
        ), "HP should rank higher after HP findings added"

    def test_honeycombing_hurts_hp(self):
        """
        Test that honeycombing (opposing feature for HP) reduces HP score.

        Scenario:
        T1: air_trapping + mosaic → HP high
        T2: Add honeycombing (opposes HP) → HP loses weight
        """
        workflow = WorkflowEngine()

        # T1: HP-favoring findings
        findings1 = {"air_trapping", "mosaic_attenuation"}
        result1 = workflow.execute_workflow(findings1)
        scores1 = result1["differential"]["evidence_scores"]["hypotheses"]
        hp_score1 = next((h["score"] for h in scores1 if h["diagnosis"] == "fibrotic_hp"), 0)

        # T2: Add opposing finding (honeycombing opposes HP)
        findings2 = {"air_trapping", "mosaic_attenuation", "honeycombing"}
        result2 = workflow.execute_workflow(findings2)
        scores2 = result2["differential"]["evidence_scores"]["hypotheses"]
        hp_score2 = next((h["score"] for h in scores2 if h["diagnosis"] == "fibrotic_hp"), 0)

        # Verify HP score decreased
        assert hp_score2 < hp_score1, "HP score should decrease when honeycombing added (opposes HP)"

    def test_nsip_score_increases_with_subpleural_sparing(self):
        """
        Test that subpleural_sparing increases NSIP score.

        Scenario:
        T1: symmetric_distribution (weak indicator)
        T2: Add subpleural_sparing (strong NSIP indicator) → score increases
        """
        workflow = WorkflowEngine()

        # T1: Neutral/weak finding
        findings1 = {"symmetric_distribution"}
        result1 = workflow.execute_workflow(findings1)
        scores1 = result1["differential"]["evidence_scores"]["hypotheses"]
        nsip_score1 = next((h["score"] for h in scores1 if h["diagnosis"] == "fibrotic_nsip"), 0)

        # T2: Add strong NSIP-supporting finding
        findings2 = {"symmetric_distribution", "subpleural_sparing"}
        result2 = workflow.execute_workflow(findings2)
        scores2 = result2["differential"]["evidence_scores"]["hypotheses"]
        nsip_score2 = next((h["score"] for h in scores2 if h["diagnosis"] == "fibrotic_nsip"), 0)

        # Verify NSIP score increased
        assert nsip_score2 > nsip_score1, "NSIP score should increase with subpleural_sparing"


class TestDebugOutput:
    """Test debug output format."""

    def test_format_for_api(self):
        """Test that evidence engine formats properly for API."""
        engine = DiagnosticEvidenceEngine()

        findings = {"honeycombing", "air_trapping"}
        engine.recalculate(findings)

        api_format = engine.format_for_api()

        assert "hypotheses" in api_format
        assert len(api_format["hypotheses"]) > 0

        for hyp in api_format["hypotheses"]:
            assert "diagnosis" in hyp
            assert "score" in hyp
            assert "confidence" in hyp
            assert "supporting_features" in hyp
            assert "opposing_features" in hyp

    def test_supporting_features_in_api(self):
        """Test that supporting features are listed in API response."""
        engine = DiagnosticEvidenceEngine()

        findings = {"honeycombing", "traction_bronchiectasis"}
        engine.recalculate(findings)

        api_format = engine.format_for_api()
        uip = next((h for h in api_format["hypotheses"] if h["diagnosis"] == "probable_uip"), None)

        assert uip is not None
        assert "honeycombing" in uip["supporting_features"]
        assert "traction_bronchiectasis" in uip["supporting_features"]


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
