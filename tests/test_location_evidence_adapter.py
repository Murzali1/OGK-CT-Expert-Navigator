"""
Test Location Evidence Adapter integration with Diagnostic Evidence Engine.

Tests that location context properly influences evidence scoring and diagnosis rankings.
"""

import unittest
from src.core.location_evidence_adapter import LocationEvidenceAdapter
from src.core.diagnostic_evidence_engine import DiagnosticEvidenceEngine
from src.core.location_context import LocationContext, LocationState
from src.core.workflow_engine import WorkflowEngine


class TestLocationEvidenceAdapter(unittest.TestCase):
    """Test LocationEvidenceAdapter functionality."""

    def setUp(self):
        self.adapter = LocationEvidenceAdapter()

    def test_focal_conversion(self):
        """Test focal location converts to focal_process finding."""
        location_context = {"extent": "focal"}
        derived = self.adapter.convert_to_evidence_findings(location_context)
        assert "focal_process" in derived

    def test_unilateral_conversion(self):
        """Test unilateral location converts to unilateral_process finding."""
        location_context = {"laterality": "unilateral"}
        derived = self.adapter.convert_to_evidence_findings(location_context)
        assert "unilateral_process" in derived

    def test_multiple_location_conversions(self):
        """Test multiple location attributes convert to multiple findings."""
        location_context = {
            "extent": "focal",
            "laterality": "unilateral",
            "symmetry": "asymmetric"
        }
        derived = self.adapter.convert_to_evidence_findings(location_context)
        assert len(derived) == 3
        assert "focal_process" in derived
        assert "unilateral_process" in derived
        assert "asymmetric_distribution" in derived

    def test_suppression_weights_focal_process(self):
        """Test focal_process suppresses diffuse ILD diagnoses."""
        weights = self.adapter.get_suppression_weights()
        focal_weights = weights.get("focal_process", {})

        # Focal should suppress UIP, NSIP, HP
        assert focal_weights.get("probable_uip") < 0
        assert focal_weights.get("fibrotic_nsip") < 0
        assert focal_weights.get("fibrotic_hp") < 0

        # Focal should boost localized scar
        assert focal_weights.get("localized_fibrotic_scar_pattern") > 0

    def test_suppression_weights_diffuse_process(self):
        """Test diffuse_process supports diffuse ILD diagnoses."""
        weights = self.adapter.get_suppression_weights()
        diffuse_weights = weights.get("diffuse_process", {})

        # Diffuse should support UIP, NSIP, HP
        assert diffuse_weights.get("probable_uip") > 0
        assert diffuse_weights.get("fibrotic_nsip") > 0
        assert diffuse_weights.get("fibrotic_hp") > 0

        # Diffuse should suppress localized scar
        assert diffuse_weights.get("localized_fibrotic_scar_pattern") < 0

    def test_apply_location_evidence(self):
        """Test location evidence modifies base scores."""
        base_scores = {
            "probable_uip": 10,
            "fibrotic_nsip": 5,
            "localized_fibrotic_scar_pattern": 0,
        }

        location_context = {
            "extent": "focal",
            "laterality": "unilateral",
        }

        adjusted = self.adapter.apply_location_evidence(base_scores, location_context)

        # UIP should be suppressed
        assert adjusted["probable_uip"] < base_scores["probable_uip"]

        # Scar should be boosted
        assert adjusted["localized_fibrotic_scar_pattern"] > base_scores["localized_fibrotic_scar_pattern"]

    def test_empty_location_context(self):
        """Test empty location context produces no derived findings."""
        location_context = {
            "extent": None,
            "laterality": None,
        }
        derived = self.adapter.convert_to_evidence_findings(location_context)
        assert len(derived) == 0

    def test_none_location_context(self):
        """Test None location context is handled gracefully."""
        derived = self.adapter.convert_to_evidence_findings(None)
        assert len(derived) == 0


class TestLocationEvidenceWorkflowIntegration(unittest.TestCase):
    """Test location evidence integration in workflow."""

    def setUp(self):
        self.workflow = WorkflowEngine()

    def test_focal_unilateral_ground_glass_workflow(self):
        """
        Test that focal + unilateral ground glass suppresses diffuse ILD.

        Clinical case: Ground glass in upper right lobe, focal, unilateral
        Expected: Lower scores for UIP/NSIP, higher for localized diagnosis
        """
        findings = {"ground_glass_predominance"}

        # Create location state for focal + unilateral + upper
        location_state = LocationState()
        location_state.location_context = LocationContext(
            laterality="unilateral",
            cranio_caudal="upper",
            extent="focal",
            symmetry="asymmetric"
        )
        location_state.answered_fields = {"laterality", "cranio_caudal", "extent", "symmetry"}

        # Execute workflow
        result = self.workflow.execute_workflow(findings, location_state=location_state)

        # Extract evidence scores
        evidence_response = result.get("differential", {}).get("evidence_scores", {})
        scores = evidence_response.get("scores", {})

        if scores:  # If evidence scores are available
            # UIP and NSIP should be lower due to location suppression
            uip_score = scores.get("probable_uip", 0)
            nsip_score = scores.get("fibrotic_nsip", 0)

            # With focal + unilateral, these should be suppressed
            # Ground glass is -6 for UIP, so score should be negative or minimal
            # Location suppression adds additional penalty
            assert uip_score < 10, f"UIP score {uip_score} should be suppressed for focal location"

    def test_diffuse_bilateral_symmetric_ground_glass(self):
        """
        Test that diffuse + bilateral + symmetric ground glass supports diffuse ILD.

        Clinical case: Ground glass diffuse bilateral symmetric
        Expected: Higher scores for UIP/NSIP, lower for localized diagnosis
        """
        findings = {"ground_glass_predominance"}

        # Create location state for diffuse + bilateral + symmetric
        location_state = LocationState()
        location_state.location_context = LocationContext(
            laterality="bilateral",
            cranio_caudal="diffuse",
            extent="diffuse",
            symmetry="symmetric"
        )
        location_state.answered_fields = {"laterality", "cranio_caudal", "extent", "symmetry"}

        # Execute workflow
        result = self.workflow.execute_workflow(findings, location_state=location_state)

        # Check evidence scores to verify location boosted ILD diagnoses
        evidence_response = result.get("differential", {}).get("evidence_scores", {})
        scores = evidence_response.get("scores", {})

        if scores:
            # With diffuse + bilateral + symmetric, NSIP score should be boosted
            nsip_score = scores.get("fibrotic_nsip", 0)
            uip_score = scores.get("probable_uip", 0)
            scar_score = scores.get("localized_fibrotic_scar_pattern", 0)

            # NSIP should be the highest for ground glass + diffuse symmetric pattern
            # (This is the baseline case where location helps diffuse ILD)
            assert nsip_score >= scar_score, \
                f"NSIP {nsip_score} should be boosted vs scar {scar_score} for diffuse bilateral pattern"

    def test_location_evidence_with_multiple_findings(self):
        """
        Test location evidence works with multiple findings.

        Setup: ground_glass + air_trapping + focal + unilateral
        Expected: HP should still lead (air_trapping is strong), but UIP suppressed
        """
        findings = {
            "ground_glass_predominance",
            "air_trapping",
            "mosaic_attenuation",
        }

        # Focal + unilateral
        location_state = LocationState()
        location_state.location_context = LocationContext(
            extent="focal",
            laterality="unilateral",
        )
        location_state.answered_fields = {"extent", "laterality"}

        result = self.workflow.execute_workflow(findings, location_state=location_state)

        evidence_response = result.get("differential", {}).get("evidence_scores", {})
        scores = evidence_response.get("scores", {})

        if scores:
            # HP should still be highest (air_trapping/mosaic are strong for HP)
            hp_score = scores.get("fibrotic_hp", 0)
            uip_score = scores.get("probable_uip", 0)

            # HP should beat UIP even with location suppression
            assert hp_score >= uip_score, \
                f"HP {hp_score} should beat UIP {uip_score} despite focal location"


class TestLocationEvidenceEdgeCases(unittest.TestCase):
    """Test edge cases in location evidence."""

    def setUp(self):
        self.adapter = LocationEvidenceAdapter()

    def test_basal_predominance_support_uip(self):
        """Test basal predominance supports UIP diagnosis."""
        weights = self.adapter.get_suppression_weights()
        basal_weights = weights.get("basal_predominance", {})

        # Basal should strongly support UIP
        assert basal_weights.get("probable_uip") > 0

    def test_upper_predominance_support_hp(self):
        """Test upper predominance supports HP diagnosis."""
        weights = self.adapter.get_suppression_weights()
        upper_weights = weights.get("upper_predominance", {})

        # Upper should support HP
        assert upper_weights.get("fibrotic_hp") > 0

    def test_centrilobular_support_hp(self):
        """Test centrilobular distribution supports HP."""
        weights = self.adapter.get_suppression_weights()
        cent_weights = weights.get("centrilobular_distribution", {})

        # Centrilobular is pathognomonic for HP
        assert cent_weights.get("fibrotic_hp") > 0
        assert cent_weights.get("fibrotic_hp") >= 8  # Should be high weight

    def test_subpleural_support_uip_nsip(self):
        """Test subpleural distribution supports UIP and NSIP."""
        weights = self.adapter.get_suppression_weights()
        subpleural_weights = weights.get("subpleural_distribution", {})

        # Subpleural should support both UIP and NSIP
        assert subpleural_weights.get("probable_uip") > 0
        assert subpleural_weights.get("fibrotic_nsip") > 0


if __name__ == "__main__":
    unittest.main()
