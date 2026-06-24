"""Finding Completion Detector - Determines if a finding is clinically sufficient.

Core responsibility: Detect when a finding has enough clinical evidence to be
considered complete, even if question budget not exhausted.

Radiologist should feel: "I already described this sufficiently" not "answer more".

ARCHITECTURE: Completion is driven by question budget + minimum characteristics.
- Questions asked approaches budget → offer completion option
- Characteristics answered + questions asked → increase confidence
- Budget exhausted → must offer completion
"""

from typing import Dict, Set, Optional
import logging

logger = logging.getLogger(__name__)


class FindingCompletionDetector:
    """Detects clinical sufficiency for each finding type."""

    def __init__(self):
        """Initialize completion rules based on pattern complexity and minimum answered questions."""

        # Pattern complexity levels determine confidence thresholds and question budgets
        # Used to detect when radiologist has described finding sufficiently
        self.pattern_complexity = {
            # SIMPLE FINDINGS (min 1-2 questions, threshold 0.70)
            "pleural_effusion": {"min_characteristics": 2, "confidence_threshold": 0.70},
            "pleural_thickening": {"min_characteristics": 2, "confidence_threshold": 0.70},
            "lymphadenopathy": {"min_characteristics": 2, "confidence_threshold": 0.70},

            # INTERMEDIATE FINDINGS (min 2-3 questions, threshold 0.75)
            "ground_glass": {"min_characteristics": 2, "confidence_threshold": 0.75},
            "consolidation": {"min_characteristics": 2, "confidence_threshold": 0.75},
            "cavity": {"min_characteristics": 2, "confidence_threshold": 0.75},
            "nodule": {"min_characteristics": 2, "confidence_threshold": 0.75},

            # COMPLEX FIBROTIC FINDINGS (min 4-5 questions, threshold 0.80)
            "honeycombing": {"min_characteristics": 5, "confidence_threshold": 0.80},
            "reticulation": {"min_characteristics": 3, "confidence_threshold": 0.80},
            "traction_bronchiectasis": {"min_characteristics": 3, "confidence_threshold": 0.80},

            # DEFAULT
            "default": {"min_characteristics": 1, "confidence_threshold": 0.65},
        }

    def get_pattern_rules(self, pattern: str) -> Dict:
        """Get complexity rules for a pattern.

        Args:
            pattern: Pattern/finding ID

        Returns:
            Dict with min_characteristics and confidence_threshold
        """
        return self.pattern_complexity.get(pattern, self.pattern_complexity["default"])

    def get_confidence_threshold(self, pattern: str) -> float:
        """Get confidence threshold for a pattern.

        Args:
            pattern: Pattern/finding ID

        Returns:
            Minimum confidence (0.0-1.0) for sufficiency
        """
        rules = self.get_pattern_rules(pattern)
        return rules.get("confidence_threshold", 0.65)

    def count_answered_characteristics(self, characteristics: Dict) -> int:
        """Count how many characteristics have been answered.

        Args:
            characteristics: Dict of characteristics with status values

        Returns:
            Count of characteristics with status 'present' or 'absent'
        """
        count = 0
        for char_data in characteristics.values():
            if isinstance(char_data, dict) and char_data.get("status") in ("present", "absent"):
                count += 1
        return count

    def calculate_confidence(self, pattern: str, characteristics: Dict) -> float:
        """Calculate confidence score for a finding (0.0-1.0).

        Confidence is based on number of characteristics answered relative to
        minimum required for the pattern complexity.

        Args:
            pattern: Pattern/finding ID
            characteristics: Dict of characteristics with status

        Returns:
            Confidence score (0.0-1.0)
        """
        rules = self.get_pattern_rules(pattern)
        min_characteristics = rules.get("min_characteristics", 1)

        # Count answered characteristics
        answered = self.count_answered_characteristics(characteristics)

        # Base confidence = % of minimum answered
        base_confidence = min(1.0, answered / min_characteristics)

        # Bonus for exceeding minimum (up to +0.25)
        if answered >= min_characteristics:
            excess = min(5, answered - min_characteristics)  # Cap at 5 excess
            bonus = excess * 0.05
        else:
            bonus = 0.0

        confidence = min(1.0, base_confidence + bonus)

        logger.debug(
            f"[COMPLETION] Pattern {pattern}: "
            f"answered={answered}, min_required={min_characteristics}, "
            f"confidence={confidence:.2f}"
        )

        return confidence

    def is_sufficient(self, pattern: str, characteristics: Dict) -> bool:
        """Determine if a finding is clinically sufficient.

        Args:
            pattern: Pattern/finding ID
            characteristics: Dict of characteristics with status

        Returns:
            True if finding is clinically sufficient
        """
        confidence = self.calculate_confidence(pattern, characteristics)
        threshold = self.get_confidence_threshold(pattern)

        sufficient = confidence >= threshold
        logger.info(
            f"[COMPLETION] Pattern {pattern}: "
            f"sufficient={sufficient} "
            f"(confidence={confidence:.2f} vs threshold={threshold:.2f})"
        )

        return sufficient

    def get_completion_status(self, pattern: str, characteristics: Dict) -> Dict:
        """Get complete completion status for a finding.

        Args:
            pattern: Pattern/finding ID
            characteristics: Dict of characteristics with status

        Returns:
            Dict with completion analysis
        """
        rules = self.get_pattern_rules(pattern)
        min_chars = rules.get("min_characteristics", 1)
        confidence = self.calculate_confidence(pattern, characteristics)
        threshold = self.get_confidence_threshold(pattern)
        is_sufficient = confidence >= threshold

        # Count answered characteristics
        answered = self.count_answered_characteristics(characteristics)
        required_met = answered >= min_chars

        return {
            "pattern": pattern,
            "is_sufficient": is_sufficient,
            "confidence": confidence,
            "threshold": threshold,
            "characteristics_answered": answered,
            "min_characteristics_required": min_chars,
            "required_met": required_met,
            "recommendation": "COMPLETE" if is_sufficient else "CONTINUE",
        }
