"""Tests for Differential Engine.

Validates that Differential Engine generates appropriate diagnoses and alternatives.
"""

import pytest
import re
from src.core.differential_engine import DifferentialEngine


@pytest.fixture
def differential_engine():
    """Initialize Differential Engine."""
    return DifferentialEngine()


class TestDifferentialEngineBasic:
    """Basic functionality tests."""

    def test_initializes(self, differential_engine):
        """Verify Differential Engine initializes correctly."""
        assert differential_engine is not None
        assert len(differential_engine.diagnoses) > 0

    def test_lists_diagnoses(self, differential_engine):
        """Verify all diagnoses are accessible."""
        diagnoses = differential_engine.list_diagnoses()
        assert 'uip' in diagnoses
        assert 'probable_uip_pattern' in diagnoses
        assert 'indeterminate_uip_pattern' in diagnoses
        assert 'fibrotic_hp' in diagnoses
        assert 'fibrotic_nsip' in diagnoses

    def test_get_diagnosis_info(self, differential_engine):
        """Verify diagnosis info can be retrieved."""
        info = differential_engine.get_diagnosis_info('uip')
        assert info is not None
        assert 'full_name' in info
        assert 'supporting_findings' in info
        assert 'conflicting_findings' in info


class TestDifferentialEngineScenarios:
    """Test specific diagnostic scenarios."""

    def test_definite_uip_primary(self, differential_engine):
        """Test: definite_uip syndrome → primary candidate = 'uip'."""
        current_findings = {
            'reticulation',
            'traction_bronchiectasis',
            'honeycombing',
            'subpleural_distribution',
            'basal_predominance'
        }
        detected_syndromes = ['definite_uip']

        result = differential_engine.generate_differential(
            current_findings, detected_syndromes
        )

        assert result['primary_candidate'] == 'uip'
        print(f"✓ Scenario 1 (definite_uip): primary={result['primary_candidate']}")

    def test_probable_uip_primary(self, differential_engine):
        """Test: probable_uip syndrome → primary candidate = 'probable_uip_pattern'."""
        current_findings = {
            'reticulation',
            'traction_bronchiectasis',
            'subpleural_distribution',
            'basal_predominance'
        }
        detected_syndromes = ['probable_uip']

        result = differential_engine.generate_differential(
            current_findings, detected_syndromes
        )

        assert result['primary_candidate'] == 'probable_uip_pattern'
        print(f"✓ Scenario 2 (probable_uip): primary={result['primary_candidate']}")

    def test_indeterminate_uip_primary(self, differential_engine):
        """Test: indeterminate_uip syndrome → primary candidate = 'indeterminate_uip_pattern'."""
        current_findings = {'reticulation'}
        detected_syndromes = ['indeterminate_uip']

        result = differential_engine.generate_differential(
            current_findings, detected_syndromes
        )

        assert result['primary_candidate'] == 'indeterminate_uip_pattern'
        print(f"✓ Scenario 3 (indeterminate_uip): primary={result['primary_candidate']}")

    def test_air_trapping_adds_fibrotic_hp(self, differential_engine):
        """Test: air_trapping with fibrotic pattern → fibrotic_hp in alternatives."""
        current_findings = {
            'reticulation',
            'traction_bronchiectasis',
            'air_trapping',
            'subpleural_distribution',
            'basal_predominance'
        }
        detected_syndromes = ['probable_uip']

        result = differential_engine.generate_differential(
            current_findings, detected_syndromes
        )

        # air_trapping with reticulation should suggest fibrotic_hp
        assert 'fibrotic_hp' in result['alternative_candidates']
        print(f"✓ Scenario 4 (air_trapping): "
              f"alternatives={result['alternative_candidates']}")

    def test_centrilobular_nodules_adds_fibrotic_hp(self, differential_engine):
        """Test: centrilobular_nodules with reticulation → fibrotic_hp in alternatives."""
        current_findings = {
            'reticulation',
            'centrilobular_nodules'
        }
        detected_syndromes = ['indeterminate_uip']

        result = differential_engine.generate_differential(
            current_findings, detected_syndromes
        )

        # Centrilobular nodules with reticulation suggest HP
        assert 'fibrotic_hp' in result['alternative_candidates']
        print(f"✓ Scenario 5 (centrilobular_nodules): "
              f"alternatives={result['alternative_candidates']}")

    def test_ground_glass_reticulation_no_honeycombing_adds_nsip(self, differential_engine):
        """Test: ground_glass + reticulation without honeycombing → fibrotic_nsip."""
        current_findings = {
            'ground_glass',
            'reticulation'
        }
        detected_syndromes = ['indeterminate_uip']

        result = differential_engine.generate_differential(
            current_findings, detected_syndromes
        )

        # Ground glass + reticulation without honeycombing suggests NSIP
        assert 'fibrotic_nsip' in result['alternative_candidates']
        print(f"✓ Scenario 6 (ground_glass+reticulation): "
              f"alternatives={result['alternative_candidates']}")


class TestDifferentialEngineLogic:
    """Test algorithm components."""

    def test_result_structure(self, differential_engine):
        """Verify result has correct structure."""
        current_findings = {'reticulation', 'honeycombing'}
        detected_syndromes = ['definite_uip']

        result = differential_engine.generate_differential(
            current_findings, detected_syndromes
        )

        # Check required fields
        assert 'primary_candidate' in result
        assert 'alternative_candidates' in result
        assert 'supporting_findings' in result
        assert 'conflicting_findings' in result
        assert 'recommended_checks' in result

        # Check types
        assert isinstance(result['primary_candidate'], str) or \
               result['primary_candidate'] is None
        assert isinstance(result['alternative_candidates'], list)
        assert isinstance(result['supporting_findings'], dict)
        assert isinstance(result['conflicting_findings'], dict)
        assert isinstance(result['recommended_checks'], list)

    def test_no_percentages_in_output(self, differential_engine):
        """Test: Output contains no percentages."""
        current_findings = {
            'reticulation',
            'traction_bronchiectasis',
            'honeycombing'
        }
        detected_syndromes = ['definite_uip']

        result = differential_engine.generate_differential(
            current_findings, detected_syndromes
        )

        # Convert entire result to string and check for percentage signs
        result_str = str(result)
        assert '%' not in result_str, "Result should not contain percentage signs"

        # Check recommendations specifically
        for rec in result['recommended_checks']:
            assert '%' not in rec

        print("✓ Output contains no percentages")

    def test_supporting_findings_analysis(self, differential_engine):
        """Verify supporting findings are correctly identified."""
        current_findings = {
            'reticulation',
            'traction_bronchiectasis',
            'honeycombing',
            'subpleural_distribution'
        }
        detected_syndromes = ['definite_uip']

        result = differential_engine.generate_differential(
            current_findings, detected_syndromes
        )

        # UIP should have supporting findings from current_findings
        uip_supporting = result['supporting_findings'].get('uip', [])
        assert 'reticulation' in uip_supporting
        assert 'honeycombing' in uip_supporting
        assert 'traction_bronchiectasis' in uip_supporting

    def test_conflicting_findings_analysis(self, differential_engine):
        """Verify conflicting findings are correctly identified."""
        current_findings = {
            'reticulation',
            'traction_bronchiectasis',
            'honeycombing',
            'extensive_air_trapping'  # Conflicting for UIP
        }
        detected_syndromes = ['definite_uip']

        result = differential_engine.generate_differential(
            current_findings, detected_syndromes
        )

        # UIP should identify extensive_air_trapping as conflicting
        uip_conflicting = result['conflicting_findings'].get('uip', [])
        assert 'extensive_air_trapping' in uip_conflicting

    def test_empty_findings(self, differential_engine):
        """Verify behavior with no findings."""
        result = differential_engine.generate_differential(set(), [])

        assert result['primary_candidate'] is None
        assert isinstance(result['alternative_candidates'], list)


class TestDifferentialEngineIntegration:
    """Integration tests simulating realistic workflows."""

    def test_uip_confirmation_workflow(self, differential_engine):
        """Simulate progressive confirmation of UIP diagnosis."""
        # Stage 1: Indeterminate
        findings_1 = {'reticulation'}
        syndromes_1 = ['indeterminate_uip']
        result_1 = differential_engine.generate_differential(findings_1, syndromes_1)
        print(f"Stage 1: primary={result_1['primary_candidate']}")
        assert result_1['primary_candidate'] == 'indeterminate_uip_pattern'

        # Stage 2: Probable
        findings_2 = {
            'reticulation',
            'traction_bronchiectasis',
            'subpleural_distribution',
            'basal_predominance'
        }
        syndromes_2 = ['probable_uip']
        result_2 = differential_engine.generate_differential(findings_2, syndromes_2)
        print(f"Stage 2: primary={result_2['primary_candidate']}")
        assert result_2['primary_candidate'] == 'probable_uip_pattern'

        # Stage 3: Definite
        findings_3 = findings_2 | {'honeycombing'}
        syndromes_3 = ['definite_uip']
        result_3 = differential_engine.generate_differential(findings_3, syndromes_3)
        print(f"Stage 3: primary={result_3['primary_candidate']}")
        assert result_3['primary_candidate'] == 'uip'

        print("✓ UIP confirmation workflow complete")

    def test_hp_alternative_detection(self, differential_engine):
        """Test detection of HP as alternative diagnosis."""
        current_findings = {
            'reticulation',
            'air_trapping',
            'centrilobular_nodules',
            'ground_glass'
        }
        syndromes = ['indeterminate_uip']

        result = differential_engine.generate_differential(
            current_findings, syndromes
        )

        # Should suggest HP as alternative
        assert 'fibrotic_hp' in result['alternative_candidates']
        print(f"✓ HP detection: alternatives={result['alternative_candidates']}")

    def test_multiple_alternatives(self, differential_engine):
        """Test scenario with multiple alternative diagnoses."""
        current_findings = {
            'reticulation',
            'ground_glass',
            'air_trapping',
            'traction_bronchiectasis'
        }
        syndromes = ['probable_uip']

        result = differential_engine.generate_differential(
            current_findings, syndromes
        )

        # Could suggest both HP and NSIP
        alternatives = result['alternative_candidates']
        # NSIP should be suggested (reticulation + ground_glass, no honeycombing)
        # HP should be suggested (air_trapping + reticulation)
        assert len(alternatives) >= 1
        print(f"✓ Multiple alternatives: {alternatives}")


class TestDifferentialEngineEdgeCases:
    """Test edge cases and boundary conditions."""

    def test_no_syndromes_no_findings(self, differential_engine):
        """Verify behavior when nothing detected."""
        result = differential_engine.generate_differential(set(), [])

        assert result['primary_candidate'] is None
        # Could still have alternatives based on minimal findings
        assert isinstance(result['alternative_candidates'], list)

    def test_synopsis_priority(self, differential_engine):
        """Verify syndrome priority: definite > probable > indeterminate."""
        findings = {
            'reticulation',
            'traction_bronchiectasis',
            'honeycombing',
            'subpleural_distribution',
            'basal_predominance'
        }

        # If multiple syndromes detected, definite_uip should win
        syndromes = ['indeterminate_uip', 'probable_uip', 'definite_uip']
        result = differential_engine.generate_differential(findings, syndromes)

        assert result['primary_candidate'] == 'uip'

    def test_result_is_clean_string(self, differential_engine):
        """Verify primary_candidate is clean string without special characters."""
        result = differential_engine.generate_differential(
            {'reticulation', 'honeycombing'},
            ['definite_uip']
        )

        primary = result['primary_candidate']
        # Should be valid identifier
        assert re.match(r'^[a-z_]+$', primary), \
            f"Primary candidate should be clean identifier, got: {primary}"


class TestUIPSubstitutionWithLocationContext:
    """Test UIP substitution logic with location context (SPRINT 13C)."""

    def test_unilateral_honeycombing_substitutes_to_localized_scarring(self, differential_engine):
        """Test: Unilateral honeycombing with probable_uip → localized_scarring."""
        findings = {
            'honeycombing',
            'traction_bronchiectasis',
            'reticulation'
        }
        syndromes = ['probable_uip']

        # Left-sided only
        location_context = {
            'laterality': 'left',
            'extent': 'diffuse',
            'cranio_caudal': 'lower'
        }

        result = differential_engine.generate_differential(findings, syndromes, location_context=location_context)

        assert result['primary_candidate'] == 'localized_scarring', \
            f"Unilateral honeycombing should substitute probable_uip with localized_scarring, got {result['primary_candidate']}"

    def test_focal_honeycombing_substitutes_to_localized_scarring(self, differential_engine):
        """Test: Focal honeycombing with probable_uip → localized_scarring."""
        findings = {
            'honeycombing',
            'traction_bronchiectasis',
            'reticulation'
        }
        syndromes = ['probable_uip']

        # Focal extent
        location_context = {
            'laterality': 'bilateral',
            'extent': 'focal',
            'cranio_caudal': 'lower'
        }

        result = differential_engine.generate_differential(findings, syndromes, location_context=location_context)

        assert result['primary_candidate'] == 'localized_scarring', \
            f"Focal honeycombing should substitute probable_uip with localized_scarring, got {result['primary_candidate']}"

    def test_upper_lobe_honeycombing_substitutes_to_fibrotic_hp(self, differential_engine):
        """Test: Upper lobe honeycombing with probable_uip → fibrotic_hp."""
        findings = {
            'honeycombing',
            'traction_bronchiectasis',
            'reticulation'
        }
        syndromes = ['probable_uip']

        # Upper lobe predominance
        location_context = {
            'laterality': 'bilateral',
            'extent': 'diffuse',
            'cranio_caudal': 'upper'
        }

        result = differential_engine.generate_differential(findings, syndromes, location_context=location_context)

        assert result['primary_candidate'] == 'fibrotic_hp', \
            f"Upper lobe honeycombing should substitute probable_uip with fibrotic_hp, got {result['primary_candidate']}"

    def test_air_trapping_honeycombing_substitutes_to_fibrotic_hp(self, differential_engine):
        """Test: Honeycombing with air_trapping → fibrotic_hp."""
        findings = {
            'honeycombing',
            'traction_bronchiectasis',
            'reticulation',
            'air_trapping'
        }
        syndromes = ['probable_uip']

        # Any location context
        location_context = {
            'laterality': 'bilateral',
            'extent': 'diffuse',
            'cranio_caudal': 'lower'
        }

        result = differential_engine.generate_differential(findings, syndromes, location_context=location_context)

        assert result['primary_candidate'] == 'fibrotic_hp', \
            f"Honeycombing with air_trapping should substitute probable_uip with fibrotic_hp, got {result['primary_candidate']}"

    def test_mosaic_attenuation_honeycombing_substitutes_to_fibrotic_hp(self, differential_engine):
        """Test: Honeycombing with mosaic_attenuation → fibrotic_hp."""
        findings = {
            'honeycombing',
            'traction_bronchiectasis',
            'reticulation',
            'mosaic_attenuation'
        }
        syndromes = ['probable_uip']

        # Any location context
        location_context = {
            'laterality': 'bilateral',
            'extent': 'diffuse',
            'cranio_caudal': 'lower'
        }

        result = differential_engine.generate_differential(findings, syndromes, location_context=location_context)

        assert result['primary_candidate'] == 'fibrotic_hp', \
            f"Honeycombing with mosaic_attenuation should substitute probable_uip with fibrotic_hp, got {result['primary_candidate']}"

    def test_bilateral_lower_honeycombing_keeps_probable_uip(self, differential_engine):
        """Test: Bilateral lower honeycombing with proper distribution keeps probable_uip."""
        findings = {
            'honeycombing',
            'traction_bronchiectasis',
            'reticulation',
            'basal_predominance'
        }
        syndromes = ['probable_uip']

        # Typical UIP distribution: bilateral lower
        location_context = {
            'laterality': 'bilateral',
            'extent': 'diffuse',
            'cranio_caudal': 'lower'
        }

        result = differential_engine.generate_differential(findings, syndromes, location_context=location_context)

        # Should NOT substitute - typical UIP distribution
        assert result['primary_candidate'] == 'probable_uip_pattern', \
            f"Bilateral lower honeycombing should keep probable_uip_pattern, got {result['primary_candidate']}"

    def test_backward_compatibility_no_location_context(self, differential_engine):
        """Test: generate_differential works without location_context (backward compatibility)."""
        findings = {
            'honeycombing',
            'traction_bronchiectasis',
            'reticulation'
        }
        syndromes = ['probable_uip']

        # No location context - should use default (None) and not substitute
        result = differential_engine.generate_differential(findings, syndromes)

        assert result is not None
        assert result['primary_candidate'] is not None

    def test_structured_finding_location_extraction_upper_lobe(self, differential_engine):
        """Test: Extraction from structured_finding.location when location_context is None."""
        findings = {
            'honeycombing',
            'traction_bronchiectasis',
            'reticulation'
        }
        syndromes = ['probable_uip']

        # Mock structured finding with location
        class MockStructuredFinding:
            def __init__(self):
                self.location = 'right-upper'

        structured_finding = MockStructuredFinding()

        result = differential_engine.generate_differential(findings, syndromes, location_context=None, structured_finding=structured_finding)

        assert result['primary_candidate'] == 'fibrotic_hp', \
            f"Should extract 'upper' from 'right-upper' and substitute with fibrotic_hp, got {result['primary_candidate']}"

    def test_structured_finding_location_extraction_unilateral(self, differential_engine):
        """Test: Extraction from structured_finding.location detects unilateral."""
        findings = {
            'honeycombing',
            'traction_bronchiectasis',
            'reticulation'
        }
        syndromes = ['probable_uip']

        # Mock structured finding with location
        class MockStructuredFinding:
            def __init__(self):
                self.location = 'left-lower'

        structured_finding = MockStructuredFinding()

        result = differential_engine.generate_differential(findings, syndromes, location_context=None, structured_finding=structured_finding)

        # Left (unilateral/single-sided) should substitute with localized_scarring
        assert result['primary_candidate'] == 'localized_scarring', \
            f"Should extract unilateral from 'left-lower' and substitute with localized_scarring, got {result['primary_candidate']}"


def test_differential_engine_initialization():
    """Verify Differential Engine initializes correctly."""
    engine = DifferentialEngine()

    assert engine is not None
    assert len(engine.diagnoses) == 14  # Updated: added post_inflammatory_fibrosis, residual_fibrotic_changes, localized_scarring
    diagnoses = engine.list_diagnoses()
    assert len(diagnoses) == 14
    print(f"✓ Initialized with {len(diagnoses)} diagnoses: {diagnoses}")


if __name__ == "__main__":
    # Run with: pytest tests/test_differential_engine.py -v
    pytest.main([__file__, "-v", "-s"])
