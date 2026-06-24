"""Active Finding Manager - Track and navigate between structured findings.

Responsibility: Manage which structured finding is currently active for questioning,
track completion state, and coordinate navigation between multiple findings.

Multi-finding workflow principle:
- Each finding has independent state (questions_answered, sufficiency, completion)
- Questions only generated for active finding
- After finding completion, radiologist chooses: continue | mark_complete | add_another
- No automatic global reasoning across findings
"""

from typing import Optional, Dict, List, Set
import logging

logger = logging.getLogger(__name__)


class ActiveFindingManager:
    """Manages active finding state and navigation in multi-finding workflow."""

    def __init__(self):
        """Initialize finding manager."""
        self.active_finding_id: Optional[str] = None
        self.findings_order: List[str] = []  # Order in which findings were added
        self.finding_state: Dict[str, Dict] = {}  # {finding_id: {state, pattern, location, ...}}
        self.complete_findings: Set[str] = set()
        self.skipped_findings: Set[str] = set()

    def add_finding(self, finding_id: str, pattern: str, location_context: Optional[Dict] = None) -> None:
        """Add a new structured finding to tracking.

        Args:
            finding_id: Unique ID for this structured finding
            pattern: Primary pattern (e.g., "honeycombing", "ground_glass")
            location_context: Optional location metadata
        """
        if finding_id not in self.finding_state:
            self.findings_order.append(finding_id)

        self.finding_state[finding_id] = {
            "pattern": pattern,
            "location_context": location_context,
            "state": "active",
            "questions_answered": 0,
            "questions_asked_for": set(),  # Track which questions have been asked for this finding
        }

        # If this is the first finding, make it active
        if self.active_finding_id is None:
            self.active_finding_id = finding_id
            logger.info(f"[ACTIVE] First finding set: {finding_id} (pattern: {pattern})")
        else:
            logger.info(f"[ACTIVE] New finding added: {finding_id} (pattern: {pattern})")

    def set_active(self, finding_id: str) -> bool:
        """Set active finding for questioning.

        Args:
            finding_id: ID of finding to activate

        Returns:
            True if successfully set, False if finding doesn't exist
        """
        if finding_id not in self.finding_state:
            logger.warning(f"[ACTIVE] Cannot activate unknown finding: {finding_id}")
            return False

        if self.finding_state[finding_id]["state"] == "complete":
            logger.warning(f"[ACTIVE] Cannot activate completed finding: {finding_id}")
            return False

        previous = self.active_finding_id
        self.active_finding_id = finding_id
        logger.info(f"[ACTIVE] Switched from {previous} to {finding_id}")
        return True

    def get_active(self) -> Optional[str]:
        """Get currently active finding ID.

        Returns:
            Active finding ID or None
        """
        return self.active_finding_id

    def get_active_pattern(self) -> Optional[str]:
        """Get pattern of active finding.

        Returns:
            Pattern string or None if no active finding
        """
        if self.active_finding_id and self.active_finding_id in self.finding_state:
            return self.finding_state[self.active_finding_id].get("pattern")
        return None

    def get_active_location_context(self) -> Optional[Dict]:
        """Get location context of active finding.

        Returns:
            Location context dict or None
        """
        if self.active_finding_id and self.active_finding_id in self.finding_state:
            return self.finding_state[self.active_finding_id].get("location_context")
        return None

    def increment_questions(self, finding_id: Optional[str] = None) -> None:
        """Increment question count for a finding.

        Args:
            finding_id: Finding to increment (defaults to active)
        """
        target_id = finding_id or self.active_finding_id
        if target_id and target_id in self.finding_state:
            self.finding_state[target_id]["questions_answered"] += 1
            logger.debug(f"[ACTIVE] Finding {target_id}: question #{self.finding_state[target_id]['questions_answered']}")

    def get_questions_answered(self, finding_id: Optional[str] = None) -> int:
        """Get number of questions asked for a finding.

        Args:
            finding_id: Finding to check (defaults to active)

        Returns:
            Question count
        """
        target_id = finding_id or self.active_finding_id
        if target_id and target_id in self.finding_state:
            return self.finding_state[target_id]["questions_answered"]
        return 0

    def mark_question_asked(self, question_id: str, finding_id: Optional[str] = None) -> None:
        """Record that a specific question was asked for a finding.

        Args:
            question_id: The question that was asked
            finding_id: Finding for which question was asked (defaults to active)
        """
        target_id = finding_id or self.active_finding_id
        if target_id and target_id in self.finding_state:
            self.finding_state[target_id]["questions_asked_for"].add(question_id)

    def was_question_asked(self, question_id: str, finding_id: Optional[str] = None) -> bool:
        """Check if a specific question was already asked for a finding.

        Args:
            question_id: The question to check
            finding_id: Finding to check (defaults to active)

        Returns:
            True if question was already asked for this finding
        """
        target_id = finding_id or self.active_finding_id
        if target_id and target_id in self.finding_state:
            return question_id in self.finding_state[target_id]["questions_asked_for"]
        return False

    def mark_complete(self, finding_id: str, reason: str = "unknown") -> None:
        """Mark a finding as complete.

        Args:
            finding_id: Finding to mark complete
            reason: Reason for completion ("sufficiency_reached", "budget_exhausted", "diagnostic_lock", etc)
        """
        if finding_id in self.finding_state:
            self.finding_state[finding_id]["state"] = "complete"
            self.complete_findings.add(finding_id)
            logger.info(f"[ACTIVE] Finding {finding_id}: COMPLETE (reason: {reason})")

    def mark_skipped(self, finding_id: str, reason: str = "unknown") -> None:
        """Mark a finding as skipped (radiologist chose not to pursue).

        Args:
            finding_id: Finding to skip
            reason: Reason for skipping
        """
        if finding_id in self.finding_state:
            self.finding_state[finding_id]["state"] = "skipped"
            self.skipped_findings.add(finding_id)
            logger.info(f"[ACTIVE] Finding {finding_id}: SKIPPED (reason: {reason})")

    def is_complete(self, finding_id: str) -> bool:
        """Check if a finding is complete.

        Args:
            finding_id: Finding to check

        Returns:
            True if finding is complete
        """
        if finding_id in self.finding_state:
            return self.finding_state[finding_id]["state"] == "complete"
        return False

    def is_active(self, finding_id: str) -> bool:
        """Check if a finding is currently active.

        Args:
            finding_id: Finding to check

        Returns:
            True if finding is currently active
        """
        return self.active_finding_id == finding_id

    def get_next_incomplete(self) -> Optional[str]:
        """Get the next incomplete finding (in order added).

        Returns:
            Finding ID or None if all complete/skipped
        """
        for finding_id in self.findings_order:
            state = self.finding_state[finding_id]["state"]
            if state not in ("complete", "skipped"):
                return finding_id
        return None

    def has_incomplete_findings(self) -> bool:
        """Check if there are any incomplete findings.

        Returns:
            True if any incomplete findings remain
        """
        return self.get_next_incomplete() is not None

    def get_status(self, finding_id: Optional[str] = None) -> Dict:
        """Get status information for a finding.

        Args:
            finding_id: Finding to check (defaults to active)

        Returns:
            Status dict with finding metadata
        """
        target_id = finding_id or self.active_finding_id
        if target_id and target_id in self.finding_state:
            state = self.finding_state[target_id]
            return {
                "finding_id": target_id,
                "is_active": target_id == self.active_finding_id,
                "state": state["state"],
                "pattern": state["pattern"],
                "questions_answered": state["questions_answered"],
                "questions_asked_count": len(state["questions_asked_for"]),
            }
        return {}

    def get_all_status(self) -> Dict[str, Dict]:
        """Get status for all findings.

        Returns:
            Dict of {finding_id: status_dict} for all findings
        """
        return {
            finding_id: self.get_status(finding_id)
            for finding_id in self.findings_order
        }

    def get_active_status(self) -> Dict:
        """Get status of active finding.

        Returns:
            Status dict for active finding
        """
        return self.get_status(self.active_finding_id)

    def reset(self) -> None:
        """Reset all finding state for new session."""
        self.active_finding_id = None
        self.findings_order = []
        self.finding_state = {}
        self.complete_findings = set()
        self.skipped_findings = set()
        logger.info("[ACTIVE] Finding manager reset")
