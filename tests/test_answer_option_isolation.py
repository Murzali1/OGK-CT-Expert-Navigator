"""Tests for SPRINT 10: Strict answer option isolation by feature type.

Validates that allowed_answers are filtered correctly based on:
- Feature type (YES/NO vs location vs characteristic)
- Active finding pattern
- Target feature being asked
"""

import pytest
from pathlib import Path
from src.core.question_engine import QuestionEngine


@pytest.fixture
def question_engine():
    """Initialize Question Engine with actual patterns."""
    patterns_dir = Path(__file__).parent.parent / "src" / "data" / "patterns"
    return QuestionEngine(patterns_dir=str(patterns_dir))


class TestAnswerOptionIsolation:
    """Tests for answer option filtering by feature type."""

    def test_consolidation_question_has_only_yes_no_uncertain(self, question_engine):
        """RULE 1: Consolidation is a YES/NO feature, not location/characteristic."""
        answers = question_engine._get_allowed_answers('consolidation')

        # Extract labels and values
        answer_labels = [a['label'] for a in answers]
        answer_values = [a['value'] for a in answers]

        # Required answers
        assert 'Есть' in answer_labels
        assert 'Нет' in answer_labels
        assert 'Сомневаюсь' in answer_labels

        # Forbidden answers (location/clinical suspicion options)
        assert 'Bilateral' not in answer_labels
        assert 'Basic' not in answer_labels
        assert 'With Air Bronchogram' not in answer_labels
        assert 'With Cavitation' not in answer_labels
        assert 'Organizing Pneumonia' not in answer_labels
        assert 'Infectious' not in answer_labels

        # Check values too
        assert 'consolidation' in answer_values
        assert 'no_consolidation' in answer_values
        assert 'uncertain_consolidation' in answer_values

        # Forbidden values
        assert not any('bilateral' in v for v in answer_values)
        assert not any('basic' in v for v in answer_values)
        assert not any('organizing_pneumonia' in v for v in answer_values)

        assert len(answers) == 3, f"Expected 3 answers (yes/no/uncertain), got {len(answers)}: {answer_labels}"

    def test_cavity_question_has_only_yes_no_uncertain(self, question_engine):
        """Cavitation should follow same rule as consolidation."""
        answers = question_engine._get_allowed_answers('cavity')

        answer_labels = [a['label'] for a in answers]

        assert 'Есть' in answer_labels
        assert 'Нет' in answer_labels
        assert 'Сомневаюсь' in answer_labels

        # Should not include characteristics
        assert len(answers) == 3

    def test_honeycombing_question_has_only_yes_no_uncertain(self, question_engine):
        """Honeycombing is a YES/NO feature."""
        answers = question_engine._get_allowed_answers('honeycombing')

        answer_labels = [a['label'] for a in answers]

        assert 'Есть' in answer_labels
        assert 'Нет' in answer_labels
        assert 'Сомневаюсь' in answer_labels

        # Should not include characteristics
        assert len(answers) == 3

    def test_traction_bronchiectasis_question_has_only_yes_no_uncertain(self, question_engine):
        """Traction bronchiectasis is a YES/NO feature."""
        answers = question_engine._get_allowed_answers('traction_bronchiectasis')

        answer_labels = [a['label'] for a in answers]

        assert 'Есть' in answer_labels
        assert 'Нет' in answer_labels
        assert 'Сомневаюсь' in answer_labels

        # Should not include characteristics
        assert len(answers) == 3

    def test_location_feature_can_have_distribution_options(self, question_engine):
        """RULE 2: Distribution features should allow location options."""
        # Test basal_predominance which should allow location answers
        answers = question_engine._get_allowed_answers('basal_predominance')

        # Should have location options
        answer_labels = [a['label'] for a in answers]

        # Required: yes/no
        assert 'Есть' in answer_labels
        assert 'Нет' in answer_labels
        assert 'Сомневаюсь' in answer_labels

        # May have location options
        # (basal_predominance should allow focal/bilateral/etc)
        print(f"Basal predominance answers: {answer_labels}")

    def test_no_bilateral_in_consolidation_answers(self, question_engine):
        """Critical: Bilateral option must NOT appear in consolidation answers."""
        answers = question_engine._get_allowed_answers('consolidation')

        for answer in answers:
            label = answer['label'].lower()
            value = answer['value'].lower()

            # Bilateral should never appear
            assert 'bilateral' not in label, f"Found 'bilateral' in consolidation answer label: {answer['label']}"
            assert 'bilateral' not in value, f"Found 'bilateral' in consolidation answer value: {answer['value']}"

    def test_consolidation_answer_count_is_minimal(self, question_engine):
        """Consolidation should have exactly 3 answers: yes/no/uncertain."""
        answers = question_engine._get_allowed_answers('consolidation')
        assert len(answers) == 3, f"Expected 3, got {len(answers)}: {[a['label'] for a in answers]}"

    def test_all_yes_no_features_have_exactly_3_answers(self, question_engine):
        """All YES/NO features should have only yes/no/uncertain answers."""
        yes_no_features = [
            'consolidation', 'cavity', 'honeycombing', 'reticulation',
            'ground_glass', 'traction_bronchiectasis', 'air_trapping',
            'mosaic_attenuation', 'nodule', 'pleural_effusion',
            'pleural_thickening', 'lymphadenopathy', 'tree_in_bud',
            'centrilobular_nodules', 'architectural_distortion'
        ]

        for feature in yes_no_features:
            if feature in question_engine.patterns:
                answers = question_engine._get_allowed_answers(feature)
                answer_labels = [a['label'] for a in answers]

                # Must have exactly: Есть, Нет, Сомневаюсь
                assert 'Есть' in answer_labels, f"{feature}: missing 'Есть'"
                assert 'Нет' in answer_labels, f"{feature}: missing 'Нет'"
                assert 'Сомневаюсь' in answer_labels, f"{feature}: missing 'Сомневаюсь'"

                assert len(answers) == 3, (
                    f"{feature}: expected 3 answers, got {len(answers)}: {answer_labels}"
                )

    def test_answer_type_field_is_correct(self, question_engine):
        """Each answer should have correct type field."""
        answers = question_engine._get_allowed_answers('consolidation')

        type_map = {answer['label']: answer['type'] for answer in answers}

        assert type_map['Нет'] == 'negative'
        assert type_map['Есть'] == 'positive'
        assert type_map['Сомневаюсь'] == 'uncertain'

    def test_fallback_answers_are_minimal(self, question_engine):
        """Unknown features should get fallback: yes/no/uncertain."""
        answers = question_engine._get_fallback_answers('unknown_feature')

        answer_labels = [a['label'] for a in answers]

        assert 'Есть' in answer_labels
        assert 'Нет' in answer_labels
        assert 'Сомневаюсь' in answer_labels
        assert len(answers) == 3

    def test_is_location_distribution_feature_classifier(self, question_engine):
        """Test feature type classifier."""
        location_features = [
            'axial_distribution',
            'cranio_caudal',
            'extent',
            'symmetry',
            'bilateral_distribution',
            'basal_predominance',
        ]

        for feature in location_features:
            assert question_engine._is_location_distribution_feature(feature), (
                f"{feature} should be classified as location/distribution"
            )

        non_location_features = [
            'consolidation',
            'cavity',
            'honeycombing',
            'ground_glass',
        ]

        for feature in non_location_features:
            assert not question_engine._is_location_distribution_feature(feature), (
                f"{feature} should NOT be classified as location/distribution"
            )
