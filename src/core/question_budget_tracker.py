"""Question Budget Tracker - Limits questions per finding by complexity.

Core responsibility: Track how many questions asked for each structured_finding,
enforce adaptive question budgets, detect when finding is complete.

Multi-finding workflow principle:
- Each structured_finding has its own question budget
- Budget is adaptive based on pattern complexity
- After budget/sufficiency reached, suggest adding another finding
- Prevents endless checklist behavior
"""

from typing import Dict, Optional, Set
from enum import Enum
import logging

logger = logging.getLogger(__name__)


class FindingComplexity(Enum):
    """Finding complexity levels determine question budget."""
    SIMPLE = 1              # Simple patterns (single finding) - 2-3 questions
    INTERMEDIATE = 2        # Multi-part patterns - 3-5 questions
    COMPLEX = 3            # ILD/fibrotic patterns - 5-8 questions


class QuestionBudgetTracker:
    """Tracks question budget per structured finding."""

    def __init__(self):
        """Initialize budget tracking."""

        # Budget by complexity level
        self.budget_by_complexity = {
            FindingComplexity.SIMPLE: 3,        # max 3 questions
            FindingComplexity.INTERMEDIATE: 5,  # max 5 questions
            FindingComplexity.COMPLEX: 8,       # max 8 questions
        }

        # Pattern examples for each complexity level
        self.simple_patterns = {
            "pleural_effusion",
            "pleural_thickening",
            "pneumothorax",
            "atelectasis",
            "consolidation",      # Single finding consolidation
        }

        self.intermediate_patterns = {
            "ground_glass",
            "nodule",
            "cavity",
            "bronchiectasis",
            "tree_in_bud",
            "air_trapping",
        }

        self.complex_patterns = {
            "honeycombing",
            "reticulation",
            "traction_bronchiectasis",
            "architectural_distortion",
            "mosaic_attenuation",
        }

        # Track per finding_id: {finding_id: questions_asked_count}
        self.questions_per_finding: Dict[str, int] = {}

        # Track which findings are complete
        self.complete_findings: Set[str] = set()

    def identify_complexity(self, pattern: str, characteristics: Dict = None) -> FindingComplexity:
        """Identify pattern complexity based on pattern type and characteristics.

        Args:
            pattern: Pattern/finding ID
            characteristics: Additional characteristics that may increase complexity

        Returns:
            FindingComplexity level
        """
        if pattern in self.complex_patterns:
            return FindingComplexity.COMPLEX

        if pattern in self.intermediate_patterns:
            return FindingComplexity.INTERMEDIATE

        return FindingComplexity.SIMPLE

    def get_budget(self, pattern: str, characteristics: Dict = None) -> int:
        """Get question budget for a pattern.

        Args:
            pattern: Pattern ID
            characteristics: Additional context

        Returns:
            Maximum questions allowed for this finding
        """
        complexity = self.identify_complexity(pattern, characteristics)
        return self.budget_by_complexity[complexity]

    def increment_questions(self, finding_id: str) -> None:
        """Increment question count for a finding.

        Args:
            finding_id: Unique ID for this structured finding
        """
        if finding_id not in self.questions_per_finding:
            self.questions_per_finding[finding_id] = 0

        self.questions_per_finding[finding_id] += 1
        logger.debug(f"[BUDGET] Finding {finding_id}: question #{self.questions_per_finding[finding_id]}")

    def get_questions_asked(self, finding_id: str) -> int:
        """Get number of questions asked for a finding.

        Args:
            finding_id: Unique ID for this structured finding

        Returns:
            Number of questions asked so far
        """
        return self.questions_per_finding.get(finding_id, 0)

    def is_budget_exhausted(self, finding_id: str, pattern: str, characteristics: Dict = None) -> bool:
        """Check if question budget exhausted for a finding.

        Args:
            finding_id: Unique ID for this structured finding
            pattern: Pattern type
            characteristics: Additional context

        Returns:
            True if budget exhausted
        """
        budget = self.get_budget(pattern, characteristics)
        asked = self.get_questions_asked(finding_id)

        exhausted = asked >= budget
        if exhausted:
            logger.info(f"[BUDGET] Finding {finding_id}: budget exhausted ({asked}/{budget})")

        return exhausted

    def mark_complete(self, finding_id: str, reason: str = "budget_exhausted") -> None:
        """Mark a finding as complete (no more questions for this finding).

        Args:
            finding_id: Unique ID for this structured finding
            reason: Reason for completion ("budget_exhausted", "sufficiency_reached", "radiologist_skip")
        """
        self.complete_findings.add(finding_id)
        logger.info(f"[BUDGET] Finding {finding_id}: COMPLETE (reason: {reason})")

    def is_complete(self, finding_id: str) -> bool:
        """Check if a finding is marked complete.

        Args:
            finding_id: Unique ID for this structured finding

        Returns:
            True if finding complete
        """
        return finding_id in self.complete_findings

    def get_status(self, finding_id: str, pattern: str, characteristics: Dict = None) -> Dict:
        """Get complete status for a finding.

        Args:
            finding_id: Unique ID for this structured finding
            pattern: Pattern type
            characteristics: Additional context

        Returns:
            Dict with questions_asked, budget, is_complete, is_exhausted
        """
        budget = self.get_budget(pattern, characteristics)
        asked = self.get_questions_asked(finding_id)
        exhausted = asked >= budget
        complete = self.is_complete(finding_id)

        return {
            "finding_id": finding_id,
            "pattern": pattern,
            "questions_asked": asked,
            "budget": budget,
            "is_exhausted": exhausted,
            "is_complete": complete,
            "remaining_questions": max(0, budget - asked),
            "status": "complete" if complete else ("exhausted" if exhausted else "active")
        }

    def reset(self) -> None:
        """Reset all tracking for new session."""
        self.questions_per_finding = {}
        self.complete_findings = set()
        logger.info("[BUDGET] Tracker reset")
