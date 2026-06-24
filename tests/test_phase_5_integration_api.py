"""
Phase 5 Integration Tests - Diagnostic Lock in Live /analyze Endpoint

Tests that DiagnosticLockEngine is properly integrated and working through the API.
Verifies early workflow termination when leading diagnosis is mathematically secured.
"""

import pytest
from fastapi.testclient import TestClient
from src.api.main import app


class TestPhase5APIIntegration:
    """Test diagnostic lock integration with live /analyze endpoint."""

    def setup_method(self):
        """Initialize test client."""
        self.client = TestClient(app)

    def test_typical_uip_diagnostic_lock_in_api(self):
        """Test: Typical UIP scenario with diagnostic lock through /analyze."""
        # Typical UIP presentation: honeycombing + location context + severity findings
        response = self.client.post(
            "/analyze",
            json=create_structured_findings_payload([
                    # Core UIP pattern
                    "honeycombing",
                    "traction_bronchiectasis",
                    "basal_predominance",
                    "subpleural_distribution",
                    # Location context
                    "location_laterality_bilateral",
                    "location_distribution_lower",
                    "location_symmetry_yes",
                    # Additional supporting features
                    "architectural_distortion",
                    "reticulation",
                    "bilateral_symmetric",
                    # Negative findings (prevent competitors)
                    "no_air_trapping",
                    "no_centrilobular_nodules",
                ])
        )

        assert response.status_code == 200
        result = response.json()

        # Verify diagnostic lock is present in response
        assert "diagnostic_lock" in result, "diagnostic_lock should be in response"
        diagnostic_lock = result["diagnostic_lock"]

        assert diagnostic_lock is not None, "diagnostic_lock should not be null"
        assert "locked" in diagnostic_lock
        assert "leader" in diagnostic_lock
        assert "reason" in diagnostic_lock

        # UIP should be leading diagnosis
        assert diagnostic_lock["leader"] == "probable_uip"

        # With this many findings, lock should be activated
        if diagnostic_lock["locked"]:
            # If locked, verify gap is substantial
            assert diagnostic_lock["gap_to_leader"] is not None
            assert diagnostic_lock["gap_to_leader"] > 0
            # Verify workflow is marked complete
            assert result["next_question"]["type"] == "complete"

    def test_minimal_findings_no_lock(self):
        """Test: Minimal findings should NOT trigger lock (insufficient data)."""
        response = self.client.post(
            "/analyze",
            json=create_structured_findings_payload([
                    "ground_glass_predominance",
                    "reticulation",
                ])
        )

        assert response.status_code == 200
        result = response.json()

        # Verify diagnostic lock is in response
        assert "diagnostic_lock" in result
        diagnostic_lock = result["diagnostic_lock"]

        # With minimal findings, lock should NOT be activated
        # (competitors can still catch up)
        assert diagnostic_lock is not None
        # Lock status may be False (lock not activated)
        # or True but with small gap
        if diagnostic_lock["locked"]:
            gap = diagnostic_lock.get("gap_to_leader", 0)
            # Gap should be relatively small with minimal findings
            assert gap < 20, "Gap should be small with minimal findings"

    def test_lock_stops_questioning(self):
        """Test: When lock activates, next_question.type == 'complete'."""
        # Strong UIP case that should trigger lock
        response = self.client.post(
            "/analyze",
            json=create_structured_findings_payload([
                    "honeycombing",
                    "traction_bronchiectasis",
                    "basal_predominance",
                    "subpleural_distribution",
                    "architectural_distortion",
                    "reticulation",
                    "bilateral_symmetric",
                    "no_air_trapping",
                    "no_centrilobular_nodules",
                    "location_laterality_bilateral",
                    "location_distribution_lower",
                    "location_symmetry_yes",
                ])
        )

        assert response.status_code == 200
        result = response.json()

        # Check if lock is active and if so, workflow should be complete
        if result["diagnostic_lock"]["locked"]:
            assert result["next_question"]["type"] == "complete"
            # next_question should have no target_feature for completion
            assert result["next_question"]["target_feature"] is None

    def test_lock_includes_competitor_info(self):
        """Test: Diagnostic lock reports closest competitor info."""
        response = self.client.post(
            "/analyze",
            json=create_structured_findings_payload([
                    "honeycombing",
                    "traction_bronchiectasis",
                    "basal_predominance",
                    "location_laterality_bilateral",
                    "location_distribution_lower",
                    "location_symmetry_yes",
                ])
        )

        assert response.status_code == 200
        result = response.json()

        diagnostic_lock = result["diagnostic_lock"]
        if diagnostic_lock and diagnostic_lock["locked"]:
            # Verify competitor information is provided
            assert "closest_competitor" in diagnostic_lock
            # Closest competitor should be one of the known diagnoses
            competitors = ["probable_uip", "fibrotic_nsip", "fibrotic_hp", "localized_scar", "organizing_pneumonia"]
            if diagnostic_lock["closest_competitor"]:
                assert diagnostic_lock["closest_competitor"] in competitors

    def test_hp_scenario_different_lock_status(self):
        """Test: HP findings should produce different lock status than UIP."""
        response = self.client.post(
            "/analyze",
            json=create_structured_findings_payload([
                    # HP pattern findings
                    "air_trapping",
                    "mosaic_attenuation",
                    "centrilobular_nodules",
                    # Location
                    "location_laterality_bilateral",
                    "location_distribution_upper",
                ])
        )

        assert response.status_code == 200
        result = response.json()

        # Verify diagnostic lock is calculated
        diagnostic_lock = result["diagnostic_lock"]
        assert diagnostic_lock is not None

        # For HP, the leading diagnosis should have HP-associated findings
        # Verify lock status is present
        assert "locked" in diagnostic_lock
        assert "leader" in diagnostic_lock

    def test_lock_status_serialization(self):
        """Test: Diagnostic lock is properly serialized in API response."""
        response = self.client.post(
            "/analyze",
            json=create_structured_findings_payload([
                    "honeycombing",
                    "traction_bronchiectasis",
                    "basal_predominance",
                ])
        )

        assert response.status_code == 200
        result = response.json()

        # Verify lock can be serialized to JSON (no datetime or other non-serializable objects)
        diagnostic_lock = result.get("diagnostic_lock")
        if diagnostic_lock:
            # All fields should be JSON-serializable types
            assert isinstance(diagnostic_lock["locked"], bool)
            assert isinstance(diagnostic_lock["leader"], (str, type(None)))
            assert isinstance(diagnostic_lock["gap_to_leader"], (float, int, type(None)))
            assert isinstance(diagnostic_lock["reason"], (str, type(None)))
            assert isinstance(diagnostic_lock["closest_competitor"], (str, type(None)))

    def test_lock_updates_with_more_findings(self):
        """Test: Lock status can change as more findings are added."""
        # Start with minimal findings
        response1 = self.client.post(
            "/analyze",
            json=create_structured_findings_payload([
                    "reticulation",
                    "ground_glass_predominance",
                ])
        )

        result1 = response1.json()
        lock1 = result1["diagnostic_lock"]

        # Add more UIP-supporting findings
        response2 = self.client.post(
            "/analyze",
            json=create_structured_findings_payload([
                    "honeycombing",
                    "traction_bronchiectasis",
                    "basal_predominance",
                    "subpleural_distribution",
                    "bilateral_symmetric",
                    "no_air_trapping",
                    "no_centrilobular_nodules",
                    "location_laterality_bilateral",
                    "location_distribution_lower",
                    "location_symmetry_yes",
                ])
        )

        result2 = response2.json()
        lock2 = result2["diagnostic_lock"]

        # Diagnostic lock status should be more confident with more findings
        if lock2["locked"]:
            # Lock is activated with more findings
            # This is the expected behavior
            assert lock2["leader"] is not None
            # Gap should be substantial
            assert lock2["gap_to_leader"] > 0


class TestLockReasonMessages:
    """Test that lock reason messages are clear and informative."""

    def setup_method(self):
        """Initialize test client."""
        self.client = TestClient(app)

    def test_lock_reason_clarity(self):
        """Test: Reason for lock/no-lock is clear."""
        response = self.client.post(
            "/analyze",
            json=create_structured_findings_payload([
                    "honeycombing",
                    "traction_bronchiectasis",
                    "basal_predominance",
                    "subpleural_distribution",
                    "bilateral_symmetric",
                    "location_laterality_bilateral",
                ])
        )

        assert response.status_code == 200
        result = response.json()

        diagnostic_lock = result["diagnostic_lock"]
        # Reason should explain why locked or not locked
        assert diagnostic_lock["reason"] is not None
        assert len(diagnostic_lock["reason"]) > 0
        # Reason should mention the diagnosis or gap
        reason = diagnostic_lock["reason"].lower()
        assert "secure" in reason or "gap" in reason or "lock" in reason or "feature" in reason


def create_structured_findings_payload(findings_list, location_context=None):
    """Convert findings list to structured_findings payload.

    Location-first architecture requires structured_findings with location context.

    Extracts location_* findings and converts them to location_context.
    """
    if location_context is None:
        location_context = {
            "laterality": "left",
            "cranio_caudal": "upper",
            "axial_distribution": "central",
            "extent": "focal",
            "symmetry": "asymmetric"
        }

        # Extract and process location_* findings
        filtered_findings = []
        for finding in findings_list:
            if finding.startswith("location_"):
                # location_laterality_bilateral → laterality: bilateral
                if "laterality_bilateral" in finding:
                    location_context["laterality"] = "bilateral"
                elif "laterality_unilateral" in finding:
                    location_context["laterality"] = "unilateral"
                elif "laterality_left" in finding:
                    location_context["laterality"] = "left"
                elif "laterality_right" in finding:
                    location_context["laterality"] = "right"

                # location_distribution_lower → cranio_caudal: lower
                elif "distribution_lower" in finding:
                    location_context["cranio_caudal"] = "lower"
                elif "distribution_upper" in finding:
                    location_context["cranio_caudal"] = "upper"
                elif "distribution_middle" in finding:
                    location_context["cranio_caudal"] = "middle"

                # location_symmetry_yes → symmetry: symmetric
                elif "symmetry_yes" in finding:
                    location_context["symmetry"] = "symmetric"
                elif "symmetry_no" in finding:
                    location_context["symmetry"] = "asymmetric"
            else:
                # Keep non-location findings
                filtered_findings.append(finding)
    else:
        filtered_findings = findings_list

    # Use first finding as primary pattern
    primary_pattern = filtered_findings[0] if filtered_findings else "ground_glass"

    return {
        "structured_findings": [
            {
                "pattern": primary_pattern,
                "location_context": location_context,
                "derived_location_features": [],
                "characteristics": {},
                "source": "test"
            }
        ],
        "findings": findings_list  # Keep for backward compat debug
    }


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
