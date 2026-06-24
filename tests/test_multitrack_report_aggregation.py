"""Regression tests for multi-track report aggregation (SPRINT 6).

Critical fix: LocationContextModel.get() AttributeError when formatting
multi-track report locations. Pydantic objects are not dicts.
"""

import pytest
from src.api.main import app
from fastapi.testclient import TestClient


class TestMultiTrackReportAggregation:
    """Test multi-track report aggregation with multiple findings."""

    @pytest.fixture
    def client(self):
        """FastAPI test client."""
        return TestClient(app)

    def test_multitrack_report_aggregation_no_500(self, client):
        """
        REGRESSION TEST: Exact scenario that caused HTTP 500.

        Bug: LocationContextModel passed to _format_location_impression
        which tried to call .get() on Pydantic object.

        Expected: HTTP 200 with multi-track report generated.
        """
        payload = {
            'findings': ['honeycombing', 'ground_glass'],
            'structured_findings': [
                {
                    'id': 'finding_1',
                    'pattern': 'honeycombing',
                    'location_context': {
                        'laterality': 'right',
                        'cranio_caudal': 'lower',
                        'axial_distribution': 'subpleural'
                    },
                    'characteristics': {}
                },
                {
                    'id': 'finding_2',
                    'pattern': 'ground_glass',
                    'location_context': {
                        'laterality': 'left',
                        'cranio_caudal': 'upper',
                        'axial_distribution': 'peribronchovascular'
                    },
                    'characteristics': {}
                }
            ],
            'active_finding_id': 'finding_1'
        }

        # This would previously crash with:
        # AttributeError: 'LocationContextModel' object has no attribute 'get'
        response = client.post('/analyze', json=payload)

        # CRITICAL ACCEPTANCE: HTTP 200 (not 500)
        assert response.status_code == 200, \
            f"Expected HTTP 200, got {response.status_code}. Body: {response.text[:300]}"

        data = response.json()

        # Verify diagnostic data present
        assert data.get('next_question') is not None or data.get('completion_offered') is not None, \
            "Expected next_question or completion_offered in response"

        # Verify report generated
        assert data.get('report') is not None, "Report missing from response"
        report = data['report']

        # Verify report has impression (most important output)
        impression = report.get('impression', '')
        assert len(impression) > 0, "Report should have impression"

    def test_multitrack_peribronchovascular_distribution_handling(self, client):
        """Test that peribronchovascular axial_distribution is handled in location formatting."""
        payload = {
            'findings': ['ground_glass', 'consolidation'],
            'structured_findings': [
                {
                    'id': 'gg_1',
                    'pattern': 'ground_glass',
                    'location_context': {
                        'laterality': 'left',
                        'cranio_caudal': 'upper',
                        'axial_distribution': 'peribronchovascular'  # Non-standard distribution
                    },
                    'characteristics': {}
                },
                {
                    'id': 'cons_1',
                    'pattern': 'consolidation',
                    'location_context': {
                        'laterality': 'right',
                        'cranio_caudal': 'lower',
                        'axial_distribution': 'central'
                    },
                    'characteristics': {}
                }
            ],
            'active_finding_id': 'gg_1'
        }

        response = client.post('/analyze', json=payload)
        assert response.status_code == 200, \
            f"Expected HTTP 200, got {response.status_code}"

        data = response.json()
        report = data.get('report', {})
        impression = report.get('impression', '')

        # Verify peribronchovascular was handled (new case added to _format_location_impression)
        assert len(impression) > 0, "Report impression should be generated even with peribronchovascular"

    def test_multitrack_pydantic_vs_dict_location_handling(self, client):
        """Test that both dict and Pydantic LocationContextModel are handled correctly."""
        payload = {
            'findings': ['reticulation', 'cavity'],
            'structured_findings': [
                {
                    'id': 'ret_1',
                    'pattern': 'reticulation',
                    'location_context': {
                        'laterality': 'bilateral',
                        'cranio_caudal': 'lower',
                        'axial_distribution': 'peripheral'
                    },
                    'characteristics': {}
                },
                {
                    'id': 'cav_1',
                    'pattern': 'cavity',
                    'location_context': {
                        'laterality': 'right',
                        'cranio_caudal': 'upper',
                        'axial_distribution': 'central'
                    },
                    'characteristics': {}
                }
            ],
            'active_finding_id': 'ret_1'
        }

        # This tests that _format_location_impression handles Pydantic models
        response = client.post('/analyze', json=payload)
        assert response.status_code == 200

        data = response.json()
        report = data.get('report', {})
        impression = report.get('impression', '')

        # Should successfully format location from Pydantic model
        assert len(impression) > 0, \
            "LocationContextModel should be handled by get_attr() helper"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
