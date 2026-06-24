"""Tests for per-finding diagnostic sufficiency evaluation."""

import pytest
from src.core.diagnostic_sufficiency_engine import DiagnosticSufficiencyEngine


class TestPerFindingSufficiency:
    """Test per-finding sufficiency evaluation (not global)."""

    def test_simple_pattern_sufficient(self):
        """Simple pattern (pleural effusion) sufficient when pattern confirmed."""
        engine = DiagnosticSufficiencyEngine()

        result = engine.evaluate_per_finding_sufficiency(
            finding_id="finding_001",
            pattern="pleural_effusion",
            local_findings={"pleural_effusion"},
        )

        assert result["sufficient"] is True
        assert result["confidence_level"] == "high"
        assert result["pattern"] == "pleural_effusion"
        assert "pleural_effusion" in result["required_features_met"]

    def test_simple_pattern_insufficient_if_missing(self):
        """Simple pattern insufficient if not in findings."""
        engine = DiagnosticSufficiencyEngine()

        result = engine.evaluate_per_finding_sufficiency(
            finding_id="finding_001",
            pattern="pneumothorax",
            local_findings={"pleural_effusion"},
        )

        assert result["sufficient"] is False
        assert result["confidence_level"] == "low"

    def test_intermediate_pattern_needs_characteristics(self):
        """Intermediate pattern (cavity) needs at least 1 characteristic."""
        engine = DiagnosticSufficiencyEngine()

        # Just cavity alone - should be sufficient
        result = engine.evaluate_per_finding_sufficiency(
            finding_id="finding_002",
            pattern="cavity",
            local_findings={"cavity"},
        )

        assert result["sufficient"] is True
        assert result["confidence_level"] in ["high", "moderate"]

        # Cavity with wall_thickness - more confident
        result2 = engine.evaluate_per_finding_sufficiency(
            finding_id="finding_003",
            pattern="cavity",
            local_findings={"cavity", "wall_thickness"},
        )

        assert result2["sufficient"] is True
        assert result2["confidence_score"] >= result["confidence_score"]

    def test_complex_pattern_focal_honeycombing(self):
        """Complex pattern: focal honeycombing insufficient without distribution details."""
        engine = DiagnosticSufficiencyEngine()

        # Focal honeycombing alone - insufficient
        result = engine.evaluate_per_finding_sufficiency(
            finding_id="finding_004",
            pattern="honeycombing",
            local_findings={"honeycombing", "focal_process"},
        )

        assert result["sufficient"] is False
        assert "focal" in result["reason"] or "characterization" in result["reason"]

    def test_complex_pattern_honeycombing_with_distribution(self):
        """Honeycombing with bilateral + symmetric + basal + subpleural = sufficient."""
        engine = DiagnosticSufficiencyEngine()

        # Well-characterized honeycombing
        result = engine.evaluate_per_finding_sufficiency(
            finding_id="finding_005",
            pattern="honeycombing",
            local_findings={
                "honeycombing",
                "bilateral_distribution",
                "symmetric_distribution",
                "basal_predominance",
                "subpleural_distribution",
            },
        )

        assert result["sufficient"] is True
        assert result["confidence_level"] in ["high", "moderate"]

    def test_complex_pattern_reticulation_needs_characterization(self):
        """Reticulation needs at least 2 key characteristics to be sufficient."""
        engine = DiagnosticSufficiencyEngine()

        # Reticulation alone - insufficient (0 key characteristics)
        result1 = engine.evaluate_per_finding_sufficiency(
            finding_id="finding_006",
            pattern="reticulation",
            local_findings={"reticulation"},
        )

        assert result1["sufficient"] is False

        # Reticulation + 2 characteristics - sufficient for single finding
        result2 = engine.evaluate_per_finding_sufficiency(
            finding_id="finding_007",
            pattern="reticulation",
            local_findings={
                "reticulation",
                "symmetric_distribution",
                "lower_lobe_predominance",
            },
        )

        assert result2["sufficient"] is True

        # Reticulation + 3+ characteristics - more confident
        result3 = engine.evaluate_per_finding_sufficiency(
            finding_id="finding_008",
            pattern="reticulation",
            local_findings={
                "reticulation",
                "symmetric_distribution",
                "lower_lobe_predominance",
                "subpleural_sparing",
            },
        )

        assert result3["sufficient"] is True
        assert result3["confidence_score"] >= result2["confidence_score"]

    def test_complex_pattern_mosaic_attenuation(self):
        """Mosaic attenuation needs adequate characterization."""
        engine = DiagnosticSufficiencyEngine()

        # Mosaic attenuation with key features
        result = engine.evaluate_per_finding_sufficiency(
            finding_id="finding_009",
            pattern="mosaic_attenuation",
            local_findings={
                "mosaic_attenuation",
                "air_trapping",
                "upper_mid_predominance",
                "subpleural_sparing",
            },
        )

        assert result["sufficient"] is True

    def test_architectural_distortion_complex(self):
        """Architectural distortion needs multiple characteristics."""
        engine = DiagnosticSufficiencyEngine()

        # Well-characterized
        result = engine.evaluate_per_finding_sufficiency(
            finding_id="finding_010",
            pattern="architectural_distortion",
            local_findings={
                "architectural_distortion",
                "traction_bronchiectasis",
                "reticulation",
                "lower_lobe_predominance",
                "basal_predominance",
            },
        )

        assert result["sufficient"] is True
        assert result["confidence_level"] in ["high", "moderate"]

    def test_confidence_score_increases_with_characteristics(self):
        """More characteristics increase confidence score."""
        engine = DiagnosticSufficiencyEngine()

        # Few characteristics
        result1 = engine.evaluate_per_finding_sufficiency(
            finding_id="f1",
            pattern="cavity",
            local_findings={"cavity"},
        )

        # Many characteristics
        result2 = engine.evaluate_per_finding_sufficiency(
            finding_id="f2",
            pattern="cavity",
            local_findings={"cavity", "wall_thickness", "air_bronchogram", "halo_sign"},
        )

        # Both sufficient, but result2 should have higher confidence
        if result1["sufficient"] and result2["sufficient"]:
            assert result2["confidence_score"] > result1["confidence_score"]

    def test_unknown_pattern_returns_insufficient(self):
        """Unknown patterns return insufficient."""
        engine = DiagnosticSufficiencyEngine()

        result = engine.evaluate_per_finding_sufficiency(
            finding_id="finding_011",
            pattern="unknown_pattern_xyz",
            local_findings={"some_finding"},
        )

        assert result["sufficient"] is False

    def test_result_includes_finding_metadata(self):
        """Result includes finding_id and pattern metadata."""
        engine = DiagnosticSufficiencyEngine()

        result = engine.evaluate_per_finding_sufficiency(
            finding_id="test_finding_42",
            pattern="pleural_effusion",
            local_findings={"pleural_effusion"},
        )

        assert result["finding_id"] == "test_finding_42"
        assert result["pattern"] == "pleural_effusion"

    def test_ground_glass_intermediate_pattern(self):
        """Ground glass (intermediate) needs pattern + characteristics."""
        engine = DiagnosticSufficiencyEngine()

        # Just ground glass
        result1 = engine.evaluate_per_finding_sufficiency(
            finding_id="f1",
            pattern="ground_glass",
            local_findings={"ground_glass"},
        )

        assert result1["sufficient"] is True

        # Ground glass with characteristics
        result2 = engine.evaluate_per_finding_sufficiency(
            finding_id="f2",
            pattern="ground_glass",
            local_findings={
                "ground_glass",
                "consolidation",
                "air_bronchogram",
                "subpleural_sparing",
            },
        )

        assert result2["sufficient"] is True
        assert result2["confidence_score"] > result1["confidence_score"]


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
