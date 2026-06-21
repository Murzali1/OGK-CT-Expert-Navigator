"""Question Engine - Selects next most useful diagnostic question.

Core responsibility: Given current findings, determine which unknown finding
would most reduce diagnostic uncertainty.
"""

import json
import os
from pathlib import Path
from typing import Dict, List, Optional, Set


class QuestionEngine:
    """Selects the next clinically useful question based on current findings."""

    def __init__(self, patterns_dir: Optional[str] = None):
        """Initialize Question Engine with pattern definitions.

        Args:
            patterns_dir: Path to directory containing pattern JSON files.
                         Defaults to src/data/patterns/
        """
        if patterns_dir is None:
            # Derive from this file's location
            current_dir = Path(__file__).parent
            patterns_dir = current_dir.parent / "data" / "patterns"

        self.patterns_dir = Path(patterns_dir)
        self.patterns: Dict[str, dict] = {}
        self._load_patterns()

    def _load_patterns(self) -> None:
        """Load all pattern definitions from JSON files."""
        if not self.patterns_dir.exists():
            raise FileNotFoundError(f"Patterns directory not found: {self.patterns_dir}")

        for json_file in self.patterns_dir.glob("*.json"):
            try:
                with open(json_file, 'r', encoding='utf-8') as f:
                    pattern_data = json.load(f)
                    pattern_id = pattern_data.get('id')
                    if pattern_id:
                        self.patterns[pattern_id] = pattern_data
            except (json.JSONDecodeError, IOError) as e:
                raise ValueError(f"Error loading pattern {json_file}: {e}")

        if not self.patterns:
            raise ValueError(f"No patterns loaded from {self.patterns_dir}")

    def select_next_question(self, current_findings: Set[str]) -> Dict[str, any]:
        """Select the next most useful question based on current findings.

        Algorithm:
        1. For each currently known finding, get its related_findings
        2. Identify which related findings are unknown
        3. Score unknown findings by discriminating value
        4. Select highest-score finding
        5. Return that finding's id as target, with reason

        Args:
            current_findings: Set of pattern IDs that have been confirmed.
                             Example: {'reticulation', 'traction_bronchiectasis'}

        Returns:
            Dictionary with:
            - question: Simple yes/no question about target finding
            - target_feature: Pattern ID being asked about
            - reason: Why this question is important
            - priority: 'critical', 'high', 'medium', 'low'
        """
        # Find all unknown related findings
        unknown_findings = self._get_unknown_related_findings(current_findings)

        if not unknown_findings:
            # If no related findings to ask about, return default
            return {
                "question": "Have all key findings been evaluated?",
                "target_feature": None,
                "reason": "All related findings for current patterns are known",
                "priority": "low"
            }

        # Score findings by discriminating value
        scored_findings = self._score_findings(unknown_findings, current_findings)

        # Select highest-scoring finding
        if scored_findings:
            target_feature, score, reason = scored_findings[0]
            priority = self._determine_priority(score, target_feature, current_findings)

            return {
                "question": f"Is {self._humanize_feature(target_feature)} present?",
                "target_feature": target_feature,
                "reason": reason,
                "priority": priority
            }

        return {
            "question": "Unable to determine next question",
            "target_feature": None,
            "reason": "No unknown findings to evaluate",
            "priority": "low"
        }

    def _get_unknown_related_findings(self, current_findings: Set[str]) -> Set[str]:
        """Get all unknown related findings for currently known patterns.

        For each known finding, collect its related_findings that are unknown.
        """
        unknown = set()

        for finding_id in current_findings:
            if finding_id in self.patterns:
                pattern = self.patterns[finding_id]
                related = set(pattern.get('related_findings', []))
                # Add related findings that are not yet known
                unknown.update(related - current_findings)

        return unknown

    def _score_findings(self,
                       unknown_findings: Set[str],
                       current_findings: Set[str]) -> List[tuple]:
        """Score unknown findings by their discriminating value.

        Higher score = more likely to narrow differential diagnosis.

        Returns:
            List of (finding_id, score, reason) tuples, sorted by score (desc)
        """
        scored = []

        for finding_id in unknown_findings:
            if finding_id not in self.patterns:
                # Skip documented patterns not yet in JSON
                continue

            score = self._calculate_discriminating_value(finding_id, current_findings)
            reason = self._generate_reason(finding_id, current_findings)

            # Calculate position weight: earlier appearance in related_findings = higher priority
            position_weight = self._get_position_weight(finding_id, current_findings)

            scored.append((finding_id, score, reason, position_weight))

        # Sort by score descending, then by position weight (earlier = higher)
        # This ensures: (1) high scores first, (2) within same score, earlier positions first
        scored.sort(key=lambda x: (x[1], x[3]), reverse=True)
        return [(f, s, r) for f, s, r, _ in scored]

    def _get_position_weight(self, finding_id: str, current_findings: Set[str]) -> float:
        """Calculate weight based on position in related_findings.

        Earlier position in related_findings = higher priority.
        Returns highest position score across all current patterns.
        """
        best_position_score = 0.0

        for current_id in current_findings:
            if current_id in self.patterns:
                current_pattern = self.patterns[current_id]
                related = current_pattern.get('related_findings', [])
                if finding_id in related:
                    position = related.index(finding_id)
                    # Convert position to score: first position = 10.0, second = 9.0, etc
                    position_score = max(0, 10.0 - position)
                    best_position_score = max(best_position_score, position_score)

        return best_position_score

    def _calculate_discriminating_value(self, finding_id: str, current_findings: Set[str]) -> float:
        """Calculate how much this finding would discriminate between diagnoses.

        Algorithm prioritizes:
        1. Findings related to the majority of current patterns (high confidence)
        2. Findings that distinguish between competing diagnoses
        3. Negative findings (honeycombing absence) in fibrosis pathway

        Clinical heuristic: Once fibrosis markers (reticulation, traction) are known,
        honeycombing is more important than re-confirming ground_glass.
        """
        if finding_id not in self.patterns:
            return 0.0

        finding_pattern = self.patterns[finding_id]
        score = 0.0

        # Count how many current patterns relate to this finding
        relation_count = 0
        for current_id in current_findings:
            if current_id in self.patterns:
                current_pattern = self.patterns[current_id]
                if finding_id in current_pattern.get('related_findings', []):
                    relation_count += 1

        # Score based on relation count (penalize if only related to 1 pattern)
        if relation_count >= 2:
            score += 3.0  # Strong signal: related to multiple patterns
        elif relation_count == 1:
            score += 1.0  # Weaker signal: related to only one pattern

        # Clinical priority boost: honeycombing in fibrosis context
        fibrosis_markers = {'reticulation', 'traction_bronchiectasis'}
        if (finding_id == 'honeycombing' and
                fibrosis_markers.issubset(current_findings)):
            score += 2.0  # Boost honeycombing when fibrosis pathway is active

        # Clinical priority boost: air_trapping in UIP-vs-HP differentiation
        fibrosis_complete = {'reticulation', 'traction_bronchiectasis', 'honeycombing'}
        if (finding_id == 'air_trapping' and
                fibrosis_complete.issubset(current_findings)):
            score += 3.0  # High boost: differentiate UIP from HP when fibrosis pattern complete
        elif (finding_id == 'air_trapping' and
                'honeycombing' in current_findings):
            score += 1.5  # Moderate boost when honeycombing present but fibrosis not fully confirmed

        # Factor: How many diagnoses does this finding support?
        supported_diagnoses = set(finding_pattern.get('supports', []))
        if len(supported_diagnoses) >= 3:
            score += 0.5  # Slight boost for broad diagnostic support

        return score

    def _generate_reason(self, finding_id: str, current_findings: Set[str]) -> str:
        """Generate human-readable reason for asking about this finding."""
        if finding_id not in self.patterns:
            return f"Evaluate {finding_id} to narrow differential"

        pattern = self.patterns[finding_id]
        finding_name = pattern.get('russian_name', finding_id)

        # Check if this finding appears in related_findings of current patterns
        connections = []
        for current_id in current_findings:
            if current_id in self.patterns:
                current_pattern = self.patterns[current_id]
                if finding_id in current_pattern.get('related_findings', []):
                    current_name = current_pattern.get('russian_name', current_id)
                    connections.append(current_name)

        if connections:
            connected = ", ".join(connections[:2])  # Show up to 2 connections
            return f"{finding_name} directly relates to {connected}"

        return f"{finding_name} is important to evaluate"

    def _determine_priority(self, score: float, finding_id: str, current_findings: Set[str]) -> str:
        """Determine priority level based on score and context."""
        if score >= 3.0:
            return "critical"
        elif score >= 2.0:
            return "high"
        elif score >= 1.0:
            return "medium"
        else:
            return "low"

    def _humanize_feature(self, feature_id: str) -> str:
        """Convert feature ID to human-readable question fragment."""
        if feature_id in self.patterns:
            name = self.patterns[feature_id].get('russian_name', feature_id)
            # Make lowercase for natural language
            return name.lower()
        return feature_id.replace('_', ' ')

    def get_pattern_info(self, pattern_id: str) -> Optional[Dict]:
        """Get full pattern definition by ID."""
        return self.patterns.get(pattern_id)

    def list_patterns(self) -> List[str]:
        """List all available pattern IDs."""
        return sorted(self.patterns.keys())
