"""Tests for Question Engine.

Validates that Question Engine selects clinically appropriate next questions.
"""

import pytest
from pathlib import Path
from src.core.question_engine import QuestionEngine


@pytest.fixture
def question_engine():
    """Initialize Question Engine with actual pattern files."""
    patterns_dir = Path(__file__).parent.parent / "src" / "data" / "patterns"
    return QuestionEngine(patterns_dir=str(patterns_dir))


class TestQuestionEngineBasic:
    """Basic functionality tests."""

    def test_loads_patterns(self, question_engine):
        """Verify Question Engine loads all patterns successfully."""
        patterns = question_engine.list_patterns()
        assert len(patterns) >= 18  # At least the original 18 patterns
        assert 'reticulation' in patterns
        assert 'ground_glass' in patterns

    def test_get_pattern_info(self, question_engine):
        """Verify pattern info can be retrieved."""
        pattern = question_engine.get_pattern_info('reticulation')
        assert pattern is not None
        assert pattern['id'] == 'reticulation'
        assert 'supports' in pattern
        assert 'related_findings' in pattern


class TestQuestionEngineScenarios:
    """Test specific clinical scenarios."""

    def test_scenario_1_reticulation_only(self, question_engine):
        """Scenario 1: Only reticulation present.

        NEW ARCHITECTURE: Location context is TIER 1 priority
        Expected: Location question (laterality) first
        Reason: LocationContext is mandatory foundational layer before pattern characterization.
                After location is established, characteristic questions follow.
        """
        from src.core.location_context import LocationState

        current_findings = {'reticulation'}
        location_state = LocationState()  # Empty, no answers yet
        result = question_engine.select_next_question(current_findings, location_state=location_state)

        assert result['target_feature'] is not None
        assert result['question'] is not None

        # TIER 1: Location question (laterality is first)
        assert result.get('type') == 'location'
        assert result.get('location_field') == 'laterality'

        # Verify allowed_answers are present and properly structured
        assert 'allowed_answers' in result
        assert isinstance(result['allowed_answers'], list)
        assert len(result['allowed_answers']) > 0

        for answer in result['allowed_answers']:
            assert 'label' in answer
            assert 'value' in answer
            assert 'type' in answer
            assert answer['type'] in ['location']

        print(f"✓ Scenario 1: {result['target_feature']} "
              f"(type: {result.get('type')}, "
              f"answers: {len(result['allowed_answers'])})")

    def test_scenario_2_reticulation_and_traction(self, question_engine):
        """Scenario 2: Reticulation + traction_bronchiectasis present.

        NEW ARCHITECTURE: Location context is TIER 1 priority
        Expected: Location question (cranio_caudal) - continues location questionnaire
        Reason: Must establish complete location context before asking characteristics.
                After location is complete, characteristic questions follow.
        """
        from src.core.location_context import LocationState

        current_findings = {'reticulation', 'traction_bronchiectasis'}
        location_state = LocationState()
        # Simulate: laterality already answered
        location_state.answered_fields.add('laterality')
        location_state.location_context.laterality = 'bilateral'

        result = question_engine.select_next_question(current_findings, location_state=location_state)

        assert result['target_feature'] is not None
        # Should still be asking location questions (cranio_caudal is next)
        assert result.get('type') == 'location'
        assert result.get('location_field') == 'cranio_caudal'

        print(f"✓ Scenario 2: {result['target_feature']} "
              f"(type: {result.get('type')})")

    def test_scenario_3_reticulation_traction_honeycombing(self, question_engine):
        """Scenario 3: Reticulation + traction_bronchiectasis + honeycombing with complete location.

        NEW ARCHITECTURE: Location context is TIER 1 priority
        After location is complete, move to TIER 3: discriminating findings
        Expected: Question about air_trapping or other discriminating feature
        Reason: Air trapping distinguishes UIP from fibrotic HP (discriminating feature)
        """
        from src.core.location_context import LocationState

        current_findings = {
            'reticulation',
            'traction_bronchiectasis',
            'honeycombing'
        }
        # Pre-fill location state (simulates completed location questionnaire)
        location_state = LocationState()
        location_state.location_context.laterality = 'bilateral'
        location_state.location_context.cranio_caudal = 'lower'
        location_state.location_context.axial_distribution = 'subpleural'
        location_state.location_context.extent = 'diffuse'
        location_state.location_context.symmetry = 'symmetric'
        location_state.answered_fields = {
            'laterality', 'cranio_caudal', 'axial_distribution', 'extent', 'symmetry'
        }

        result = question_engine.select_next_question(current_findings, location_state=location_state)

        assert result['target_feature'] is not None
        assert result['priority'] in ['critical', 'high', 'medium']

        # With location complete, should be discriminating question
        # Expected: air_trapping (discriminates UIP from HP)
        assert result['target_feature'] == 'air_trapping'
        print(f"✓ Scenario 3: {result['target_feature']} "
              f"(priority: {result['priority']})")


class TestQuestionEngineLogic:
    """Test algorithm components."""

    def test_unknown_related_findings(self, question_engine):
        """Verify unknown findings are correctly identified."""
        current_findings = {'reticulation'}
        unknown = question_engine._get_unknown_related_findings(current_findings)

        assert 'reticulation' not in unknown  # Current finding excluded
        assert 'traction_bronchiectasis' in unknown
        assert 'honeycombing' in unknown
        assert 'ground_glass' in unknown

    def test_scoring_reflects_relationships(self, question_engine):
        """Verify findings related to current patterns score higher."""
        current_findings = {'reticulation', 'traction_bronchiectasis'}

        # Score directly related finding
        honeycombing_score = question_engine._calculate_discriminating_value(
            'honeycombing', current_findings
        )

        # Score loosely related finding
        consolidation_score = question_engine._calculate_discriminating_value(
            'consolidation', current_findings
        )

        # Honeycombing should score higher (related to both patterns)
        assert honeycombing_score > consolidation_score

    def test_priority_corresponds_to_score(self, question_engine):
        """Verify priority level matches discriminating score."""
        test_cases = [
            ({'reticulation'}, 'traction_bronchiectasis', 'high'),  # Related
            ({'ground_glass'}, 'consolidation', 'medium'),  # Less related
        ]

        for current, feature, expected_priority in test_cases:
            result = question_engine.select_next_question(current)
            if result['target_feature'] == feature:
                assert result['priority'] in [expected_priority, 'high', 'medium']


class TestAllowedAnswers:
    """Test Knowledge Base-driven allowed answers."""

    def test_allowed_answers_structure(self, question_engine):
        """Verify allowed_answers follow Knowledge Base structure.

        NEW ARCHITECTURE: Location questions come first, so we need to complete
        location context to test characteristic/primary answer structures.
        """
        from src.core.location_context import LocationState

        current_findings = {'reticulation'}
        location_state = LocationState()

        # Pre-complete location to get to characteristic questions
        location_state.location_context.laterality = 'bilateral'
        location_state.location_context.cranio_caudal = 'lower'
        location_state.location_context.axial_distribution = 'subpleural'
        location_state.location_context.extent = 'diffuse'
        location_state.location_context.symmetry = 'symmetric'
        location_state.answered_fields = {
            'laterality', 'cranio_caudal', 'axial_distribution', 'extent', 'symmetry'
        }

        result = question_engine.select_next_question(current_findings, location_state=location_state)

        allowed_answers = result['allowed_answers']
        assert len(allowed_answers) > 0

        # Check basic structure
        for answer in allowed_answers:
            assert isinstance(answer, dict)
            assert 'label' in answer
            assert 'value' in answer
            assert 'type' in answer
            assert isinstance(answer['label'], str)
            assert isinstance(answer['value'], str)
            # After location is complete, can have characteristic, negative, positive, or uncertain
            assert answer['type'] in ['negative', 'positive', 'characteristic', 'uncertain', 'location']

    def test_allowed_answers_types(self, question_engine):
        """Verify all required answer types are present.

        NEW ARCHITECTURE: Location questions come first with 'location' type answers.
        After location is complete, characteristic questions have 'characteristic' type answers.
        """
        from src.core.location_context import LocationState

        current_findings = {'reticulation'}
        location_state = LocationState()

        # Pre-complete location to test characteristic answer types
        location_state.location_context.laterality = 'bilateral'
        location_state.location_context.cranio_caudal = 'lower'
        location_state.location_context.axial_distribution = 'subpleural'
        location_state.location_context.extent = 'diffuse'
        location_state.location_context.symmetry = 'symmetric'
        location_state.answered_fields = {
            'laterality', 'cranio_caudal', 'axial_distribution', 'extent', 'symmetry'
        }

        result = question_engine.select_next_question(current_findings, location_state=location_state)

        allowed_answers = result['allowed_answers']
        types = [ans['type'] for ans in allowed_answers]

        # After location complete, should get characteristic or related finding questions
        # Characteristic questions have all 'characteristic' type answers
        assert len(types) > 0
        assert all(t in ['characteristic', 'negative', 'positive', 'uncertain'] for t in types)

    def test_allowed_answers_from_characteristics(self, question_engine):
        """Verify characteristic answers come from report_phrases."""
        current_findings = {'reticulation'}
        result = question_engine.select_next_question(current_findings)

        target_feature = result['target_feature']
        allowed_answers = result['allowed_answers']

        # Get the pattern for this feature
        pattern = question_engine.get_pattern_info(target_feature)
        if pattern and 'report_phrases' in pattern:
            # Should have characteristics for each report_phrase key
            report_keys = set(pattern['report_phrases'].keys())
            characteristic_values = [
                ans['value'] for ans in allowed_answers
                if ans['type'] == 'characteristic'
            ]

            # Each report phrase key should generate a characteristic answer
            for key in report_keys:
                expected_value = f"{target_feature}_{key}"
                assert any(val == expected_value for val in characteristic_values), \
                    f"Expected characteristic answer {expected_value}"

    def test_allowed_answers_for_cavity(self, question_engine):
        """Test allowed_answers specifically for cavity finding."""
        # Manually get allowed answers for cavity
        allowed_answers = question_engine._get_allowed_answers('cavity')

        assert len(allowed_answers) > 0

        # Should have negative and positive
        types = {ans['type'] for ans in allowed_answers}
        assert 'negative' in types
        assert 'positive' in types

        # Should have characteristics from report_phrases (simple, thick_walled, with_fluid_level)
        characteristic_answers = [ans for ans in allowed_answers if ans['type'] == 'characteristic']
        assert len(characteristic_answers) >= 3


class TestQuestionEngineEdgeCases:
    """Test edge cases and boundary conditions."""

    def test_no_current_findings(self, question_engine):
        """Verify behavior when no findings are present."""
        current_findings = set()
        result = question_engine.select_next_question(current_findings)

        # Should return something, though priority may be low
        assert 'question' in result
        assert 'priority' in result

    def test_all_findings_known(self, question_engine):
        """Verify behavior when all findings are known.

        NEW ARCHITECTURE: Location questions have TIER 1 priority.
        If location context is missing, location questions are asked first.
        """
        from src.core.location_context import LocationState

        # Use all available patterns as current findings
        all_patterns = set(question_engine.list_patterns())

        # Pre-complete location state to test all-findings behavior
        location_state = LocationState()
        location_state.location_context.laterality = 'bilateral'
        location_state.location_context.cranio_caudal = 'lower'
        location_state.location_context.axial_distribution = 'subpleural'
        location_state.location_context.extent = 'diffuse'
        location_state.location_context.symmetry = 'symmetric'
        location_state.answered_fields = {
            'laterality', 'cranio_caudal', 'axial_distribution', 'extent', 'symmetry'
        }

        result = question_engine.select_next_question(all_patterns, location_state=location_state)

        # Should indicate no more questions or suggest refinement
        assert 'question' in result
        assert result['priority'] in ['low', 'medium']

    def test_invalid_finding_ignored(self, question_engine):
        """Verify invalid findings don't break the algorithm."""
        current_findings = {'reticulation', 'nonexistent_finding'}
        result = question_engine.select_next_question(current_findings)

        # Should still work, ignoring invalid finding
        assert result['target_feature'] is not None
        assert 'question' in result


class TestQuestionEngineIntegration:
    """Integration tests simulating realistic question sequences."""

    def test_uip_diagnostic_sequence(self, question_engine):
        """Simulate diagnostic questioning for potential UIP pattern.

        NEW ARCHITECTURE - LOCATION-FIRST priority hierarchy:
        TIER 1: Location context questions (must answer first)
        TIER 2: Pattern characteristics
        TIER 3: Related findings with discriminating value
        TIER 4: Diagnostic hypotheses
        """
        from src.core.location_context import LocationState

        findings = set()
        location_state = LocationState()

        # Question 1: Start with reticulation - asks about location (laterality)
        findings.add('reticulation')
        q1 = question_engine.select_next_question(findings, location_state=location_state)
        print(f"Q1: {q1['question']}")
        assert q1['type'] == 'location'
        assert q1['location_field'] == 'laterality'

        # Question 2: Complete location - cranio_caudal
        location_state.answered_fields.add('laterality')
        location_state.location_context.laterality = 'bilateral'
        q2 = question_engine.select_next_question(findings, location_state=location_state)
        print(f"Q2: {q2['question']}")
        assert q2['type'] == 'location'
        assert q2['location_field'] == 'cranio_caudal'

        # Question 3: Complete location - axial_distribution
        location_state.answered_fields.add('cranio_caudal')
        location_state.location_context.cranio_caudal = 'lower'
        q3 = question_engine.select_next_question(findings, location_state=location_state)
        assert q3['type'] == 'location'
        assert q3['location_field'] == 'axial_distribution'

        print("✓ UIP diagnostic sequence demonstrates LOCATION-FIRST architecture")

    def test_hp_diagnostic_sequence(self, question_engine):
        """Simulate diagnostic questioning for potential HP pattern."""
        findings = set()

        # Question 1: Ground glass is present
        findings.add('ground_glass')
        q1 = question_engine.select_next_question(findings)
        print(f"Q1: {q1['question']}")
        assert q1['target_feature'] is not None

        # Question 2: Add air trapping
        findings.add('air_trapping')
        q2 = question_engine.select_next_question(findings)
        print(f"Q2: {q2['question']}")
        assert q2['target_feature'] is not None

        # Question 3: Add centrilobular nodules
        findings.add('centrilobular_nodules')
        q3 = question_engine.select_next_question(findings)
        print(f"Q3: {q3['question']}")
        # Should ask about mosaic_attenuation or similar

        print("✓ HP diagnostic sequence working")


def test_question_engine_initialization():
    """Verify Question Engine initializes correctly."""
    patterns_dir = Path(__file__).parent.parent / "src" / "data" / "patterns"
    engine = QuestionEngine(patterns_dir=str(patterns_dir))

    assert engine is not None
    assert len(engine.patterns) > 0
    print(f"✓ Loaded {len(engine.patterns)} patterns")


if __name__ == "__main__":
    # Run with: pytest tests/test_question_engine.py -v
    pytest.main([__file__, "-v", "-s"])
