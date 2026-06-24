"""Tests for FindingCompletionDetector - Clinical sufficiency detection."""

import pytest
from src.core.finding_completion_detector import FindingCompletionDetector


class TestFindingCompletionDetector:
    """Test clinical sufficiency detection based on characteristics count."""

    @pytest.fixture
    def detector(self):
        """Create detector instance."""
        return FindingCompletionDetector()

    def test_ground_glass_sufficient_with_min_characteristics(self, detector):
        """Ground glass sufficient when 2+ characteristics answered (min for intermediate)."""
        characteristics = {
            "distribution": {"status": "present", "value": "central"},
            "consolidation": {"status": "absent"},
            "air_bronchogram": {"status": "absent"},
        }

        status = detector.get_completion_status("ground_glass", characteristics)

        assert status["is_sufficient"] is True
        assert status["confidence"] >= 0.75
        assert status["characteristics_answered"] >= 2
        assert status["recommendation"] == "COMPLETE"

    def test_ground_glass_insufficient_single_characteristic(self, detector):
        """Ground glass insufficient with only 1 characteristic answered."""
        characteristics = {
            "distribution": {"status": "present", "value": "central"},
        }

        status = detector.get_completion_status("ground_glass", characteristics)

        assert status["is_sufficient"] is False
        assert status["characteristics_answered"] == 1
        assert status["min_characteristics_required"] == 2
        assert status["recommendation"] == "CONTINUE"

    def test_honeycombing_sufficient_with_five_characteristics(self, detector):
        """Honeycombing sufficient when 5+ characteristics answered (min for complex)."""
        characteristics = {
            "distribution": {"status": "present", "value": "subpleural"},
            "basal": {"status": "present"},
            "subpleural": {"status": "present"},
            "traction_bronchiectasis": {"status": "present"},
            "reticulation": {"status": "present"},
        }

        status = detector.get_completion_status("honeycombing", characteristics)

        assert status["is_sufficient"] is True
        assert status["confidence"] >= 0.80
        assert status["characteristics_answered"] >= 5
        assert status["recommendation"] == "COMPLETE"

    def test_honeycombing_insufficient_with_two_characteristics(self, detector):
        """Honeycombing insufficient with only 2 characteristics (needs 5)."""
        characteristics = {
            "distribution": {"status": "present", "value": "subpleural"},
            "basal": {"status": "present"},
        }

        status = detector.get_completion_status("honeycombing", characteristics)

        assert status["is_sufficient"] is False
        assert status["characteristics_answered"] == 2
        assert status["min_characteristics_required"] == 5
        assert status["required_met"] is False
        assert status["recommendation"] == "CONTINUE"

    def test_consolidation_sufficient_with_min_characteristics(self, detector):
        """Consolidation (intermediate) sufficient with 2 characteristics."""
        characteristics = {
            "distribution": {"status": "present", "value": "lobar"},
            "extent": {"status": "present", "value": "extensive"},
        }

        status = detector.get_completion_status("consolidation", characteristics)

        assert status["is_sufficient"] is True
        assert status["recommendation"] == "COMPLETE"

    def test_pleural_effusion_simple_sufficient(self, detector):
        """Pleural effusion (simple) sufficient with 2 characteristics."""
        characteristics = {
            "size": {"status": "present", "value": "moderate"},
            "location": {"status": "present", "value": "right"},
        }

        status = detector.get_completion_status("pleural_effusion", characteristics)

        assert status["is_sufficient"] is True
        assert status["confidence"] >= 0.70

    def test_confidence_bonus_for_extra_characteristics(self, detector):
        """Confidence increases with additional characteristics beyond minimum."""
        # Honeycombing minimum = 5
        minimal = {
            "char1": {"status": "present"},
            "char2": {"status": "absent"},
            "char3": {"status": "present"},
            "char4": {"status": "absent"},
            "char5": {"status": "present"},
        }

        enhanced = {
            "char1": {"status": "present"},
            "char2": {"status": "absent"},
            "char3": {"status": "present"},
            "char4": {"status": "absent"},
            "char5": {"status": "present"},
            "char6": {"status": "present"},
            "char7": {"status": "present"},
        }

        min_status = detector.get_completion_status("honeycombing", minimal)
        enh_status = detector.get_completion_status("honeycombing", enhanced)

        # Both should be sufficient but enhanced should have higher confidence
        assert min_status["is_sufficient"] is True
        assert enh_status["is_sufficient"] is True
        assert enh_status["confidence"] >= min_status["confidence"]

    def test_pattern_with_no_answered_low_confidence(self, detector):
        """Pattern with no characteristics answered gets low confidence."""
        characteristics = {}

        status = detector.get_completion_status("ground_glass", characteristics)

        assert status["is_sufficient"] is False
        assert status["confidence"] < 0.5

    def test_confidence_threshold_varies_by_pattern(self, detector):
        """Different patterns have different confidence thresholds."""
        ground_glass_threshold = detector.get_confidence_threshold("ground_glass")
        honey_threshold = detector.get_confidence_threshold("honeycombing")
        simple_threshold = detector.get_confidence_threshold("pleural_effusion")

        # Complex patterns should have higher threshold
        assert honey_threshold == 0.80
        assert ground_glass_threshold == 0.75
        assert simple_threshold == 0.70

    def test_characteristics_count_only_present_absent(self, detector):
        """Only characteristics with present/absent status count as answered."""
        characteristics = {
            "answer1": {"status": "present", "value": "central"},
            "answer2": {"status": "absent"},
            "uncertain_field": {"status": "uncertain"},  # Should NOT count
            "unanswered_field": {},  # No status, should NOT count
        }

        status = detector.get_completion_status("ground_glass", characteristics)

        # Should count only answer1 and answer2
        assert status["characteristics_answered"] == 2

    def test_unknown_pattern_uses_defaults(self, detector):
        """Unknown patterns fall back to default rules."""
        characteristics = {
            "characteristic1": {"status": "present"},
        }

        status = detector.get_completion_status("unknown_pattern", characteristics)

        # Default: min=1, threshold=0.65
        assert status["is_sufficient"] is True  # 1 answered >= 1 min
        assert status["min_characteristics_required"] == 1
        assert status["threshold"] == 0.65


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
