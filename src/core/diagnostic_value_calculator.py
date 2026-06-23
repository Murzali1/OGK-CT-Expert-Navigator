"""
Diagnostic Value Calculator

Вычисляет ценность каждого вопроса для дифференциации диагнозов.

Diagnostic Value (DV) определяет, насколько хорошо вопрос различает две гипотезы.

Формула:
DV = |evidence_weight(diagnosis_a, feature) - evidence_weight(diagnosis_b, feature)|

Пример:
- air_trapping для (probable_uip vs fibrotic_hp):
  - UIP: -8 (against)
  - HP: +10 (support)
  - DV = |-8 - 10| = 18 (высокая ценность)

- pleural_effusion для (probable_uip vs fibrotic_hp):
  - UIP: 0 (not in map)
  - HP: 0 (not in map)
  - DV = 0 (нет ценности)
"""

from typing import Optional, Dict, List
from .diagnostic_evidence_map import get_evidence_weight


class DiagnosticValueCalculator:
    """Calculates diagnostic value of features for distinguishing diagnoses."""

    def calculate_diagnostic_value(
        self, feature: str, diagnosis_a: str, diagnosis_b: str
    ) -> int:
        """
        Calculate diagnostic value of a feature for distinguishing two diagnoses.

        DV = |weight_a - weight_b|

        Higher value = better discriminator.

        Args:
            feature: Feature to evaluate
            diagnosis_a: First diagnosis
            diagnosis_b: Second diagnosis

        Returns:
            DV score (0-20 scale)
        """
        weight_a = get_evidence_weight(diagnosis_a, feature)
        weight_b = get_evidence_weight(diagnosis_b, feature)

        dv = abs(weight_a - weight_b)

        # Clamp to 0-20 scale
        return min(dv, 20)

    def rank_features_by_value(
        self, features: List[str], diagnosis_a: str, diagnosis_b: str
    ) -> List[tuple]:
        """
        Rank features by diagnostic value for distinguishing two diagnoses.

        Returns:
            List of (feature, dv_score) tuples, sorted by score descending
        """
        scored_features = []

        for feature in features:
            dv = self.calculate_diagnostic_value(feature, diagnosis_a, diagnosis_b)
            scored_features.append((feature, dv))

        # Sort by DV score descending
        scored_features.sort(key=lambda x: x[1], reverse=True)

        return scored_features

    def get_best_discriminator(
        self,
        features: List[str],
        diagnosis_a: str,
        diagnosis_b: str,
        answered_features: set,
    ) -> Optional[tuple]:
        """
        Get best unanswered discriminator between two diagnoses.

        Returns:
            (feature, dv_score) or None if all answered
        """
        ranked = self.rank_features_by_value(features, diagnosis_a, diagnosis_b)

        for feature, dv in ranked:
            # Check if already answered (positive or negative form)
            if feature not in answered_features and f"no_{feature}" not in answered_features:
                return (feature, dv)

        return None

    def get_top_discriminators(
        self,
        features: List[str],
        diagnosis_a: str,
        diagnosis_b: str,
        answered_features: set,
        count: int = 5,
    ) -> List[tuple]:
        """
        Get top N unanswered discriminators.

        Returns:
            List of (feature, dv_score) tuples
        """
        ranked = self.rank_features_by_value(features, diagnosis_a, diagnosis_b)

        top = []
        for feature, dv in ranked:
            if len(top) >= count:
                break
            if feature not in answered_features and f"no_{feature}" not in answered_features:
                top.append((feature, dv))

        return top

    def get_dv_for_all_pairs(
        self,
        feature: str,
        primary: str,
        alternatives: List[str],
    ) -> Dict[tuple, int]:
        """
        Get DV of a feature for all (primary vs alternative) pairs.

        Returns:
        {
            (primary, alt1): dv_score,
            (primary, alt2): dv_score,
            ...
        }
        """
        dv_scores = {}

        for alt in alternatives:
            dv = self.calculate_diagnostic_value(feature, primary, alt)
            dv_scores[(primary, alt)] = dv

        return dv_scores

    def categorize_dv(self, dv_score: int) -> str:
        """
        Categorize DV score severity.

        Returns: 'pathognomonic', 'very_high', 'high', 'medium', 'low', 'zero'
        """
        if dv_score >= 15:
            return "pathognomonic"
        elif dv_score >= 10:
            return "very_high"
        elif dv_score >= 5:
            return "high"
        elif dv_score > 0:
            return "medium"
        elif dv_score == 0:
            return "zero"
        else:
            return "negative"  # Should not happen
