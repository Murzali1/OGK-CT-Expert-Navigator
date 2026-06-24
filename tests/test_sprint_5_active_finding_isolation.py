"""SPRINT 5 Tests - Active Finding Question Isolation

Verify that questions are only selected from the active finding,
preventing cross-track contamination.
"""

import pytest
from src.core.workflow_engine import WorkflowEngine


class TestActiveFoundingIsolation:
    """Test per-finding question isolation."""

    def test_extract_active_finding_findings_single_answer(self):
        """Extract findings from only the active finding."""
        engine = WorkflowEngine()

        # Create two structured findings with different answers
        class MockStructuredFinding:
            def __init__(self, finding_id, pattern, characteristics):
                self.id = finding_id
                self.pattern = pattern
                self.characteristics = characteristics

        findings = [
            MockStructuredFinding(
                "finding_1",
                "honeycombing",
                {"traction_bronchiectasis": {"status": "present"}}
            ),
            MockStructuredFinding(
                "finding_2",
                "ground_glass",
                {"consolidation": {"status": "present"}}
            )
        ]

        # Extract findings for finding_2 (ground_glass)
        local_findings = engine._extract_active_finding_findings(findings, "finding_2")

        # Should only contain ground_glass and consolidation
        assert "ground_glass" in local_findings
        assert "consolidation" in local_findings

        # Should NOT contain findings from honeycombing track
        assert "traction_bronchiectasis" not in local_findings
        assert "honeycombing" not in local_findings

    def test_active_finding_with_absent_characteristics(self):
        """Handle absent (negative) characteristics in active finding."""
        engine = WorkflowEngine()

        class MockStructuredFinding:
            def __init__(self, finding_id, pattern, characteristics):
                self.id = finding_id
                self.pattern = pattern
                self.characteristics = characteristics

        findings = [
            MockStructuredFinding(
                "finding_1",
                "ground_glass",
                {
                    "consolidation": {"status": "present"},
                    "cavity": {"status": "absent"}
                }
            )
        ]

        local_findings = engine._extract_active_finding_findings(findings, "finding_1")

        # Should contain positive and negative findings
        assert "ground_glass" in local_findings
        assert "consolidation" in local_findings
        assert "no_cavity" in local_findings

    def test_active_finding_not_found(self):
        """Return empty set if active finding ID not found."""
        engine = WorkflowEngine()

        class MockStructuredFinding:
            def __init__(self, finding_id, pattern, characteristics):
                self.id = finding_id
                self.pattern = pattern
                self.characteristics = characteristics

        findings = [
            MockStructuredFinding("finding_1", "honeycombing", {})
        ]

        # Try to extract findings for non-existent finding
        local_findings = engine._extract_active_finding_findings(findings, "nonexistent")

        assert len(local_findings) == 0

    def test_multiple_findings_isolation(self):
        """Verify findings from different active findings are isolated."""
        engine = WorkflowEngine()

        class MockStructuredFinding:
            def __init__(self, finding_id, pattern, characteristics):
                self.id = finding_id
                self.pattern = pattern
                self.characteristics = characteristics

        findings = [
            MockStructuredFinding(
                "uip_bilateral",
                "honeycombing",
                {
                    "traction_bronchiectasis": {"status": "present"},
                    "reticulation": {"status": "present"},
                    "bilateral_distribution": {"status": "present"}
                }
            ),
            MockStructuredFinding(
                "ggo_central",
                "ground_glass",
                {
                    "consolidation": {"status": "present"},
                    "air_bronchogram": {"status": "present"}
                }
            ),
            MockStructuredFinding(
                "hp_upper",
                "air_trapping",
                {
                    "mosaic_attenuation": {"status": "present"},
                    "centrilobular_nodules": {"status": "present"}
                }
            )
        ]

        # Extract for UIP finding
        uip_findings = engine._extract_active_finding_findings(findings, "uip_bilateral")
        assert "honeycombing" in uip_findings
        assert "traction_bronchiectasis" in uip_findings
        assert "consolidation" not in uip_findings  # From GGO track
        assert "mosaic_attenuation" not in uip_findings  # From HP track

        # Extract for GGO finding
        ggo_findings = engine._extract_active_finding_findings(findings, "ggo_central")
        assert "ground_glass" in ggo_findings
        assert "consolidation" in ggo_findings
        assert "air_bronchogram" in ggo_findings
        assert "traction_bronchiectasis" not in ggo_findings  # From UIP track

        # Extract for HP finding
        hp_findings = engine._extract_active_finding_findings(findings, "hp_upper")
        assert "air_trapping" in hp_findings
        assert "mosaic_attenuation" in hp_findings
        assert "centrilobular_nodules" in hp_findings
        assert "consolidation" not in hp_findings  # From GGO track

    def test_empty_characteristics(self):
        """Handle finding with no characteristics yet."""
        engine = WorkflowEngine()

        class MockStructuredFinding:
            def __init__(self, finding_id, pattern, characteristics):
                self.id = finding_id
                self.pattern = pattern
                self.characteristics = characteristics

        findings = [
            MockStructuredFinding("finding_1", "honeycombing", None)
        ]

        local_findings = engine._extract_active_finding_findings(findings, "finding_1")

        # Should only contain the pattern
        assert "honeycombing" in local_findings
        assert len(local_findings) == 1

    def test_uncertain_characteristics(self):
        """Handle uncertain characteristic answers."""
        engine = WorkflowEngine()

        class MockStructuredFinding:
            def __init__(self, finding_id, pattern, characteristics):
                self.id = finding_id
                self.pattern = pattern
                self.characteristics = characteristics

        findings = [
            MockStructuredFinding(
                "finding_1",
                "ground_glass",
                {
                    "consolidation": {"status": "present"},
                    "air_bronchogram": {"status": "uncertain"}
                }
            )
        ]

        local_findings = engine._extract_active_finding_findings(findings, "finding_1")

        assert "ground_glass" in local_findings
        assert "consolidation" in local_findings
        assert "uncertain_air_bronchogram" in local_findings

    def test_no_active_finding_id(self):
        """Return empty set if no active_finding_id provided."""
        engine = WorkflowEngine()

        class MockStructuredFinding:
            def __init__(self, finding_id, pattern, characteristics):
                self.id = finding_id
                self.pattern = pattern
                self.characteristics = characteristics

        findings = [
            MockStructuredFinding("finding_1", "honeycombing", {})
        ]

        local_findings = engine._extract_active_finding_findings(findings, None)

        assert len(local_findings) == 0


class TestClinicalRules:
    """Test that clinical rules are preserved with per-finding isolation."""

    def test_ggo_active_finding_characteristics(self):
        """GGO findings should only include GGO-appropriate characteristics."""
        # This would be verified in integration test with actual QuestionEngine
        # For now, just verify the data structure
        engine = WorkflowEngine()

        class MockStructuredFinding:
            def __init__(self, finding_id, pattern, characteristics):
                self.id = finding_id
                self.pattern = pattern
                self.characteristics = characteristics

        ggo_finding = MockStructuredFinding(
            "ggo_1",
            "ground_glass",
            {
                "consolidation": {"status": "present"},
                "air_bronchogram": {"status": "present"},
                "nodule": {"status": "absent"},
                "cavity": {"status": "absent"}
            }
        )

        findings = [ggo_finding]
        local_findings = engine._extract_active_finding_findings(findings, "ggo_1")

        # Appropriate for GGO
        assert "consolidation" in local_findings
        assert "air_bronchogram" in local_findings

        # Negative answers recorded
        assert "no_nodule" in local_findings
        assert "no_cavity" in local_findings

        # Should NOT contain fibrosis markers
        assert "traction_bronchiectasis" not in local_findings
        assert "reticulation" not in local_findings


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
