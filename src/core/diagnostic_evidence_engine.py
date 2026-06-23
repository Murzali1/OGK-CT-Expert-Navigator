"""
Diagnostic Evidence Scoring Engine

Пересчитывает дифференциальный диагноз после каждого нового признака.

Алгоритм:
1. Для каждого диагноза: начальный score = 0
2. Для каждого признака в current_findings:
   - Добавить evidence weight (positive/negative)
3. Отсортировать по score (высокие = вероятнее)
4. Возвращать ranked differential с debug информацией

Ключевая идея:
- Движок только СЧИТАЕТ
- Медицинские веса хранятся в diagnostic_evidence_map.py
- После каждого ответа differential пересчитывается
"""

import logging
from typing import List, Set, Dict, Tuple
from dataclasses import dataclass

from .diagnostic_evidence_map import (
    get_all_diagnoses,
    get_evidence_weight,
    get_evidence_for_diagnosis,
)

logger = logging.getLogger(__name__)


@dataclass
class DiagnosticScore:
    """Score for a single diagnosis."""

    diagnosis: str
    score: float
    confidence: float  # Normalized 0-1
    supporting_features: List[str]  # Features that support this diagnosis
    opposing_features: List[str]  # Features that oppose this diagnosis
    score_breakdown: Dict[str, int]  # {feature: weight} for transparency


class DiagnosticEvidenceEngine:
    """
    Recalculates differential after each finding.

    Workflow:
    1. Initialize with empty findings
    2. After each new finding, call recalculate()
    3. Get ranked differential with scores
    4. Question engine uses this to select next question
    """

    def __init__(self):
        """Initialize engine."""
        self.diagnoses = get_all_diagnoses()
        self.current_findings: Set[str] = set()
        self.last_scores: Dict[str, DiagnosticScore] = {}

    def recalculate(self, findings: Set[str]) -> List[DiagnosticScore]:
        """
        Recalculate differential based on current findings.

        Args:
            findings: Set of all findings gathered so far

        Returns:
            List[DiagnosticScore] sorted by score descending
        """
        self.current_findings = set(findings) if findings else set()

        scores = {}

        # Calculate score for each diagnosis
        for diagnosis in self.diagnoses:
            score, breakdown = self._calculate_diagnosis_score(diagnosis)
            scores[diagnosis] = score
            logger.debug(f"[{diagnosis}] score={score}, breakdown={breakdown}")

        # Normalize scores to 0-1 confidence
        ranked = self._normalize_and_rank(scores, self.current_findings)

        # Store for future reference
        self.last_scores = {r.diagnosis: r for r in ranked}

        # Log current state
        self._log_current_scores(ranked)

        return ranked

    def _calculate_diagnosis_score(self, diagnosis: str) -> Tuple[float, Dict[str, int]]:
        """
        Calculate raw score for a diagnosis based on current findings.

        Score = sum of evidence weights for present findings

        Returns:
            (score, breakdown_dict)
        """
        score = 0.0
        breakdown = {}

        for finding in self.current_findings:
            weight = get_evidence_weight(diagnosis, finding)
            if weight != 0:
                score += weight
                breakdown[finding] = weight

        return score, breakdown

    def _normalize_and_rank(
        self, scores: Dict[str, float], findings: Set[str]
    ) -> List[DiagnosticScore]:
        """
        Normalize scores to 0-1 confidence and create ranked list.

        Also identify supporting/opposing features for each diagnosis.
        """
        # Find min/max for normalization
        if not scores:
            return []

        score_values = list(scores.values())
        min_score = min(score_values) if score_values else 0
        max_score = max(score_values) if score_values else 1

        # Normalize to 0-1 range
        score_range = max_score - min_score if max_score != min_score else 1

        diagnostic_scores = []

        for diagnosis, raw_score in scores.items():
            # Normalize to 0-1
            normalized = (raw_score - min_score) / score_range if score_range > 0 else 0.5

            # Get evidence breakdown
            _, breakdown = self._calculate_diagnosis_score(diagnosis)

            # Separate supporting and opposing
            supporting = [f for f, w in breakdown.items() if w > 0]
            opposing = [f for f, w in breakdown.items() if w < 0]

            diagnostic_score = DiagnosticScore(
                diagnosis=diagnosis,
                score=raw_score,
                confidence=max(0.0, min(1.0, normalized)),  # Clamp to 0-1
                supporting_features=supporting,
                opposing_features=opposing,
                score_breakdown=breakdown,
            )

            diagnostic_scores.append(diagnostic_score)

        # Sort by raw score (highest first)
        diagnostic_scores.sort(key=lambda x: x.score, reverse=True)

        return diagnostic_scores

    def _log_current_scores(self, ranked: List[DiagnosticScore]):
        """Log current diagnostic scores."""
        if not ranked:
            return

        score_lines = []
        for score in ranked:
            score_lines.append(f"{score.diagnosis} = {score.score:.1f}")

        log_msg = "Current Diagnostic Scores:\n" + "\n".join(score_lines)
        logger.info(log_msg)

    def get_ranked_differential(self) -> List[DiagnosticScore]:
        """Get last calculated differential ranking."""
        if not self.last_scores:
            return []

        # Return sorted by score
        return sorted(self.last_scores.values(), key=lambda x: x.score, reverse=True)

    def get_score_for_diagnosis(self, diagnosis: str) -> float:
        """Get current score for a specific diagnosis."""
        if diagnosis not in self.last_scores:
            return 0.0

        return self.last_scores[diagnosis].score

    def get_top_competitors(self, n: int = 2) -> List[str]:
        """Get top N diagnoses by score (used for selecting discriminators)."""
        ranked = self.get_ranked_differential()
        return [r.diagnosis for r in ranked[:n]]

    def get_score_delta(self, diagnosis: str, new_finding: str) -> float:
        """
        Predict how a new finding would change the score.

        Useful for question selection: which question discriminates best?
        """
        evidence = get_evidence_weight(diagnosis, new_finding)
        return evidence

    def format_for_api(self) -> Dict:
        """
        Format diagnostic scores for API response (debug output).

        Returns:
        {
            'hypotheses': [
                {
                    'diagnosis': 'probable_uip',
                    'score': 34.0,
                    'confidence': 0.92,
                    'supporting': [features],
                    'opposing': [features]
                },
                ...
            ]
        }
        """
        ranked = self.get_ranked_differential()

        return {
            "hypotheses": [
                {
                    "diagnosis": score.diagnosis,
                    "score": round(score.score, 1),
                    "confidence": round(score.confidence, 2),
                    "supporting_features": score.supporting_features,
                    "opposing_features": score.opposing_features,
                }
                for score in ranked
            ]
        }
