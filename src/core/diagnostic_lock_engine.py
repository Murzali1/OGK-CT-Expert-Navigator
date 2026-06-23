"""
Diagnostic Lock Engine - Early Workflow Termination

Determines when remaining questions cannot change the leading diagnosis.

Problem:
UIP = 88, NSIP = 9, HP = 3
Even if all remaining findings maximize NSIP/HP, UIP stays leader.
Continuing to ask questions is mathematically pointless.

Solution:
1. Get current leader and competitors
2. Calculate MAX possible gain for each competitor from unanswered features
3. If competitor_score + max_possible_gain < leader_score → cannot overtake
4. If ALL competitors locked out → workflow can complete early
"""

from typing import Dict, List, Optional, Tuple
from src.core.diagnostic_evidence_map import get_evidence_weight
from src.core.diagnostic_discriminators import get_discriminators_for_pair


class DiagnosticLockEngine:
    """
    Determines if leading diagnosis is mathematically guaranteed to win.

    If yes → workflow can complete early (no further questions needed).
    """

    def __init__(self):
        """Initialize lock engine."""
        self.all_possible_features = self._collect_all_features()

    def _collect_all_features(self) -> set:
        """Collect all possible features from evidence map."""
        features = set()
        from src.core.diagnostic_evidence_map import DIAGNOSTIC_EVIDENCE_MAP

        for diagnosis, profile in DIAGNOSTIC_EVIDENCE_MAP.items():
            features.update(profile.get("supporting", {}).keys())
            features.update(profile.get("opposing", {}).keys())

        return features

    def can_any_remaining_question_change_leader(
        self,
        current_scores: Dict[str, float],
        answered_features: set,
        findings: set,
    ) -> Tuple[bool, Optional[str]]:
        """
        Determine if remaining unanswered features can change the leader.

        Args:
            current_scores: Dict of {diagnosis: score}
            answered_features: Features already answered
            findings: Current findings set

        Returns:
            (can_change_leader, reason)
            - can_change_leader: True if some question could change leader
            - reason: Why leader is/isn't locked
        """

        if not current_scores:
            return True, "No scores yet"

        # Get current leader
        leader, leader_score = max(current_scores.items(), key=lambda x: x[1])

        # Get competitors
        competitors = [(d, s) for d, s in current_scores.items() if d != leader]

        if not competitors:
            return True, "Only one diagnosis"

        # Get unanswered features
        unanswered = self.all_possible_features - answered_features

        if not unanswered:
            return False, f"{leader} is leader with no more features to ask"

        # For each competitor, calculate maximum possible score
        can_overtake = False
        reasons = []

        for competitor, competitor_score in competitors:
            max_gain = self._calculate_max_possible_gain(competitor, unanswered)

            # Check if competitor can overtake leader
            competitor_max_score = competitor_score + max_gain
            competitor_gap = leader_score - competitor_max_score

            if competitor_max_score >= leader_score:
                can_overtake = True
                reasons.append(f"{competitor} could reach {competitor_max_score:.1f} (gap: {competitor_gap:.1f})")
            else:
                reasons.append(f"{competitor} max {competitor_max_score:.1f} (gap: {competitor_gap:.1f})")

        if can_overtake:
            return True, f"{leader} lead is not secure: {'; '.join(reasons)}"
        else:
            return False, f"{leader} lead is secure (max gaps: {', '.join([r.split('(')[1] for r in reasons])})"

    def _calculate_max_possible_gain(self, diagnosis: str, unanswered_features: set) -> float:
        """
        Calculate maximum possible score gain for a diagnosis.

        Assumes:
        - All supporting features are found
        - No opposing features are found
        """
        from src.core.diagnostic_evidence_map import get_evidence_for_diagnosis

        evidence = get_evidence_for_diagnosis(diagnosis)

        max_gain = 0.0

        # Sum all possible supporting features that are unanswered
        for feature, weight in evidence.get("supporting", {}).items():
            if feature in unanswered_features:
                max_gain += weight

        # Assume no opposing features will be found (best case)
        # (In reality, some might be, reducing the gain)

        return max_gain

    def get_lock_status(
        self,
        current_scores: Dict[str, float],
        answered_features: set,
        findings: set,
    ) -> Dict:
        """
        Get detailed lock status for display/decision making.

        Returns:
        {
            'locked': bool,
            'leader': str,
            'leader_score': float,
            'max_lead_change': float,
            'closest_competitor': str,
            'competitor_max_score': float,
            'gap': float,
            'reason': str
        }
        """
        if not current_scores:
            return {
                "locked": False,
                "reason": "No scores yet",
            }

        leader, leader_score = max(current_scores.items(), key=lambda x: x[1])
        competitors = [(d, s) for d, s in current_scores.items() if d != leader]

        unanswered = self.all_possible_features - answered_features

        if not competitors:
            return {
                "locked": True,
                "leader": leader,
                "leader_score": leader_score,
                "reason": "Only one diagnosis",
            }

        if not unanswered:
            return {
                "locked": True,
                "leader": leader,
                "leader_score": leader_score,
                "reason": "No more features to ask",
            }

        # Find closest competitor
        closest_competitor = None
        closest_score = None
        max_possible_score = None
        max_gap = float('inf')

        for competitor, competitor_score in competitors:
            max_gain = self._calculate_max_possible_gain(competitor, unanswered)
            max_score = competitor_score + max_gain
            gap = leader_score - max_score

            if gap < max_gap:
                max_gap = gap
                closest_competitor = competitor
                closest_score = competitor_score
                max_possible_score = max_score

        # Determine lock status
        locked = max_gap > 0  # Leader maintains lead in all scenarios

        can_change, reason = self.can_any_remaining_question_change_leader(
            current_scores, answered_features, findings
        )

        return {
            "locked": locked,
            "leader": leader,
            "leader_score": round(leader_score, 1),
            "closest_competitor": closest_competitor,
            "competitor_current_score": round(closest_score, 1),
            "competitor_max_possible_score": round(max_possible_score, 1),
            "gap_to_leader": round(max_gap, 1),
            "can_change": can_change,
            "reason": reason,
        }

    def should_complete_workflow(
        self,
        current_scores: Dict[str, float],
        answered_features: set,
        findings: set,
        sufficiency_sufficient: bool,
    ) -> Tuple[bool, str]:
        """
        Determine if workflow should complete based on lock status.

        Completion criteria:
        1. Sufficiency requirement met, OR
        2. Leader is mathematically locked (cannot be overtaken)

        Returns:
            (should_complete, reason)
        """
        # Check lock status
        can_change, reason = self.can_any_remaining_question_change_leader(
            current_scores, answered_features, findings
        )

        # If leader is locked → complete
        if not can_change:
            leader = max(current_scores.items(), key=lambda x: x[1])[0]
            return True, f"Diagnostic lock: {leader} mathematically secured"

        # If sufficiency met → complete
        if sufficiency_sufficient:
            leader = max(current_scores.items(), key=lambda x: x[1])[0]
            return True, f"Diagnostic sufficiency: {leader} meets evidence requirements"

        # Continue asking
        return False, reason


def calculate_workflow_efficiency(
    num_questions_asked: int,
    typical_full_workflow_questions: int = 15,
) -> Dict:
    """
    Calculate workflow efficiency gains.

    Typical full ILD workflow: 15-20 questions
    Goal with early lock: 5-8 questions
    """
    return {
        "questions_asked": num_questions_asked,
        "typical_full_workflow": typical_full_workflow_questions,
        "questions_saved": max(0, typical_full_workflow_questions - num_questions_asked),
        "efficiency": round(
            100 * (1 - num_questions_asked / typical_full_workflow_questions), 1
        ),
        "goal_met": num_questions_asked <= 8,
    }
