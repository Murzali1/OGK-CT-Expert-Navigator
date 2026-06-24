"""
Diagnostic Sufficiency Engine

Определяет, достаточно ли диагностических данных для уверенного вывода.

Фундаментальная идея:
Эксперт завершает рассуждение не когда кончились вопросы,
а когда собран достаточный объём диагностически значимых данных.

Для каждого диагноза определены:
1. required_features - ОБЯЗАТЕЛЬНЫ для постановки диагноза
2. strong_support_features - УСИЛИВАЮТ уверенность
3. critical_exclusion_features - ПРОТИВОРЕЧАТ диагнозу (должны отсутствовать)
"""

from typing import Dict, List, Optional, Set
from dataclasses import dataclass
from enum import Enum

from .diagnostic_evidence_map import get_evidence_weight


class ConfidenceLevel(Enum):
    """Уровни уверенности в диагнозе."""

    LOW = "low"  # < 30% уверенности
    MODERATE = "moderate"  # 30-70%
    HIGH = "high"  # > 70%


@dataclass
class DiagnosticSufficiencyProfile:
    """Профиль достаточности для одного диагноза."""

    diagnosis: str
    required_features: Dict[str, str]  # {feature: description}
    strong_support_features: Dict[str, str]  # {feature: description}
    critical_exclusion_features: Dict[str, str]  # {feature: reason_to_exclude}
    confidence_threshold: float = 0.65  # Порог уверенности для "sufficient"


# =========================================================================
# SUFFICIENCY PROFILES FOR ILD DIAGNOSES
# =========================================================================

SUFFICIENCY_PROFILES = {
    "probable_uip": DiagnosticSufficiencyProfile(
        diagnosis="probable_uip",
        required_features={
            "honeycombing OR traction_bronchiectasis": "Архитектурная деформация",
            "basal_predominance": "Базальное преобладание",
            "subpleural_distribution": "Субплевральное распределение",
        },
        strong_support_features={
            "architectural_distortion": "Деформация архитектоники",
            "reticulation": "Ретикуляция",
            "bilateral_symmetric": "Двусторонняя симметричность",
            "traction_bronchiectasis": "Тракционные бронхоэктазы",
        },
        critical_exclusion_features={
            "marked_air_trapping": "Выраженный воздушный тренд противоречит UIP",
            "diffuse_mosaic_attenuation": "Мозаичная аттенюация указывает на другой диагноз",
            "centrilobular_nodules": "Центрилобулярные узелки указывают на HP",
        },
        confidence_threshold=0.65,
    ),

    "fibrotic_nsip": DiagnosticSufficiencyProfile(
        diagnosis="fibrotic_nsip",
        required_features={
            "reticulation": "Ретикуляция",
            "ground_glass_predominance": "Преобладание матового стекла",
            "symmetric_distribution": "Симметричное распределение",
        },
        strong_support_features={
            "subpleural_sparing": "Субплевральное щажение (КЛЮЧЕВОЙ ПРИЗНАК NSIP)",
            "fine_reticulation": "Тонкая ретикуляция",
            "lower_lobe_predominance": "Преобладание в нижних долях",
        },
        critical_exclusion_features={
            "honeycombing": "Сотовое лёгкое противоречит NSIP",
            "advanced_honeycombing": "Продвинутое сотовое лёгкое исключает NSIP",
            "marked_air_trapping": "Выраженный air_trapping указывает на HP",
        },
        confidence_threshold=0.70,
    ),

    "fibrotic_hp": DiagnosticSufficiencyProfile(
        diagnosis="fibrotic_hp",
        required_features={
            "air_trapping": "Воздушный тренд (КЛЮЧЕВОЙ ПРИЗНАК)",
            "mosaic_attenuation": "Мозаичная аттенюация",
        },
        strong_support_features={
            "centrilobular_nodules": "Центрилобулярные узелки",
            "upper_mid_predominance": "Преобладание в верхних/средних долях",
            "subpleural_sparing": "Субплевральное щажение",
            "fibrosis": "Фиброз",
        },
        critical_exclusion_features={
            "classic_honeycombing": "Классическое сотовое лёгкое указывает на UIP",
            "basal_predominance": "Базальное преобладание противоречит HP",
            "lower_lobe_predominance": "Преобладание в нижних долях противоречит HP",
        },
        confidence_threshold=0.70,
    ),

    "localized_fibrotic_scar_pattern": DiagnosticSufficiencyProfile(
        diagnosis="localized_fibrotic_scar_pattern",
        required_features={
            "unilateral_or_focal": "Односторонность или очаговость",
            "scar_like_opacity": "Рубцовая тень",
        },
        strong_support_features={
            "upper_lobe_predominance": "Преобладание в верхней доле",
            "mid_lobe_location": "Локализация в средней доле",
            "architectural_distortion": "Деформация архитектоники",
        },
        critical_exclusion_features={
            "bilateral_widespread": "Двусторонние изменения исключают рубец",
            "lower_lobe_predominance": "Преобладание в нижних долях противоречит рубцу",
            "diffuse_distribution": "Диффузное распределение исключает локализованный рубец",
        },
        confidence_threshold=0.70,
    ),

    "organizing_pneumonia": DiagnosticSufficiencyProfile(
        diagnosis="organizing_pneumonia",
        required_features={
            "consolidation_lobar_or_segmental": "Долевая или сегментарная консолидация",
        },
        strong_support_features={
            "bronchocentric_pattern": "Бронхоцентрическое распределение",
            "air_bronchogram": "Air bronchogram",
            "peribronchovascular_distribution": "Перибронховаскулярное распределение",
        },
        critical_exclusion_features={
            "honeycombing": "Сотовое лёгкое исключает OP",
            "traction_bronchiectasis": "Тракционные бронхоэктазы указывают на фиброз",
            "advanced_fibrosis": "Продвинутый фиброз исключает OP",
        },
        confidence_threshold=0.70,
    ),
}


class DiagnosticSufficiencyEngine:
    """
    Оценивает достаточность диагностических данных.

    Использует профили sufficiency для каждого диагноза и текущие находки.
    """

    def __init__(self, registry=None):
        """Инициализация с профилями достаточности.

        Args:
            registry: Optional ClinicalFactsRegistry for checking derived features
        """
        self.profiles = SUFFICIENCY_PROFILES
        self.registry = registry

    def evaluate_sufficiency(
        self,
        findings: Set[str],
        leading_diagnosis: str,
        alternatives: List[str],
        registry=None,
    ) -> Dict:
        """
        Оценить достаточность диагностических данных.

        Args:
            findings: Set of all findings gathered
            leading_diagnosis: Primary diagnosis candidate
            alternatives: Alternative diagnoses
            registry: Optional ClinicalFactsRegistry for checking registered facts (including derived features)

        Returns:
        {
            'sufficient': bool,
            'leading_diagnosis': str,
            'confidence_level': 'low'|'moderate'|'high',
            'required_features_met': list,
            'required_features_missing': list,
            'strong_support_count': int,
            'critical_exclusions_violated': list,
            'missing_high_value_features': list,
            'reason': str
        }
        """

        # Early sufficiency rule for UIP pattern (only if UIP is the leading diagnosis)
        if leading_diagnosis == "probable_uip":
            uip_early = self._check_uip_early_sufficiency(findings, registry)
            if uip_early:
                return uip_early

        if leading_diagnosis not in self.profiles:
            return {
                "sufficient": False,
                "leading_diagnosis": leading_diagnosis,
                "confidence_level": "low",
                "required_features_met": [],
                "required_features_missing": [],
                "strong_support_count": 0,
                "critical_exclusions_violated": [],
                "missing_high_value_features": [],
                "reason": f"No sufficiency profile for {leading_diagnosis}",
            }

        profile = self.profiles[leading_diagnosis]

        # Check required features
        required_met, required_missing = self._check_required_features(findings, profile)

        # Check strong support features
        strong_support_count = self._count_strong_support(findings, profile)

        # Check critical exclusions
        critical_violations = self._check_critical_exclusions(findings, profile)

        # Calculate confidence
        confidence = self._calculate_confidence(
            len(required_met),
            len(profile.required_features),
            strong_support_count,
            len(critical_violations),
        )

        # Determine if sufficient
        is_sufficient = (
            len(required_missing) == 0
            and confidence >= profile.confidence_threshold
            and len(critical_violations) == 0
        )

        # Build reason
        reason = self._build_reason(
            is_sufficient, required_met, required_missing, strong_support_count, critical_violations
        )

        return {
            "sufficient": is_sufficient,
            "leading_diagnosis": leading_diagnosis,
            "confidence_level": self._categorize_confidence(confidence),
            "required_features_met": required_met,
            "required_features_missing": required_missing,
            "strong_support_count": strong_support_count,
            "critical_exclusions_violated": critical_violations,
            "confidence_score": round(confidence, 2),
            "reason": reason,
        }

    def _check_uip_early_sufficiency(self, findings: Set[str], registry=None) -> Optional[Dict]:
        """
        Check if UIP minimum sufficient set is present (early termination rule).

        UIP pattern is mathematically secured when:
        - honeycombing (pathognomonic for UIP) in findings
        - traction_bronchiectasis (pathognomonic for UIP) in findings
        - basal_predominance (location-derived from location context) in registry
        - subpleural_distribution (location-derived from location context) in registry
        - bilateral_distribution OR symmetric_distribution (location-derived from location context) in registry

        CRITICAL SAFETY RULE (Session 19 fix):
        - Honeycombing ONLY in focal regions is NOT UIP (requires clarification)
        - UIP requires bilateral/diffuse involvement

        This is NOT a partial diagnosis — with these findings, UIP is the only viable diagnosis.

        Args:
            findings: Raw findings from user
            registry: ClinicalFactsRegistry containing registered facts (including derived location features)

        Returns:
            Dict with sufficiency result if UIP minimum set detected, None otherwise
        """
        # Check architectural findings (must be explicitly stated)
        architectural_findings = {"honeycombing", "traction_bronchiectasis"}
        if not architectural_findings.issubset(findings):
            return None

        # CRITICAL SAFETY CHECK (Session 19): Reject focal honeycombing without bilateral evidence
        # Focal honeycombing alone is NOT sufficient for UIP diagnosis
        if "focal_process" in findings or "asymmetric_distribution" in findings:
            # Focal/asymmetric pattern present - must have bilateral indicator to qualify
            has_bilateral = "bilateral_distribution" in findings or "symmetric_distribution" in findings
            if not has_bilateral:
                # Focal honeycombing without bilateral evidence - INSUFFICIENT
                return None

        # Check location-derived features in registry (if registry provided)
        if registry:
            location_features_required = {
                "basal_predominance",
                "subpleural_distribution",
            }
            location_discriminators = {"bilateral_distribution", "symmetric_distribution"}

            # Get all known facts from registry
            known_facts = registry.get_known_facts()
            known_concepts = set(known_facts.keys())

            # Check if all required location features are registered
            if not location_features_required.issubset(known_concepts):
                return None

            # Check if at least one location discriminator is registered
            if not any(disc in known_concepts for disc in location_discriminators):
                return None

            # CRITICAL SAFETY CHECK (Session 19): Check registry for focal constraint
            # If registry indicates focal extent without bilateral, reject
            if "focal_process" in known_concepts and "focal_extent" in known_concepts:
                if not any(disc in known_concepts for disc in location_discriminators):
                    return None

            # UIP early sufficiency detected
            return {
                "sufficient": True,
                "leading_diagnosis": "probable_uip",
                "confidence_level": "high",
                "required_features_met": list(architectural_findings),
                "required_features_missing": [],
                "strong_support_count": 0,
                "critical_exclusions_violated": [],
                "missing_high_value_features": [],
                "confidence_score": 0.95,
                "reason": "✓ UIP pattern mathematically secured: honeycombing + traction + basal + subpleural + (bilateral|symmetric)",
            }

        # If no registry provided, can't check derived features
        return None

    def _check_required_features(
        self, findings: Set[str], profile: DiagnosticSufficiencyProfile
    ) -> tuple:
        """
        Check which required features are present.

        Handles OR conditions (e.g., "honeycombing OR traction_bronchiectasis")

        Returns:
            (met_features, missing_features)
        """
        met = []
        missing = []

        for feature_expr in profile.required_features.keys():
            if " OR " in feature_expr:
                # Handle OR condition
                parts = [p.strip() for p in feature_expr.split(" OR ")]
                if any(part in findings for part in parts):
                    met.append(feature_expr)
                else:
                    missing.append(feature_expr)
            else:
                # Simple feature check
                if feature_expr in findings or f"no_{feature_expr}" in findings:
                    met.append(feature_expr)
                else:
                    missing.append(feature_expr)

        return met, missing

    def _count_strong_support(
        self, findings: Set[str], profile: DiagnosticSufficiencyProfile
    ) -> int:
        """Count how many strong support features are present."""
        count = 0
        for feature in profile.strong_support_features.keys():
            if feature in findings:
                count += 1
        return count

    def _check_critical_exclusions(
        self, findings: Set[str], profile: DiagnosticSufficiencyProfile
    ) -> List[str]:
        """
        Check if any critical exclusion features are present.

        Returns list of violated exclusions.
        """
        violations = []
        for feature in profile.critical_exclusion_features.keys():
            if feature in findings:
                violations.append(feature)
        return violations

    def _calculate_confidence(
        self, required_met: int, required_total: int, strong_support: int, critical_violations: int
    ) -> float:
        """
        Calculate confidence score (0-1).

        Formula:
        - All required met (no violations): base 0.7
        - Partial required met: scaled from 0.3 to 0.7
        - Strong support: +0.05 per feature (max 3)
        - Critical exclusions: -0.15 per violation
        """
        # Base confidence from required features
        if required_total == 0:
            required_score = 0.7
        else:
            required_ratio = required_met / required_total
            # If all required met: 0.7
            # If 2/3 met: 0.6
            # If 1/3 met: 0.5
            required_score = 0.4 + (required_ratio * 0.3)

        # Bonus for strong support features
        strong_support_bonus = min(strong_support * 0.05, 0.15)  # Max +0.15

        # Penalty for critical exclusions
        violations_penalty = min(critical_violations * 0.15, 0.5)

        confidence = required_score + strong_support_bonus - violations_penalty

        return max(0.0, min(confidence, 1.0))

    def _categorize_confidence(self, confidence: float) -> str:
        """Categorize confidence score."""
        if confidence >= 0.7:
            return "high"
        elif confidence >= 0.4:
            return "moderate"
        else:
            return "low"

    def _build_reason(
        self,
        is_sufficient: bool,
        required_met: List[str],
        required_missing: List[str],
        strong_support_count: int,
        critical_violations: List[str],
    ) -> str:
        """Build human-readable reason for sufficiency decision."""
        if is_sufficient:
            msg = f"✓ Достаточно данных: все требуемые признаки присутствуют ({len(required_met)})"
            if strong_support_count > 0:
                msg += f", дополнительно подтверждено {strong_support_count} вспомогательными признаками"
            msg += "."
            return msg

        if required_missing:
            missing_str = ", ".join(required_missing[:2])
            return f"✗ Недостаточно данных: отсутствуют критические признаки: {missing_str}"

        if critical_violations:
            violations_str = ", ".join(critical_violations[:2])
            return f"✗ Противоречивые данные: присутствуют исключающие признаки: {violations_str}"

        return "✗ Недостаточная уверенность в диагнозе"

    def get_missing_high_value_features(
        self, leading_diagnosis: str, alternative: str, findings: Set[str]
    ) -> List[str]:
        """
        Get missing high-value features for distinguishing diagnoses.

        Useful for question selection when sufficiency not reached.
        """
        if leading_diagnosis not in self.profiles:
            return []

        profile = self.profiles[leading_diagnosis]
        missing = []

        # Check required features
        for feature_expr in profile.required_features.keys():
            if " OR " not in feature_expr:
                if feature_expr not in findings and f"no_{feature_expr}" not in findings:
                    missing.append(feature_expr)
            else:
                parts = [p.strip() for p in feature_expr.split(" OR ")]
                if not any(part in findings for part in parts):
                    missing.append(feature_expr)

        # Check strong support
        for feature in profile.strong_support_features.keys():
            if feature not in findings and len(missing) < 5:
                missing.append(feature)

        return missing[:5]  # Return top 5 missing features
