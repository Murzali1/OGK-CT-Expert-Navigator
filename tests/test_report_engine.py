"""Tests for Report Engine.

Validates that Report Engine generates complete, clinically accurate radiological reports.
"""

import pytest
import re
from pathlib import Path
from src.core.report_engine import ReportEngine


@pytest.fixture
def report_engine():
    """Initialize Report Engine with actual pattern files."""
    patterns_dir = Path(__file__).parent.parent / "src" / "data" / "patterns"
    return ReportEngine(patterns_dir=str(patterns_dir))


class TestReportEngineBasic:
    """Basic functionality tests."""

    def test_initializes(self, report_engine):
        """Verify Report Engine initializes correctly."""
        assert report_engine is not None
        assert len(report_engine.patterns) > 0

    def test_loads_patterns(self, report_engine):
        """Verify patterns are loaded for report phrases."""
        assert 'reticulation' in report_engine.patterns
        assert 'honeycombing' in report_engine.patterns

    def test_get_diagnosis_full_name(self, report_engine):
        """Verify diagnosis names are properly mapped."""
        names = {
            'uip': 'Usual Interstitial Pneumonia',
            'fibrotic_hp': 'Фиброзная гиперсенситивная пневмонит'
        }
        for dx_id, expected in names.items():
            full_name = report_engine._get_diagnosis_full_name(dx_id)
            assert expected in full_name


class TestReportEngineScenarios:
    """Test specific clinical scenarios."""

    def test_scenario_1_reticulation_only(self, report_engine):
        """Scenario 1: Only reticulation present.

        Expected:
        - description created
        - impression contains indeterminate_uip
        """
        findings = {'reticulation'}
        syndromes = ['indeterminate_uip']
        differential = {
            'primary_candidate': 'indeterminate_uip_pattern',
            'alternative_candidates': [],
            'supporting_findings': {'indeterminate_uip_pattern': ['reticulation']},
            'conflicting_findings': {'indeterminate_uip_pattern': []}
        }

        report = report_engine.generate_report(findings, syndromes, differential)

        # Check all sections present
        assert 'description' in report
        assert 'differential_diagnosis' in report
        assert 'impression' in report
        assert 'diagnostic_justification' in report

        # Check description is not empty
        assert len(report['description']) > 0

        # Check impression indicates uncertainty for UIP pattern
        impression_lower = report['impression'].lower()
        assert ('не позволяют' in impression_lower or
                'требуется' in impression_lower or
                'уточнен' in impression_lower)

        print(f"✓ Scenario 1 passed (reticulation only)")

    def test_scenario_2_probable_uip(self, report_engine):
        """Scenario 2: Probable UIP findings.

        Current: reticulation + traction_bronchiectasis
        Expected: impression contains probable
        """
        findings = {
            'reticulation',
            'traction_bronchiectasis',
            'subpleural_distribution',
            'basal_predominance'
        }
        syndromes = ['probable_uip']
        differential = {
            'primary_candidate': 'probable_uip_pattern',
            'alternative_candidates': [],
            'supporting_findings': {
                'probable_uip_pattern': ['reticulation', 'traction_bronchiectasis']
            },
            'conflicting_findings': {'probable_uip_pattern': []}
        }

        report = report_engine.generate_report(findings, syndromes, differential)

        # Check impression mentions probable
        assert 'вероятн' in report['impression'].lower()

        print(f"✓ Scenario 2 passed (probable_uip)")

    def test_scenario_3_definite_uip(self, report_engine):
        """Scenario 3: Definite UIP pattern.

        Complete UIP findings with honeycombing
        """
        findings = {
            'reticulation',
            'traction_bronchiectasis',
            'honeycombing',
            'subpleural_distribution',
            'basal_predominance'
        }
        syndromes = ['definite_uip']
        differential = {
            'primary_candidate': 'uip',
            'alternative_candidates': [],
            'supporting_findings': {
                'uip': list(findings)
            },
            'conflicting_findings': {'uip': []}
        }

        report = report_engine.generate_report(findings, syndromes, differential)

        # All 4 sections must be present and non-empty
        assert all(k in report for k in [
            'description', 'differential_diagnosis', 'impression', 'diagnostic_justification'
        ])
        assert all(len(v) > 0 for v in report.values())

        # Impression should mention UIP
        assert 'uip' in report['impression'].lower() or \
               'УИП' in report['impression']

        print(f"✓ Scenario 3 passed (definite_uip)")


class TestReportEngineStructure:
    """Test report structure and format."""

    def test_all_sections_present(self, report_engine):
        """Test: All 4 sections must be present."""
        findings = {'reticulation', 'honeycombing'}
        syndromes = ['definite_uip']
        differential = {
            'primary_candidate': 'uip',
            'alternative_candidates': [],
            'supporting_findings': {'uip': ['reticulation', 'honeycombing']},
            'conflicting_findings': {'uip': []}
        }

        report = report_engine.generate_report(findings, syndromes, differential)

        required_sections = [
            'description',
            'differential_diagnosis',
            'impression',
            'diagnostic_justification'
        ]

        for section in required_sections:
            assert section in report, f"Missing section: {section}"
            assert isinstance(report[section], str)

        print("✓ All sections present")

    def test_no_percentages(self, report_engine):
        """Test: Report should not contain percentage signs."""
        findings = {'reticulation', 'ground_glass', 'air_trapping'}
        syndromes = ['probable_uip']
        differential = {
            'primary_candidate': 'probable_uip_pattern',
            'alternative_candidates': ['fibrotic_hp'],
            'supporting_findings': {
                'probable_uip_pattern': ['reticulation'],
                'fibrotic_hp': ['air_trapping']
            },
            'conflicting_findings': {
                'probable_uip_pattern': [],
                'fibrotic_hp': []
            }
        }

        report = report_engine.generate_report(findings, syndromes, differential)

        # Check no percentages anywhere
        for section_name, section_text in report.items():
            assert '%' not in section_text, \
                f"Found % in section {section_name}"

        print("✓ No percentages in report")

    def test_no_empty_sections(self, report_engine):
        """Test: No empty sections."""
        findings = {'reticulation'}
        syndromes = ['indeterminate_uip']
        differential = {
            'primary_candidate': 'indeterminate_uip_pattern',
            'alternative_candidates': [],
            'supporting_findings': {'indeterminate_uip_pattern': ['reticulation']},
            'conflicting_findings': {'indeterminate_uip_pattern': []}
        }

        report = report_engine.generate_report(findings, syndromes, differential)

        for section_name, section_text in report.items():
            assert len(section_text.strip()) > 0, \
                f"Empty section: {section_name}"

        print("✓ No empty sections")

    def test_no_excessive_blank_lines(self, report_engine):
        """Test: No excessive blank lines."""
        findings = {
            'reticulation',
            'traction_bronchiectasis',
            'honeycombing',
            'air_trapping'
        }
        syndromes = ['definite_uip']
        differential = {
            'primary_candidate': 'uip',
            'alternative_candidates': ['fibrotic_hp'],
            'supporting_findings': {
                'uip': ['reticulation', 'honeycombing'],
                'fibrotic_hp': ['air_trapping']
            },
            'conflicting_findings': {
                'uip': ['air_trapping'],
                'fibrotic_hp': []
            }
        }

        report = report_engine.generate_report(findings, syndromes, differential)

        for section_name, section_text in report.items():
            # Should not have 3+ consecutive blank lines
            assert '\n\n\n' not in section_text, \
                f"Excessive blank lines in {section_name}"

        print("✓ No excessive blank lines")


class TestReportEngineValidation:
    """Test report validation."""

    def test_validate_complete_report(self, report_engine):
        """Test: Complete reports validate successfully."""
        findings = {'reticulation', 'honeycombing', 'traction_bronchiectasis'}
        syndromes = ['definite_uip']
        differential = {
            'primary_candidate': 'uip',
            'alternative_candidates': [],
            'supporting_findings': {'uip': list(findings)},
            'conflicting_findings': {'uip': []}
        }

        report = report_engine.generate_report(findings, syndromes, differential)
        is_valid = report_engine.validate_report(report)

        assert is_valid, "Report should validate"
        print("✓ Complete report validates")

    def test_validate_fails_on_percentages(self, report_engine):
        """Test: Validation catches percentages."""
        report = {
            'description': 'Test with 50% confidence',
            'differential_diagnosis': 'UIP: 90% likely',
            'impression': 'Likely UIP',
            'diagnostic_justification': 'Based on findings'
        }

        is_valid = report_engine.validate_report(report)
        assert not is_valid, "Report with percentages should not validate"

        print("✓ Validation catches percentages")

    def test_validate_fails_on_missing_section(self, report_engine):
        """Test: Validation catches missing sections."""
        incomplete_report = {
            'description': 'Some text',
            'impression': 'Some impression'
            # Missing differential_diagnosis and diagnostic_justification
        }

        is_valid = report_engine.validate_report(incomplete_report)
        assert not is_valid, "Incomplete report should not validate"

        print("✓ Validation catches missing sections")


class TestReportEngineContent:
    """Test report content generation."""

    def test_description_uses_report_phrases(self, report_engine):
        """Test: Description uses pattern report_phrases."""
        findings = {'reticulation', 'honeycombing'}
        syndromes = ['definite_uip']
        differential = {
            'primary_candidate': 'uip',
            'alternative_candidates': [],
            'supporting_findings': {'uip': list(findings)},
            'conflicting_findings': {'uip': []}
        }

        report = report_engine.generate_report(findings, syndromes, differential)
        description = report['description']

        # Should contain Russian text from report_phrases
        assert len(description) > 0
        # Should reference at least one of the findings
        assert 'ретикулярн' in description.lower() or \
               'сотовое' in description.lower() or \
               'изменени' in description.lower()

        print("✓ Description uses report phrases")

    def test_differential_diagnosis_format(self, report_engine):
        """Test: Differential diagnosis has proper format."""
        findings = {
            'reticulation', 'reticulation_focal', 'reticulation_mild',
            'reticulation_subpleural', 'reticulation_with_distortion',
            'no_traction_bronchiectasis', 'no_honeycombing'
        }
        syndromes = ['localized_fibrotic_scar_pattern']
        differential = {
            'primary_candidate': 'localized_scarring',
            'alternative_candidates': ['post_inflammatory_fibrosis'],
            'supporting_findings': {
                'localized_scarring': [],
                'post_inflammatory_fibrosis': []
            },
            'conflicting_findings': {
                'localized_scarring': [],
                'post_inflammatory_fibrosis': []
            }
        }

        report = report_engine.generate_report(findings, syndromes, differential)
        diff_diag = report['differential_diagnosis']

        # Should have numbered diagnoses
        assert '1.' in diff_diag
        # Should have supporting findings or clinical reasoning OR be template-based (just diagnosis names)
        has_reasoning = 'Поддерживающие' in diff_diag or 'Против' in diff_diag or 'Атипичные' in diff_diag
        # For template-based differentials, just check for at least 2 diagnoses
        has_multiple_diagnoses = '2.' in diff_diag
        assert has_reasoning or has_multiple_diagnoses, "Differential must have reasoning or multiple diagnoses"

        print("✓ Differential diagnosis properly formatted")

    def test_diagnostic_justification_lists_findings(self, report_engine):
        """Test: Diagnostic justification lists findings."""
        findings = {'reticulation', 'honeycombing', 'traction_bronchiectasis'}
        syndromes = ['definite_uip']
        differential = {
            'primary_candidate': 'uip',
            'alternative_candidates': [],
            'supporting_findings': {'uip': list(findings)},
            'conflicting_findings': {'uip': []}
        }

        report = report_engine.generate_report(findings, syndromes, differential)
        justification = report['diagnostic_justification']

        # Should mention findings (with bullets)
        assert '•' in justification or '-' in justification
        # Should have Russian foundation text
        assert 'основани' in justification.lower()

        print("✓ Diagnostic justification properly formatted")

    def test_impression_matches_syndrome(self, report_engine):
        """Test: Impression matches syndrome type."""
        # Test definite UIP
        definite_diff = {
            'primary_candidate': 'uip',
            'alternative_candidates': [],
            'supporting_findings': {'uip': []},
            'conflicting_findings': {'uip': []}
        }
        definite_report = report_engine.generate_report(
            {'reticulation', 'honeycombing'},
            ['definite_uip'],
            definite_diff
        )
        assert 'uip' in definite_report['impression'].lower()

        # Test probable UIP
        probable_diff = {
            'primary_candidate': 'probable_uip_pattern',
            'alternative_candidates': [],
            'supporting_findings': {'probable_uip_pattern': []},
            'conflicting_findings': {'probable_uip_pattern': []}
        }
        probable_report = report_engine.generate_report(
            {'reticulation'},
            ['probable_uip'],
            probable_diff
        )
        assert 'вероятн' in probable_report['impression'].lower()

        print("✓ Impression matches syndrome")


class TestReportEngineIntegration:
    """Integration tests with realistic workflows."""

    def test_complete_diagnostic_workflow(self, report_engine):
        """Test complete workflow from findings to report."""
        # Progressive findings
        stage_3_findings = {
            'reticulation',
            'traction_bronchiectasis',
            'honeycombing',
            'subpleural_distribution',
            'basal_predominance'
        }
        syndromes = ['definite_uip']
        differential = {
            'primary_candidate': 'uip',
            'alternative_candidates': [],
            'supporting_findings': {'uip': list(stage_3_findings)},
            'conflicting_findings': {'uip': []}
        }

        report = report_engine.generate_report(stage_3_findings, syndromes, differential)

        # Validate complete workflow
        assert report_engine.validate_report(report)

        # Check report content
        assert len(report['description']) > 0
        assert 'uip' in report['impression'].lower()
        assert '•' in report['diagnostic_justification']

        print("✓ Complete diagnostic workflow successful")

    def test_hp_alternative_report(self, report_engine):
        """Test report generation with HP as alternative."""
        findings = {
            'reticulation',
            'air_trapping',
            'centrilobular_nodules'
        }
        syndromes = ['indeterminate_uip']
        differential = {
            'primary_candidate': 'indeterminate_uip_pattern',
            'alternative_candidates': ['fibrotic_hp'],
            'supporting_findings': {
                'indeterminate_uip_pattern': ['reticulation'],
                'fibrotic_hp': ['air_trapping', 'centrilobular_nodules']
            },
            'conflicting_findings': {
                'indeterminate_uip_pattern': [],
                'fibrotic_hp': []
            }
        }

        report = report_engine.generate_report(findings, syndromes, differential)

        # Should mention both diagnoses
        assert '1.' in report['differential_diagnosis']
        assert '2.' in report['differential_diagnosis']

        # Validate structure
        assert report_engine.validate_report(report)

        print("✓ HP alternative report generated")


class TestReportEngineEdgeCases:
    """Test edge cases."""

    def test_empty_findings(self, report_engine):
        """Test report with no findings."""
        report = report_engine.generate_report(set(), [], {
            'primary_candidate': None,
            'alternative_candidates': [],
            'supporting_findings': {},
            'conflicting_findings': {}
        })

        assert len(report['description']) > 0
        # Should still have all sections
        assert len(report['impression']) > 0

        print("✓ Handles empty findings")

    def test_no_syndromes(self, report_engine):
        """Test report with findings but no syndromes."""
        findings = {'reticulation'}
        report = report_engine.generate_report(findings, [], {
            'primary_candidate': None,
            'alternative_candidates': [],
            'supporting_findings': {},
            'conflicting_findings': {}
        })

        # Should still generate report
        assert len(report['impression']) > 0
        # Impression should indicate need for clinical correlation
        assert 'требует' in report['impression'].lower() or \
               'клинико' in report['impression'].lower()

        print("✓ Handles no syndromes")

    def test_multiple_alternatives(self, report_engine):
        """Test report with multiple alternative diagnoses."""
        findings = {'reticulation', 'ground_glass', 'air_trapping'}
        syndromes = ['probable_uip']
        differential = {
            'primary_candidate': 'probable_uip_pattern',
            'alternative_candidates': ['fibrotic_hp', 'fibrotic_nsip'],
            'supporting_findings': {
                'probable_uip_pattern': ['reticulation'],
                'fibrotic_hp': ['air_trapping'],
                'fibrotic_nsip': ['ground_glass']
            },
            'conflicting_findings': {
                'probable_uip_pattern': [],
                'fibrotic_hp': [],
                'fibrotic_nsip': []
            }
        }

        report = report_engine.generate_report(findings, syndromes, differential)

        # Should have numbered sections for each
        assert '1.' in report['differential_diagnosis']
        assert '2.' in report['differential_diagnosis']
        assert '3.' in report['differential_diagnosis']

        print("✓ Handles multiple alternatives")


def test_report_engine_initialization():
    """Verify Report Engine initializes correctly."""
    patterns_dir = Path(__file__).parent.parent / "src" / "data" / "patterns"
    engine = ReportEngine(patterns_dir=str(patterns_dir))

    assert engine is not None
    # Pattern count increases as new patterns are added
    # Current: 30 patterns across ILD, infections, masses, pleural disease
    assert len(engine.patterns) >= 18
    assert hasattr(engine, 'semantic_layer')  # Verify Semantic Layer is initialized
    print(f"✓ Initialized with {len(engine.patterns)} patterns and Semantic Layer")


if __name__ == "__main__":
    # Run with: pytest tests/test_report_engine.py -v
    pytest.main([__file__, "-v", "-s"])
