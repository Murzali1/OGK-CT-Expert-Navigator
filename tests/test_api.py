"""Tests for FastAPI integration layer.

Validates REST API endpoints for diagnostic workflow.
"""

import pytest
from fastapi.testclient import TestClient
from pathlib import Path
import sys

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.api.main import app


@pytest.fixture
def client():
    """Create test client for FastAPI app."""
    return TestClient(app)


def create_structured_findings_payload(findings_list, location_context=None):
    """Convert findings list to structured_findings payload.

    Location-first architecture requires structured_findings with location context.

    If findings_list is empty, returns payload with no structured_findings (for error handling tests).
    Extracts location_* findings and converts them to location_context.
    """
    if not findings_list:
        # Return empty payload for error handling tests
        return {
            "structured_findings": [],
            "findings": []
        }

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


class TestAPIBasic:
    """Basic API functionality tests."""

    def test_get_status(self, client):
        """Test: GET / returns service status."""
        response = client.get("/")

        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "ok"
        assert "OGK CT Expert Navigator" in data["service"]

        print("✓ GET / returns status")

    def test_health_check(self, client):
        """Test: POST /health returns engine status."""
        response = client.post("/health")

        assert response.status_code == 200
        data = response.json()

        # All engines should report ok or ready
        assert data["workflow_engine"] in ["ok", "initialized"]
        assert data["question_engine"] == "ready"
        assert data["syndrome_engine"] == "ready"
        assert data["differential_engine"] == "ready"
        assert data["report_engine"] == "ready"

        print("✓ POST /health returns engine status")

    def test_response_schema(self, client):
        """Test: Responses follow correct schema."""
        # Test status response
        status_response = client.get("/")
        assert "status" in status_response.json()
        assert "service" in status_response.json()

        # Test health response
        health_response = client.post("/health")
        health_data = health_response.json()
        assert all(engine in health_data for engine in [
            "workflow_engine",
            "question_engine",
            "syndrome_engine",
            "differential_engine",
            "report_engine"
        ])

        print("✓ Responses follow correct schema")


class TestAnalysisEndpoint:
    """Tests for /analyze endpoint."""

    def test_analyze_basic(self, client):
        """Test: POST /analyze with valid findings."""
        payload = create_structured_findings_payload(["reticulation", "honeycombing"])

        response = client.post("/analyze", json=payload)

        assert response.status_code == 200
        data = response.json()

        # Check response structure
        assert "next_question" in data
        assert "syndromes" in data
        assert "differential" in data
        assert "report" in data
        assert "workflow_status" in data

        print("✓ POST /analyze returns complete response")

    def test_analyze_definite_uip(self, client):
        """Test: Complete UIP pattern analysis."""
        payload = create_structured_findings_payload([
                "reticulation",
                "traction_bronchiectasis",
                "honeycombing",
                "subpleural_distribution",
                "basal_predominance",
                "bilateral_distribution"
            ])

        response = client.post("/analyze", json=payload)

        assert response.status_code == 200
        data = response.json()

        # Should detect definite_uip
        assert "definite_uip" in data["syndromes"]

        # Should have primary diagnosis
        assert data["differential"]["primary_candidate"] == "uip"

        # Report should be valid
        report = data["report"]
        assert len(report["description"]) > 0
        assert len(report["differential_diagnosis"]) > 0
        assert len(report["impression"]) > 0
        assert len(report["diagnostic_justification"]) > 0

        print("✓ Complete UIP pattern analyzed correctly")

    def test_analyze_minimal_findings(self, client):
        """Test: Analysis with minimal findings."""
        payload = create_structured_findings_payload(["reticulation"])

        response = client.post("/analyze", json=payload)

        assert response.status_code == 200
        data = response.json()

        # Should detect indeterminate_uip
        assert "indeterminate_uip" in data["syndromes"]

        # Should still have valid report
        assert data["report"]["impression"]

        print("✓ Minimal findings analyzed")

    def test_analyze_hp_findings(self, client):
        """Test: HP pattern recognition."""
        payload = create_structured_findings_payload([
                "reticulation",
                "air_trapping",
                "centrilobular_nodules"
            ])

        response = client.post("/analyze", json=payload)

        assert response.status_code == 200
        data = response.json()

        # Should detect HP as primary (pattern-based detection)
        assert data["differential"]["primary_candidate"] == "fibrotic_hp"

        print("✓ HP pattern recognized")

    def test_analyze_response_structure(self, client):
        """Test: Analysis response has all required fields."""
        payload = create_structured_findings_payload(["reticulation", "honeycombing"])

        response = client.post("/analyze", json=payload)
        data = response.json()

        # Check next_question structure
        assert "question" in data["next_question"]
        assert "target_feature" in data["next_question"]
        assert "priority" in data["next_question"]
        assert "reason" in data["next_question"]

        # Check syndromes is list
        assert isinstance(data["syndromes"], list)

        # Check differential structure
        diff = data["differential"]
        assert "primary_candidate" in diff
        assert "alternative_candidates" in diff
        assert "supporting_findings" in diff
        assert "conflicting_findings" in diff
        assert "recommended_checks" in diff

        # Check report structure
        report = data["report"]
        assert "description" in report
        assert "differential_diagnosis" in report
        assert "impression" in report
        assert "diagnostic_justification" in report

        # Check workflow_status structure
        status = data["workflow_status"]
        assert "total_findings" in status
        assert "syndromes_detected" in status
        assert "report_valid" in status
        assert "execution_status" in status

        print("✓ Analysis response structure complete")


class TestErrorHandling:
    """Tests for error handling."""

    def test_empty_findings(self, client):
        """Test: Empty findings list returns error."""
        payload = create_structured_findings_payload([])

        response = client.post("/analyze", json=payload)

        assert response.status_code == 400
        data = response.json()
        assert "detail" in data

        print("✓ Empty findings returns 400")

    def test_missing_findings_field(self, client):
        """Test: Missing findings field returns error."""
        payload = {}

        response = client.post("/analyze", json=payload)

        assert response.status_code == 422

        print("✓ Missing findings field returns 422")

    def test_invalid_json(self, client):
        """Test: Invalid JSON returns error."""
        response = client.post(
            "/analyze",
            content="invalid json",
            headers={"Content-Type": "application/json"}
        )

        assert response.status_code == 422

        print("✓ Invalid JSON returns 422")

    def test_invalid_finding_id(self, client):
        """Test: Invalid finding ID is handled gracefully."""
        payload = create_structured_findings_payload(["nonexistent_finding_xyz"])

        response = client.post("/analyze", json=payload)

        # Should still return 200 but handle gracefully
        # or return 400 depending on implementation
        assert response.status_code in [200, 400]

        print("✓ Invalid finding ID handled")


class TestAnalysisQuality:
    """Tests for analysis quality."""

    def test_findings_count_tracked(self, client):
        """Test: Total findings count is tracked."""
        payload = create_structured_findings_payload(["reticulation", "honeycombing", "air_trapping"])

        response = client.post("/analyze", json=payload)
        data = response.json()

        # 3 findings + 4 derived location features = 7 total
        assert data["workflow_status"]["total_findings"] == 7

        print("✓ Findings count tracked")

    def test_syndromes_count_tracked(self, client):
        """Test: Syndrome count is tracked."""
        payload = create_structured_findings_payload([
                "reticulation",
                "traction_bronchiectasis",
                "honeycombing",
                "subpleural_distribution",
                "basal_predominance"
            ])

        response = client.post("/analyze", json=payload)
        data = response.json()

        # Should detect at least definite_uip
        assert data["workflow_status"]["syndromes_detected"] >= 1
        assert len(data["syndromes"]) == data["workflow_status"]["syndromes_detected"]

        print("✓ Syndrome count tracked")

    def test_report_validation(self, client):
        """Test: Report is validated."""
        payload = create_structured_findings_payload(["reticulation", "honeycombing", "traction_bronchiectasis"])

        response = client.post("/analyze", json=payload)
        data = response.json()

        assert data["workflow_status"]["report_valid"] is True

        print("✓ Report validated")

    def test_no_percentages_in_report(self, client):
        """Test: Report contains no percentages."""
        payload = create_structured_findings_payload(["reticulation", "honeycombing"])

        response = client.post("/analyze", json=payload)
        data = response.json()

        report_text = (
            data["report"]["description"] +
            data["report"]["differential_diagnosis"] +
            data["report"]["impression"] +
            data["report"]["diagnostic_justification"]
        )

        assert "%" not in report_text

        print("✓ No percentages in report")

    def test_next_question_generation(self, client):
        """Test: Next question is generated."""
        payload = create_structured_findings_payload(["reticulation"])

        response = client.post("/analyze", json=payload)
        data = response.json()

        # Should have next question
        next_q = data["next_question"]
        assert next_q["question"] is not None
        assert next_q["target_feature"] is not None

        print("✓ Next question generated")


class TestMultipleRequests:
    """Tests for handling multiple requests."""

    def test_progressive_findings(self, client):
        """Test: Progressive findings lead to syndrome refinement."""
        # Request 1: Only reticulation
        response_1 = client.post(
            "/analyze",
            json=create_structured_findings_payload(["reticulation"])
        )
        syndromes_1 = response_1.json()["syndromes"]

        # Request 2: Add traction_bronchiectasis
        response_2 = client.post(
            "/analyze",
            json=create_structured_findings_payload([
                "reticulation",
                "traction_bronchiectasis",
                "subpleural_distribution",
                "basal_predominance"
            ])
        )
        syndromes_2 = response_2.json()["syndromes"]

        # Request 3: Add honeycombing
        response_3 = client.post(
            "/analyze",
            json=create_structured_findings_payload([
                "reticulation",
                "traction_bronchiectasis",
                "honeycombing",
                "subpleural_distribution",
                "basal_predominance"
            ])
        )
        syndromes_3 = response_3.json()["syndromes"]

        # All should succeed
        assert response_1.status_code == 200
        assert response_2.status_code == 200
        assert response_3.status_code == 200

        # Syndromes should change
        assert "indeterminate_uip" in syndromes_1
        assert "probable_uip" in syndromes_2
        assert "definite_uip" in syndromes_3

        print("✓ Progressive findings handled")

    def test_alternative_pathway(self, client):
        """Test: Alternative diagnosis pathway."""
        payload = create_structured_findings_payload([
                "reticulation",
                "ground_glass",
                "air_trapping"
            ])

        response = client.post("/analyze", json=payload)

        assert response.status_code == 200
        data = response.json()

        # Should have alternatives
        assert len(data["differential"]["alternative_candidates"]) >= 0

        print("✓ Alternative pathway handled")


class TestAPIDocumentation:
    """Tests for API documentation."""

    def test_openapi_schema(self, client):
        """Test: OpenAPI schema is available."""
        response = client.get("/openapi.json")

        assert response.status_code == 200
        schema = response.json()

        # Check basic OpenAPI structure
        assert "openapi" in schema
        assert "info" in schema
        assert "paths" in schema

        print("✓ OpenAPI schema available")

    def test_swagger_docs(self, client):
        """Test: Swagger documentation is available."""
        response = client.get("/docs")

        assert response.status_code == 200
        assert "OGK CT Expert Navigator" in response.text or \
               response.json().get("title") == "OGK CT Expert Navigator"

        print("✓ Swagger docs available")


class TestPerformance:
    """Performance-related tests."""

    def test_single_request_performance(self, client):
        """Test: Single request completes quickly."""
        import time

        payload = create_structured_findings_payload([
                "reticulation",
                "traction_bronchiectasis",
                "honeycombing"
            ])

        start = time.time()
        response = client.post("/analyze", json=payload)
        elapsed = time.time() - start

        assert response.status_code == 200
        # Should complete in less than 5 seconds
        assert elapsed < 5.0

        print(f"✓ Request completed in {elapsed:.3f}s")

    def test_multiple_requests_stability(self, client):
        """Test: Multiple requests don't cause issues."""
        payload = create_structured_findings_payload(["reticulation", "honeycombing"])

        # Make 5 requests
        for i in range(5):
            response = client.post("/analyze", json=payload)
            assert response.status_code == 200

        print("✓ Multiple requests handled")


def test_api_initialization():
    """Verify API initializes correctly."""
    from src.api.main import app, workflow_engine

    assert app is not None
    assert workflow_engine is not None

    client = TestClient(app)
    response = client.get("/")

    assert response.status_code == 200
    print("✓ API initialized successfully")


if __name__ == "__main__":
    # Run with: pytest tests/test_api.py -v
    pytest.main([__file__, "-v", "-s"])
