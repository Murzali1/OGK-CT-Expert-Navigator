"""Tests for ActiveFindingManager - Finding navigation and state tracking."""

import pytest
from src.core.active_finding_manager import ActiveFindingManager


class TestActiveFindingManager:
    """Test active finding management and navigation."""

    def test_add_first_finding_becomes_active(self):
        """First finding added automatically becomes active."""
        manager = ActiveFindingManager()

        manager.add_finding("f1", "honeycombing", {"region": "bilateral"})

        assert manager.get_active() == "f1"
        assert manager.get_active_pattern() == "honeycombing"

    def test_add_multiple_findings(self):
        """Add multiple findings, track all."""
        manager = ActiveFindingManager()

        manager.add_finding("f1", "honeycombing")
        manager.add_finding("f2", "cavity")
        manager.add_finding("f3", "ground_glass")

        assert manager.get_active() == "f1"
        status = manager.get_all_status()
        assert len(status) == 3
        assert status["f1"]["pattern"] == "honeycombing"
        assert status["f2"]["pattern"] == "cavity"
        assert status["f3"]["pattern"] == "ground_glass"

    def test_set_active_finding(self):
        """Switch active finding."""
        manager = ActiveFindingManager()

        manager.add_finding("f1", "honeycombing")
        manager.add_finding("f2", "cavity")

        assert manager.get_active() == "f1"

        manager.set_active("f2")

        assert manager.get_active() == "f2"
        assert manager.get_active_pattern() == "cavity"

    def test_increment_questions_on_active(self):
        """Track questions asked for active finding."""
        manager = ActiveFindingManager()

        manager.add_finding("f1", "cavity")
        manager.add_finding("f2", "ground_glass")

        # Ask questions about f1
        manager.increment_questions()
        manager.increment_questions()
        assert manager.get_questions_answered() == 2

        # Switch to f2
        manager.set_active("f2")

        # f2 should have 0 questions
        assert manager.get_questions_answered() == 0

        # Ask questions about f2
        manager.increment_questions()
        assert manager.get_questions_answered() == 1

        # f1 should still have 2
        assert manager.get_questions_answered("f1") == 2

    def test_question_tracking_per_finding(self):
        """Track specific questions asked for each finding."""
        manager = ActiveFindingManager()

        manager.add_finding("f1", "cavity")
        manager.add_finding("f2", "ground_glass")

        # Ask q1 and q2 for f1
        manager.mark_question_asked("q1")
        manager.mark_question_asked("q2")

        # Switch to f2, ask q3
        manager.set_active("f2")
        manager.mark_question_asked("q3")

        # Verify questions are tracked per finding
        assert manager.was_question_asked("q1", "f1")
        assert manager.was_question_asked("q2", "f1")
        assert not manager.was_question_asked("q3", "f1")

        assert not manager.was_question_asked("q1", "f2")
        assert manager.was_question_asked("q3", "f2")

    def test_mark_complete(self):
        """Mark finding as complete."""
        manager = ActiveFindingManager()

        manager.add_finding("f1", "cavity")
        manager.add_finding("f2", "ground_glass")

        assert not manager.is_complete("f1")

        manager.mark_complete("f1", reason="sufficiency_reached")

        assert manager.is_complete("f1")
        assert not manager.is_complete("f2")

    def test_mark_skipped(self):
        """Mark finding as skipped."""
        manager = ActiveFindingManager()

        manager.add_finding("f1", "cavity")
        manager.add_finding("f2", "ground_glass")

        manager.mark_skipped("f1", reason="radiologist_skip")

        status = manager.get_status("f1")
        assert status["state"] == "skipped"

    def test_get_next_incomplete(self):
        """Get next incomplete finding."""
        manager = ActiveFindingManager()

        manager.add_finding("f1", "honeycombing")
        manager.add_finding("f2", "cavity")
        manager.add_finding("f3", "ground_glass")

        # Initially f1
        assert manager.get_next_incomplete() == "f1"

        # Mark f1 complete
        manager.mark_complete("f1")

        # Next should be f2
        assert manager.get_next_incomplete() == "f2"

        # Mark f2 skipped
        manager.mark_skipped("f2")

        # Next should be f3
        assert manager.get_next_incomplete() == "f3"

        # Mark f3 complete
        manager.mark_complete("f3")

        # None remaining
        assert manager.get_next_incomplete() is None

    def test_has_incomplete_findings(self):
        """Check if incomplete findings remain."""
        manager = ActiveFindingManager()

        manager.add_finding("f1", "cavity")
        manager.add_finding("f2", "ground_glass")

        assert manager.has_incomplete_findings()

        manager.mark_complete("f1")
        assert manager.has_incomplete_findings()

        manager.mark_complete("f2")
        assert not manager.has_incomplete_findings()

    def test_is_active(self):
        """Check if finding is currently active."""
        manager = ActiveFindingManager()

        manager.add_finding("f1", "cavity")
        manager.add_finding("f2", "ground_glass")

        assert manager.is_active("f1")
        assert not manager.is_active("f2")

        manager.set_active("f2")

        assert not manager.is_active("f1")
        assert manager.is_active("f2")

    def test_get_active_status(self):
        """Get complete status of active finding."""
        manager = ActiveFindingManager()

        manager.add_finding("f1", "honeycombing", {"region": "bilateral"})
        manager.increment_questions()
        manager.increment_questions()

        status = manager.get_active_status()

        assert status["finding_id"] == "f1"
        assert status["is_active"] is True
        assert status["pattern"] == "honeycombing"
        assert status["questions_answered"] == 2

    def test_location_context_tracking(self):
        """Track location context per finding."""
        manager = ActiveFindingManager()

        loc1 = {"region": "bilateral", "lobe": "lower"}
        loc2 = {"region": "unilateral", "lobe": "upper"}

        manager.add_finding("f1", "honeycombing", loc1)
        manager.add_finding("f2", "cavity", loc2)

        assert manager.get_active_location_context() == loc1

        manager.set_active("f2")

        assert manager.get_active_location_context() == loc2

    def test_reset(self):
        """Reset manager for new session."""
        manager = ActiveFindingManager()

        manager.add_finding("f1", "cavity")
        manager.add_finding("f2", "ground_glass")
        manager.increment_questions()
        manager.mark_complete("f1")

        # Verify state exists
        assert manager.get_active() == "f1"
        assert manager.get_questions_answered() == 1
        assert manager.is_complete("f1")

        # Reset
        manager.reset()

        # Verify state cleared
        assert manager.get_active() is None
        assert manager.get_questions_answered() is None or manager.get_questions_answered() == 0
        assert not manager.is_complete("f1")
        assert len(manager.findings_order) == 0

    def test_cannot_set_active_to_nonexistent(self):
        """Cannot activate finding that doesn't exist."""
        manager = ActiveFindingManager()

        manager.add_finding("f1", "cavity")

        result = manager.set_active("f_nonexistent")

        assert result is False
        assert manager.get_active() == "f1"  # Still f1

    def test_cannot_activate_completed_finding(self):
        """Cannot re-activate a completed finding."""
        manager = ActiveFindingManager()

        manager.add_finding("f1", "cavity")
        manager.add_finding("f2", "ground_glass")

        # Switch to f2 first
        manager.set_active("f2")
        assert manager.get_active() == "f2"

        # Mark f2 complete
        manager.mark_complete("f2")

        # Try to reactivate f2 (which is now complete)
        result = manager.set_active("f2")

        assert result is False
        assert manager.get_active() == "f2"  # Still f2, no change

    def test_multiple_findings_independent_state(self):
        """Multiple findings maintain completely independent state."""
        manager = ActiveFindingManager()

        # Setup 3 findings
        manager.add_finding("uip", "honeycombing")
        manager.add_finding("cavity_tb", "cavity")
        manager.add_finding("hp", "air_trapping")

        # Work on UIP: ask 3 questions, mark specific ones
        manager.mark_question_asked("q_bilateral")
        manager.mark_question_asked("q_basal")
        manager.mark_question_asked("q_reticulation")
        manager.increment_questions()
        manager.increment_questions()
        manager.increment_questions()

        # Switch to cavity: ask 2 questions
        manager.set_active("cavity_tb")
        manager.mark_question_asked("q_wall_thickness")
        manager.mark_question_asked("q_air_bronchogram")
        manager.increment_questions()
        manager.increment_questions()

        # Switch to HP: ask 1 question
        manager.set_active("hp")
        manager.mark_question_asked("q_mosaic_attenuation")
        manager.increment_questions()

        # Verify complete independence
        uip_status = manager.get_status("uip")
        cavity_status = manager.get_status("cavity_tb")
        hp_status = manager.get_status("hp")

        assert uip_status["questions_answered"] == 3
        assert cavity_status["questions_answered"] == 2
        assert hp_status["questions_answered"] == 1

        assert manager.was_question_asked("q_bilateral", "uip")
        assert not manager.was_question_asked("q_bilateral", "cavity_tb")
        assert not manager.was_question_asked("q_bilateral", "hp")

        assert not manager.was_question_asked("q_wall_thickness", "uip")
        assert manager.was_question_asked("q_wall_thickness", "cavity_tb")

        assert manager.was_question_asked("q_mosaic_attenuation", "hp")
        assert not manager.was_question_asked("q_mosaic_attenuation", "cavity_tb")


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
