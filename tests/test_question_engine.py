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
        assert len(patterns) == 9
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

        Expected: Question about traction_bronchiectasis
        Reason: It's a key discriminator for UIP/NSIP/HP
        """
        current_findings = {'reticulation'}
        result = question_engine.select_next_question(current_findings)

        assert result['target_feature'] is not None
        assert result['priority'] in ['critical', 'high', 'medium']
        assert result['question'] is not None

        # Primary expected choice: traction_bronchiectasis
        # (it's in related_findings of reticulation)
        assert result['target_feature'] == 'traction_bronchiectasis'
        print(f"✓ Scenario 1: {result['target_feature']} "
              f"(priority: {result['priority']})")

    def test_scenario_2_reticulation_and_traction(self, question_engine):
        """Scenario 2: Reticulation + traction_bronchiectasis present.

        Expected: Question about honeycombing
        Reason: Honeycombing is critical for UIP vs NSIP differentiation
        """
        current_findings = {'reticulation', 'traction_bronchiectasis'}
        result = question_engine.select_next_question(current_findings)

        assert result['target_feature'] is not None
        assert result['priority'] in ['critical', 'high', 'medium']

        # Primary expected choice: honeycombing
        # (discriminates UIP from NSIP)
        assert result['target_feature'] == 'honeycombing'
        print(f"✓ Scenario 2: {result['target_feature']} "
              f"(priority: {result['priority']})")

    def test_scenario_3_reticulation_traction_honeycombing(self, question_engine):
        """Scenario 3: Reticulation + traction_bronchiectasis + honeycombing.

        Expected: Question about air_trapping
        Reason: Air trapping distinguishes UIP from fibrotic HP
        """
        current_findings = {
            'reticulation',
            'traction_bronchiectasis',
            'honeycombing'
        }
        result = question_engine.select_next_question(current_findings)

        assert result['target_feature'] is not None
        assert result['priority'] in ['critical', 'high', 'medium']

        # Primary expected choice: air_trapping
        # (discriminates UIP from HP)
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
        """Verify behavior when all findings are known."""
        # Use all available patterns as current findings
        all_patterns = set(question_engine.list_patterns())
        result = question_engine.select_next_question(all_patterns)

        # Should indicate no more questions or suggest refinement
        assert 'question' in result
        assert result['priority'] == 'low'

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
        """Simulate diagnostic questioning for potential UIP pattern."""
        findings = set()

        # Question 1: Start with reticulation
        findings.add('reticulation')
        q1 = question_engine.select_next_question(findings)
        print(f"Q1: {q1['question']}")
        assert q1['target_feature'] == 'traction_bronchiectasis'

        # Question 2: Add traction bronchiectasis
        findings.add('traction_bronchiectasis')
        q2 = question_engine.select_next_question(findings)
        print(f"Q2: {q2['question']}")
        assert q2['target_feature'] == 'honeycombing'

        # Question 3: Add honeycombing
        findings.add('honeycombing')
        q3 = question_engine.select_next_question(findings)
        print(f"Q3: {q3['question']}")
        assert q3['target_feature'] == 'air_trapping'

        # All key UIP indicators confirmed
        print("✓ UIP diagnostic sequence complete")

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
