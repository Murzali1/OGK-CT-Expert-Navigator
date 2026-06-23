"""
Phase 5 Tests - Diagnostic Lock Engine

Tests early workflow termination when leader cannot be overtaken.

Goal: Reduce typical ILD workflow from 15-20 questions to 5-8 questions
without losing diagnostic accuracy.
"""

import pytest
from src.core.diagnostic_lock_engine import DiagnosticLockEngine, calculate_workflow_efficiency


class TestDiagnosticLockEngine:
    """Test early diagnostic lock mechanism."""

    def test_lock_when_leader_cannot_be_overtaken(self):
        """Test lock when gap is too large to overcome."""
        engine = DiagnosticLockEngine()

        # UIP with large lead
        scores = {
            "probable_uip": 88,
            "fibrotic_nsip": 9,
            "fibrotic_hp": 3,
        }

        # Even with air_trapping, HP max gain is ~20
        # 3 + 20 = 23 < 88 (UIP score)
        answered = {"honeycombing", "traction_bronchiectasis", "basal_predominance"}
        findings = answered

        can_change, reason = engine.can_any_remaining_question_change_leader(
            scores, answered, findings
        )

        assert can_change is False, "Leader should be locked with this gap"
        assert "secure" in reason.lower()

    def test_no_lock_when_competitor_can_overtake(self):
        """Test that lock is not applied when competitor has chance."""
        engine = DiagnosticLockEngine()

        # Close scores
        scores = {
            "probable_uip": 25,
            "fibrotic_nsip": 18,
            "fibrotic_hp": 5,
        }

        # NSIP could gain ~20 more (ground_glass, subpleural_sparing, etc.)
        # 18 + 20 = 38 > 25 (could overtake)
        answered = {"reticulation"}
        findings = answered

        can_change, reason = engine.can_any_remaining_question_change_leader(
            scores, answered, findings
        )

        assert can_change is True, "Leader should not be locked with close scores"

    def test_lock_status_comprehensive(self):
        """Test comprehensive lock status reporting."""
        engine = DiagnosticLockEngine()

        scores = {
            "probable_uip": 88,
            "fibrotic_nsip": 9,
            "fibrotic_hp": 3,
        }

        status = engine.get_lock_status(scores, {"honeycombing"}, {"honeycombing"})

        assert "locked" in status
        assert "leader" in status
        assert "gap_to_leader" in status
        assert status["leader"] == "probable_uip"

    def test_lock_with_no_unanswered_features(self):
        """Test lock when all features are answered."""
        engine = DiagnosticLockEngine()

        scores = {
            "probable_uip": 50,
            "fibrotic_nsip": 30,
            "fibrotic_hp": 10,
        }

        # All features answered
        all_features = engine.all_possible_features
        status = engine.get_lock_status(scores, all_features, all_features)

        assert status["locked"] is True
        assert "no more features" in status.get("reason", "").lower()

    def test_workflow_completion_criteria(self):
        """Test workflow completion decision logic."""
        engine = DiagnosticLockEngine()

        scores = {
            "probable_uip": 88,
            "fibrotic_nsip": 9,
            "fibrotic_hp": 3,
        }

        answered = {"honeycombing", "traction_bronchiectasis", "basal_predominance"}
        findings = answered

        # Case 1: Lock but not sufficient
        should_complete, reason = engine.should_complete_workflow(
            scores, answered, findings, sufficiency_sufficient=False
        )
        assert should_complete is True, "Should complete due to lock"
        assert "lock" in reason.lower()

        # Case 2: Sufficient but not locked (still completes)
        scores2 = {
            "probable_uip": 25,
            "fibrotic_nsip": 18,
            "fibrotic_hp": 5,
        }
        should_complete2, reason2 = engine.should_complete_workflow(
            scores2, answered, findings, sufficiency_sufficient=True
        )
        assert should_complete2 is True, "Should complete due to sufficiency"
        assert "sufficiency" in reason2.lower()

    def test_max_possible_gain_calculation(self):
        """Test maximum possible gain calculation for a diagnosis."""
        engine = DiagnosticLockEngine()

        # NSIP has supporting features: reticulation, ground_glass, subpleural_sparing, etc.
        # Max gain should be sum of all supporting weights
        unanswered = {
            "ground_glass_predominance",
            "symmetric_distribution",
            "subpleural_sparing",
        }

        max_gain = engine._calculate_max_possible_gain("fibrotic_nsip", unanswered)

        assert max_gain > 0, "Should have positive max gain"
        assert max_gain > 10, "Should be substantial gain from multiple features"

    def test_lock_typical_uip_scenario(self):
        """Test lock in typical UIP presentation."""
        engine = DiagnosticLockEngine()

        # Typical UIP findings
        answered = {
            "honeycombing",
            "traction_bronchiectasis",
            "basal_predominance",
            "subpleural_distribution",
        }

        # Simulated scores after these findings
        scores = {
            "probable_uip": 85,
            "fibrotic_nsip": 8,
            "fibrotic_hp": 2,
        }

        should_complete, reason = engine.should_complete_workflow(
            scores, answered, answered, sufficiency_sufficient=False
        )

        assert should_complete is True, "Typical UIP should lock early"
        assert "lock" in reason.lower()


class TestWorkflowEfficiency:
    """Test workflow efficiency calculations."""

    def test_efficiency_calculation(self):
        """Test workflow efficiency metric."""
        # Typical: 15 questions
        # Early lock: 5 questions
        efficiency = calculate_workflow_efficiency(num_questions_asked=5)

        assert efficiency["questions_asked"] == 5
        assert efficiency["questions_saved"] >= 10
        assert efficiency["goal_met"] is True
        assert efficiency["efficiency"] >= 66  # At least 66% reduction

    def test_efficiency_full_workflow(self):
        """Test efficiency when full workflow is needed."""
        efficiency = calculate_workflow_efficiency(num_questions_asked=15)

        assert efficiency["goal_met"] is False
        assert efficiency["efficiency"] == 0.0

    def test_efficiency_moderate_workflow(self):
        """Test efficiency with moderate questions."""
        efficiency = calculate_workflow_efficiency(num_questions_asked=8)

        assert efficiency["goal_met"] is True
        assert efficiency["efficiency"] >= 46  # At least 46% reduction


class TestLockEdgeCases:
    """Test edge cases for diagnostic lock."""

    def test_lock_with_single_diagnosis(self):
        """Test lock when only one diagnosis exists."""
        engine = DiagnosticLockEngine()

        scores = {"probable_uip": 50}

        can_change, reason = engine.can_any_remaining_question_change_leader(
            scores, set(), set()
        )

        assert can_change is True, "Should allow questions when only one diagnosis"
        assert "only one" in reason.lower()

    def test_lock_with_no_scores(self):
        """Test lock with no scores yet."""
        engine = DiagnosticLockEngine()

        scores = {}

        can_change, reason = engine.can_any_remaining_question_change_leader(
            scores, set(), set()
        )

        assert can_change is True
        assert "no scores" in reason.lower()

    def test_lock_with_equal_leaders(self):
        """Test lock when two diagnoses have equal scores."""
        engine = DiagnosticLockEngine()

        scores = {
            "probable_uip": 50,
            "fibrotic_nsip": 50,
            "fibrotic_hp": 10,
        }

        # First diagnosis wins tie
        can_change, reason = engine.can_any_remaining_question_change_leader(
            scores, {"honeycombing"}, {"honeycombing"}
        )

        # With equal scores, any question could change the leader
        assert can_change is True


class TestLockIntegration:
    """Integration tests for diagnostic lock."""

    def test_uip_workflow_early_completion(self):
        """Integration test: typical UIP workflow demonstrates lock decision."""
        from src.core.workflow_engine import WorkflowEngine
        from src.core.diagnostic_lock_engine import DiagnosticLockEngine

        workflow = WorkflowEngine()
        lock_engine = DiagnosticLockEngine()

        # Typical UIP presentation with many findings
        # (many findings = less room for competitors to gain)
        findings = {
            "honeycombing",
            "traction_bronchiectasis",
            "basal_predominance",
            "subpleural_distribution",
            "architectural_distortion",
            "reticulation",
            "bilateral_symmetric",
            "no_air_trapping",
            "no_centrilobular_nodules",
            "location_laterality_bilateral",
            "location_distribution_lower",
            "location_symmetry_yes",
        }

        result = workflow.execute_workflow(findings)

        # Get current scores
        evidence_scores = result["differential"].get("evidence_scores", {}).get("hypotheses", [])
        if evidence_scores:
            scores = {h["diagnosis"]: h["score"] for h in evidence_scores}

            # Check if UIP has commanding lead
            uip_score = scores.get("probable_uip", 0)
            max_competitor = max(
                (s for d, s in scores.items() if d != "probable_uip"),
                default=0
            )

            # UIP should have large lead
            assert uip_score > max_competitor + 20, "UIP should have commanding lead"

            # With many negative answers, lock is likely to activate
            can_change, reason = lock_engine.can_any_remaining_question_change_leader(
                scores, findings, findings
            )
            # This shows how lock evaluates the situation
            assert "secure" in reason.lower() or "gap" in reason.lower()

    def test_ambiguous_case_no_lock(self):
        """Integration test: ambiguous case should not lock."""
        from src.core.workflow_engine import WorkflowEngine
        from src.core.diagnostic_lock_engine import DiagnosticLockEngine

        workflow = WorkflowEngine()
        lock_engine = DiagnosticLockEngine()

        # Ambiguous findings
        findings = {
            "ground_glass_predominance",
            "reticulation",
            "location_distribution_lower",
        }

        result = workflow.execute_workflow(findings)

        evidence_scores = result["differential"].get("evidence_scores", {}).get("hypotheses", [])
        if evidence_scores:
            scores = {h["diagnosis"]: h["score"] for h in evidence_scores}

            # Scores should be closer
            leader_score = max(scores.values())
            second_score = sorted(scores.values())[-2] if len(scores) > 1 else 0

            # Scores are closer together
            gap = leader_score - second_score
            assert gap < 30, "Scores should be closer in ambiguous case"

            # Check if lock would NOT activate
            can_change, reason = lock_engine.can_any_remaining_question_change_leader(
                scores, findings, findings
            )
            assert can_change is True, "Leader should not be locked in ambiguous case"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
