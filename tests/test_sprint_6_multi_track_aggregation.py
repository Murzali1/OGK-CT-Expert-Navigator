"""SPRINT 6 Tests - Multi-Track Diagnostic Aggregation

Verify that multiple findings generate separate diagnoses per track
and are properly aggregated in final report.
"""

import pytest
from src.core.workflow_engine import WorkflowEngine


class TestPerTrackDiagnostics:
    """Test per-finding diagnostic generation."""

    def test_format_location_impression(self):
        """Format location context as clinical impression string."""
        engine = WorkflowEngine()

        # Right lower
        location = {
            'laterality': 'right',
            'cranio_caudal': 'lower',
            'axial_distribution': 'subpleural'
        }
        impression = engine._format_location_impression(location)

        assert 'правом' in impression.lower() or 'Right' in impression
        assert 'нижняя' in impression.lower() or 'lower' in impression.lower()
        assert 'субплевральные' in impression.lower() or 'subpleural' in impression.lower()

    def test_format_location_impression_left_upper(self):
        """Format left upper location."""
        engine = WorkflowEngine()

        location = {
            'laterality': 'left',
            'cranio_caudal': 'upper',
            'axial_distribution': 'central'
        }
        impression = engine._format_location_impression(location)

        assert 'левом' in impression.lower() or 'left' in impression.lower()
        assert 'верхняя' in impression.lower() or 'upper' in impression.lower()

    def test_aggregate_single_track_report(self):
        """Aggregate single-track result."""
        engine = WorkflowEngine()

        per_track_results = {
            'finding_1': {
                'finding_id': 'finding_1',
                'pattern': 'honeycombing',
                'location_context': {
                    'laterality': 'right',
                    'cranio_caudal': 'lower'
                },
                'local_syndromes': ['probable_uip'],
                'local_differential': {'primary_candidate': 'probable_uip'},
                'local_impression': 'Вероятный идиопатический лёгочный фиброз'
            }
        }

        aggregated = engine._aggregate_multi_track_report(per_track_results)

        assert aggregated['track_count'] == 1
        assert 'impression' in aggregated
        assert 'вероятный' in aggregated['impression'].lower() or 'probable' in aggregated['impression'].lower()

    def test_aggregate_multiple_tracks(self):
        """Aggregate multi-track results with separate impressions."""
        engine = WorkflowEngine()

        per_track_results = {
            'finding_1': {
                'finding_id': 'finding_1',
                'pattern': 'honeycombing',
                'location_context': {
                    'laterality': 'right',
                    'cranio_caudal': 'lower'
                },
                'local_syndromes': ['probable_uip'],
                'local_differential': {'primary_candidate': 'probable_uip'},
                'local_impression': 'Фиброзные изменения'
            },
            'finding_2': {
                'finding_id': 'finding_2',
                'pattern': 'ground_glass',
                'location_context': {
                    'laterality': 'left',
                    'cranio_caudal': 'upper'
                },
                'local_syndromes': ['localized_inflammatory_syndrome'],
                'local_differential': {'primary_candidate': 'viral_pneumonia'},
                'local_impression': 'Воспалительные изменения'
            }
        }

        aggregated = engine._aggregate_multi_track_report(per_track_results)

        # Verify multi-track aggregation
        assert aggregated['track_count'] == 2
        assert aggregated['multi_track'] is True
        assert 'impression' in aggregated

        # Should contain both impressions
        impression = aggregated['impression'].lower()
        assert 'фиброз' in impression or 'fibrotic' in impression.lower()
        assert 'воспалител' in impression or 'inflammatory' in impression.lower()

    def test_aggregate_prevents_mixing(self):
        """Verify that characteristics don't mix between tracks."""
        engine = WorkflowEngine()

        per_track_results = {
            'finding_1': {
                'finding_id': 'finding_1',
                'pattern': 'honeycombing',
                'location_context': {'laterality': 'right', 'cranio_caudal': 'lower'},
                'local_findings': {'honeycombing', 'traction_bronchiectasis'},
                'local_syndromes': ['probable_uip'],
                'local_differential': {'primary_candidate': 'probable_uip'},
                'local_impression': 'Фиброзные изменения'
            },
            'finding_2': {
                'finding_id': 'finding_2',
                'pattern': 'ground_glass',
                'location_context': {'laterality': 'left', 'cranio_caudal': 'upper'},
                'local_findings': {'ground_glass', 'consolidation'},
                'local_syndromes': [],
                'local_differential': {'primary_candidate': 'pneumonia'},
                'local_impression': 'Воспалительные изменения'
            }
        }

        aggregated = engine._aggregate_multi_track_report(per_track_results)

        # Verify tracks are kept separate
        assert aggregated['tracks'][0]['pattern'] == 'honeycombing'
        assert aggregated['tracks'][1]['pattern'] == 'ground_glass'

        # Verify no mixing in diagnoses
        assert 'traction' not in aggregated['tracks'][1]['diagnosis'].lower()
        assert 'honeycombing' not in aggregated['tracks'][1]['diagnosis'].lower()

    def test_multi_track_hierarchical_conclusion(self):
        """Verify hierarchical conclusion format for multiple tracks."""
        engine = WorkflowEngine()

        per_track_results = {
            'finding_1': {
                'finding_id': 'finding_1',
                'pattern': 'honeycombing',
                'location_context': {'laterality': 'right'},
                'local_syndromes': [],
                'local_differential': {'primary_candidate': 'probable_uip'},
                'local_impression': 'Фиброзные изменения'
            },
            'finding_2': {
                'finding_id': 'finding_2',
                'pattern': 'ground_glass',
                'location_context': {'laterality': 'left'},
                'local_syndromes': [],
                'local_differential': {'primary_candidate': 'pneumonia'},
                'local_impression': 'Воспалительные изменения'
            }
        }

        aggregated = engine._aggregate_multi_track_report(per_track_results)

        impression = aggregated['impression']

        # Should have numbered impressions
        assert '1.' in impression
        assert '2.' in impression

        # Should mention independent processes
        assert ('независимых' in impression.lower() or 'независимые' in impression.lower() or 'separate' in impression.lower())

    def test_no_mixing_in_description(self):
        """Verify descriptions don't mix between tracks."""
        engine = WorkflowEngine()

        per_track_results = {
            'finding_1': {
                'finding_id': 'finding_1',
                'pattern': 'honeycombing',
                'location_context': {},
                'local_description': 'Фиброз с сотовой перестройкой',
                'local_syndromes': [],
                'local_differential': {},
                'local_impression': 'Фиброз'
            },
            'finding_2': {
                'finding_id': 'finding_2',
                'pattern': 'ground_glass',
                'location_context': {},
                'local_description': 'Очаговые воспалительные изменения',
                'local_syndromes': [],
                'local_differential': {},
                'local_impression': 'Воспаление'
            }
        }

        aggregated = engine._aggregate_multi_track_report(per_track_results)

        # Description should combine both but not mix characteristics
        description = aggregated['description'].lower()
        assert 'фиброз' in description or 'fibrosis' in description.lower()
        assert 'воспалител' in description or 'inflammat' in description.lower()


class TestMultiTrackClinicalSafety:
    """Test clinical safety rules for multi-track diagnostics."""

    def test_no_nonsense_text_in_report(self):
        """Ensure report doesn't contain nonsense text."""
        engine = WorkflowEngine()

        per_track_results = {
            'finding_1': {
                'finding_id': 'finding_1',
                'pattern': 'honeycombing',
                'location_context': {'laterality': 'right'},
                'local_syndromes': [],
                'local_differential': {'primary_candidate': 'probable_uip'},
                'local_impression': 'Valid clinical impression'
            }
        }

        aggregated = engine._aggregate_multi_track_report(per_track_results)

        report = str(aggregated).lower()

        # Forbidden text
        forbidden = ['требуется дополнительная оплата', 'хи махание', 'nan', 'error']
        for forbidden_text in forbidden:
            assert forbidden_text not in report, f"Report contains forbidden text: {forbidden_text}"

    def test_russian_location_formatting(self):
        """Ensure location is formatted in proper Russian."""
        engine = WorkflowEngine()

        location = {
            'laterality': 'right',
            'cranio_caudal': 'lower',
            'axial_distribution': 'subpleural'
        }

        impression = engine._format_location_impression(location)

        # Should use Russian terms, not English
        assert 'ground_glass' not in impression  # Should not contain English term
        assert 'honeycombing' not in impression  # Should not contain English term

        # Should contain Cyrillic
        assert any(ord(c) > 127 for c in impression), "Location should contain non-ASCII (Russian) characters"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
