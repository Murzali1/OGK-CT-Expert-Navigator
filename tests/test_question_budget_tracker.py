"""Tests for QuestionBudgetTracker - Multi-track question budget enforcement."""

import pytest
from src.core.question_budget_tracker import QuestionBudgetTracker, FindingComplexity


class TestQuestionBudgetTracker:
    """Test question budget tracking per finding."""

    def test_simple_pattern_budget(self):
        """Simple patterns get 3-question budget."""
        tracker = QuestionBudgetTracker()

        # Pleural effusion is simple
        budget = tracker.get_budget("pleural_effusion")
        assert budget == 3, f"Expected 3-question budget for pleural_effusion, got {budget}"

    def test_intermediate_pattern_budget(self):
        """Intermediate patterns get 5-question budget."""
        tracker = QuestionBudgetTracker()

        # Nodule is intermediate
        budget = tracker.get_budget("nodule")
        assert budget == 5, f"Expected 5-question budget for nodule, got {budget}"

    def test_complex_pattern_budget(self):
        """Complex patterns get 8-question budget."""
        tracker = QuestionBudgetTracker()

        # Honeycombing is complex
        budget = tracker.get_budget("honeycombing")
        assert budget == 8, f"Expected 8-question budget for honeycombing, got {budget}"

    def test_increment_and_track_questions(self):
        """Track number of questions asked per finding."""
        tracker = QuestionBudgetTracker()

        finding_id = "finding_001"

        # Initially 0 questions
        assert tracker.get_questions_asked(finding_id) == 0

        # Ask 3 questions
        tracker.increment_questions(finding_id)
        assert tracker.get_questions_asked(finding_id) == 1

        tracker.increment_questions(finding_id)
        tracker.increment_questions(finding_id)
        assert tracker.get_questions_asked(finding_id) == 3

    def test_budget_exhaustion_detection(self):
        """Detect when question budget exhausted."""
        tracker = QuestionBudgetTracker()

        finding_id = "finding_001"

        # Pleural effusion: 3-question budget
        assert not tracker.is_budget_exhausted(finding_id, "pleural_effusion")

        # Ask 3 questions
        for _ in range(3):
            tracker.increment_questions(finding_id)

        # Budget should be exhausted
        assert tracker.is_budget_exhausted(finding_id, "pleural_effusion")

    def test_multiple_independent_findings(self):
        """Each finding tracks questions independently."""
        tracker = QuestionBudgetTracker()

        finding_1 = "finding_001"
        finding_2 = "finding_002"

        # Finding 1: ask 2 questions
        tracker.increment_questions(finding_1)
        tracker.increment_questions(finding_1)

        # Finding 2: ask 5 questions
        for _ in range(5):
            tracker.increment_questions(finding_2)

        # Verify independent tracking
        assert tracker.get_questions_asked(finding_1) == 2
        assert tracker.get_questions_asked(finding_2) == 5

        # Finding 1 not exhausted (simple = 3 max)
        assert not tracker.is_budget_exhausted(finding_1, "pleural_effusion")

        # Finding 2 might be exhausted depending on pattern
        nodule_exhausted = tracker.is_budget_exhausted(finding_2, "nodule")
        assert nodule_exhausted  # nodule=5 questions, asked 5

    def test_mark_complete(self):
        """Mark finding as complete."""
        tracker = QuestionBudgetTracker()

        finding_id = "finding_001"

        assert not tracker.is_complete(finding_id)

        tracker.mark_complete(finding_id, reason="sufficiency_reached")

        assert tracker.is_complete(finding_id)

    def test_get_status(self):
        """Get complete status for a finding."""
        tracker = QuestionBudgetTracker()

        finding_id = "finding_001"

        # Ask 2 questions for consolidation
        tracker.increment_questions(finding_id)
        tracker.increment_questions(finding_id)

        status = tracker.get_status(finding_id, "consolidation")

        assert status["finding_id"] == finding_id
        assert status["pattern"] == "consolidation"
        assert status["questions_asked"] == 2
        assert status["budget"] == 3  # simple pattern
        assert status["is_exhausted"] is False
        assert status["is_complete"] is False
        assert status["remaining_questions"] == 1
        assert status["status"] == "active"

    def test_get_status_when_complete(self):
        """Get status of completed finding."""
        tracker = QuestionBudgetTracker()

        finding_id = "finding_001"
        tracker.mark_complete(finding_id)

        status = tracker.get_status(finding_id, "honeycombing")

        assert status["is_complete"] is True
        assert status["status"] == "complete"

    def test_reset(self):
        """Reset tracker for new session."""
        tracker = QuestionBudgetTracker()

        # Add some state
        tracker.increment_questions("finding_001")
        tracker.mark_complete("finding_001")

        # Verify state exists
        assert tracker.get_questions_asked("finding_001") == 1
        assert tracker.is_complete("finding_001")

        # Reset
        tracker.reset()

        # Verify state cleared
        assert tracker.get_questions_asked("finding_001") == 0
        assert not tracker.is_complete("finding_001")


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
