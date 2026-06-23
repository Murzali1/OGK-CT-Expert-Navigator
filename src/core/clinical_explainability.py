"""
Clinical Explainability - Explains diagnostic reasoning in plain clinical language

Provides transparent explanation of why the system arrived at a particular diagnosis,
what evidence supports it, and what evidence weighs against alternatives.
"""

from typing import Dict, List, Optional, Tuple
from .clinical_language_map import (
    get_clinical_description,
    get_pattern_name,
    format_feature_list,
)


class DiagnosticExplainability:
    """Explains diagnostic reasoning in clinical terms."""

    def __init__(self):
        """Initialize explainability engine."""
        # Key clinical features for each diagnosis
        self.diagnostic_criteria = {
            "uip": {
                "hallmark_features": [
                    "honeycombing",
                    "traction_bronchiectasis",
                    "architectural_distortion",
                ],
                "supporting_features": [
                    "basal_predominance",
                    "subpleural_distribution",
                    "bilateral_symmetric",
                ],
                "excluding_features": [
                    "air_trapping",
                    "centrilobular_nodules",
                ],
                "clinical_summary": (
                    "Сотовое лёгкое (honeycombing) с тракционными бронхоэктазами "
                    "базально-субплевральной локализации — классический признак UIP."
                ),
            },
            "probable_uip": {
                "hallmark_features": [
                    "honeycombing",
                    "traction_bronchiectasis",
                    "architectural_distortion",
                ],
                "supporting_features": [
                    "basal_predominance",
                    "subpleural_distribution",
                    "bilateral_symmetric",
                ],
                "excluding_features": [
                    "air_trapping",
                    "centrilobular_nodules",
                    "extensive_ground_glass",
                ],
                "clinical_summary": (
                    "Сотовое лёгкое (honeycombing) с тракционными бронхоэктазами "
                    "базально-субплевральной локализации — классический признак UIP. "
                    "Наличие этих признаков в сочетании с отсутствием признаков, 'типичных "
                    "для других заболеваний, подтверждает диагноз."
                ),
            },
            "fibrotic_hp": {
                "hallmark_features": ["air_trapping", "mosaic_attenuation"],
                "supporting_features": [
                    "centrilobular_nodules",
                    "centrilobular_distribution",
                    "upper_mid_predominance",
                    "traction_bronchiectasis",
                ],
                "excluding_features": [
                    "honeycombing",
                    "basal_predominance",
                ],
                "clinical_summary": (
                    "Воздушная ловушка и мозаичная перестройка в сочетании с "
                    "центрилобулярными узелками в верхних долях — типичный паттерн "
                    "гиперчувствительного пневмонита. Отсутствие сотового лёгкого "
                    "помогает исключить UIP."
                ),
            },
            "fibrotic_nsip": {
                "hallmark_features": [
                    "ground_glass_predominance",
                    "reticulation",
                ],
                "supporting_features": [
                    "symmetric_distribution",
                    "subpleural_sparing",
                    "lower_lobe",
                ],
                "excluding_features": [
                    "honeycombing",
                    "air_trapping",
                ],
                "clinical_summary": (
                    "Преобладание матового стекла с ретикуляцией при сохранности "
                    "субплевральной зоны — основные критерии NSIP. Отсутствие сотовой "
                    "перестройки и воздушной ловушки исключает UIP и HP соответственно."
                ),
            },
            "organizing_pneumonia": {
                "hallmark_features": [
                    "consolidation",
                    "lobar_segmental",
                ],
                "supporting_features": [
                    "peribronchovascular",
                    "bronchocentric",
                ],
                "excluding_features": [
                    "honeycombing",
                    "air_trapping",
                ],
                "clinical_summary": (
                    "Консолидация долевого/сегментарного распределения с "
                    "перибронхиальной локализацией — типичный паттерн "
                    "организующейся пневмонии. Обычно обратима при адекватной терапии."
                ),
            },
            "localized_fibrotic_scar_pattern": {
                "hallmark_features": [
                    "scar_like_opacity",
                    "focal_distribution",
                ],
                "supporting_features": [
                    "unilateral",
                    "upper_lobe",
                ],
                "excluding_features": [
                    "bilateral_symmetric",
                    "diffuse",
                ],
                "clinical_summary": (
                    "Локальное рубцовое затемнение обычно указывает на хронический "
                    "инфильтрат или поствоспалительный рубец. Ограниченное распределение "
                    "исключает диффузное интерстициальное заболевание."
                ),
            },
        }

    def explain_diagnosis(
        self,
        primary_diagnosis: str,
        alternatives: List[str],
        findings: set,
        supporting_features: Dict[str, List[str]],
        conflicting_features: Dict[str, List[str]],
    ) -> Dict[str, str]:
        """Generate complete diagnostic explanation.

        Args:
            primary_diagnosis: Primary diagnosis ID
            alternatives: Alternative diagnosis IDs
            findings: All findings
            supporting_features: Features supporting diagnoses
            conflicting_features: Features conflicting with diagnoses

        Returns:
            Dict with detailed explanation sections

        Example:
            Returns:
            {
                "diagnostic_reasoning": "Система пришла к выводу о UIP на основании...",
                "supporting_evidence": "Следующие КТ-признаки поддерживают диагноз:...",
                "against_alternatives": "Альтернативные диагнозы менее вероятны потому что:...",
                "clinical_confidence": "Уровень уверенности: Высокий",
            }
        """
        result = {}

        # Main diagnostic reasoning
        result[
            "diagnostic_reasoning"
        ] = self._build_main_reasoning(primary_diagnosis, findings)

        # Supporting evidence
        result["supporting_evidence"] = self._build_supporting_evidence(
            primary_diagnosis, findings, supporting_features
        )

        # Why alternatives are excluded
        result["against_alternatives"] = self._build_exclusion_reasoning(
            primary_diagnosis, alternatives, conflicting_features
        )

        # Clinical confidence assessment
        result["confidence_summary"] = self._build_confidence_statement(
            primary_diagnosis, findings, supporting_features, conflicting_features
        )

        return result

    def _build_main_reasoning(self, diagnosis: str, findings: set) -> str:
        """Build main diagnostic reasoning paragraph.

        Example output:
        "Система пришла к выводу о типичном UIP-паттерне на основании выявления
        характерной триады признаков: сотовое лёгкое, тракционные бронхоэктазы и
        базально-субплевральное распределение."
        """
        pattern_name = get_pattern_name(diagnosis)
        clinical_info = self.diagnostic_criteria.get(diagnosis, {})
        summary = clinical_info.get("clinical_summary", "")

        return (
            f"Система пришла к выводу о {pattern_name} на основании КТ-признаков. "
            f"{summary}"
        )

    def _build_supporting_evidence(
        self,
        diagnosis: str,
        findings: set,
        supporting_features: Dict[str, List[str]],
    ) -> str:
        """Build section on supporting evidence.

        Example output:
        "Следующие КТ-признаки поддерживают диагноз:
        • Сотовое лёгкое — наиболее характерный признак
        • Тракционные бронхоэктазы
        • Базальное преобладание"
        """
        clinical_info = self.diagnostic_criteria.get(diagnosis, {})
        hallmarks = clinical_info.get("hallmark_features", [])
        support = clinical_info.get("supporting_features", [])

        lines = ["Следующие КТ-признаки поддерживают этот диагноз:", ""]

        # Hallmark features
        if hallmarks:
            lines.append("Характерные признаки:")
            for feature in hallmarks:
                if feature in findings:
                    desc = get_clinical_description(feature)
                    lines.append(f"  • {desc} — наиболее характерный признак")

        # Supporting features
        if support:
            lines.append("")
            lines.append("Дополнительные признаки:")
            for feature in support:
                if feature in findings:
                    desc = get_clinical_description(feature)
                    lines.append(f"  • {desc}")

        return "\n".join(lines)

    def _build_exclusion_reasoning(
        self, primary: str, alternatives: List[str], conflicting: Dict[str, List[str]]
    ) -> str:
        """Build explanation for why alternatives are excluded.

        Example output:
        "Альтернативные диагнозы менее вероятны потому что:

        Гиперчувствительный пневмонит:
        Исключается из-за отсутствия центрилобулярных узелков и выраженной
        воздушной ловушки, которые типичны для этого заболевания.

        NSIP:
        Менее вероятна из-за наличия сотового лёгкого и отсутствия явного
        матового стекла, более характерных для UIP."
        """
        if not alternatives:
            return ""

        lines = ["Альтернативные диагнозы менее вероятны потому что:", ""]

        for alt in alternatives:
            alt_name = get_pattern_name(alt)
            clinical_info = self.diagnostic_criteria.get(alt, {})
            excluding = clinical_info.get("excluding_features", [])

            lines.append(f"{alt_name}:")

            # List missing features
            missing_features = []
            for feature in clinical_info.get("hallmark_features", []):
                if feature not in conflicting.get(alt, []):
                    missing_features.append(feature)

            if missing_features:
                missing_text = format_feature_list(missing_features, as_text=True)
                lines.append(
                    f"  Отсутствуют характерные признаки: {missing_text.lower()}."
                )

            # List present excluding features
            present_excluding = []
            for feature in excluding:
                if feature in conflicting.get(alt, []):
                    present_excluding.append(feature)

            if present_excluding:
                excluding_text = format_feature_list(present_excluding, as_text=True)
                lines.append(f"  Наличие {excluding_text.lower()} исключает этот диагноз.")

            lines.append("")

        return "\n".join(lines).strip()

    def _build_confidence_statement(
        self,
        diagnosis: str,
        findings: set,
        supporting: Dict[str, List[str]],
        conflicting: Dict[str, List[str]],
    ) -> str:
        """Build confidence statement.

        Example output:
        "Уровень уверенности: Высокий (все ключевые признаки присутствуют, нет
        противоречивых признаков)"
        """
        clinical_info = self.diagnostic_criteria.get(diagnosis, {})
        hallmarks = clinical_info.get("hallmark_features", [])

        # Count hallmark features present
        hallmarks_present = sum(1 for f in hallmarks if f in findings)
        hallmark_ratio = hallmarks_present / len(hallmarks) if hallmarks else 0

        # Count supporting features
        support_present = len(supporting.get(diagnosis, []))

        # Determine confidence
        if hallmark_ratio >= 0.8 and support_present >= 2:
            confidence = "Высокая"
            reason = "все ключевые признаки присутствуют, нет противоречивых данных"
        elif hallmark_ratio >= 0.6 and support_present >= 1:
            confidence = "Хорошая"
            reason = "основные признаки присутствуют, некоторые дополнительные признаки видны"
        elif hallmark_ratio >= 0.4:
            confidence = "Умеренная"
            reason = "некоторые ключевые признаки присутствуют, требуется дополнительная информация"
        else:
            confidence = "Низкая"
            reason = "недостаточно характерных признаков"

        return (
            f"Уровень уверенности: {confidence}\n"
            f"Причина: {reason}"
        )

    def format_for_report(
        self,
        primary_diagnosis: str,
        alternatives: List[str],
        findings: set,
        supporting_features: Dict[str, List[str]],
        conflicting_features: Dict[str, List[str]],
    ) -> str:
        """Format explainability for inclusion in report.

        Returns:
            Formatted explanation section ready for report

        Example output:
        "ОБОСНОВАНИЕ ДИАГНОЗА:

        Система пришла к выводу о типичном UIP-паттерне на основании...
        [detailed reasoning]

        ПОДДЕРЖИВАЮЩИЕ ПРИЗНАКИ:
        • Сотовое лёгкое
        • Тракционные бронхоэктазы
        [etc]"
        """
        explanation = self.explain_diagnosis(
            primary_diagnosis, alternatives, findings, supporting_features, conflicting_features
        )

        lines = ["ОБОСНОВАНИЕ ДИАГНОЗА:", ""]
        lines.append(explanation["diagnostic_reasoning"])
        lines.append("")

        # Only add supporting evidence if it has content
        support_text = explanation["supporting_evidence"].strip()
        if support_text:
            lines.append(support_text)
            lines.append("")

        # Only add alternatives section if there's actual content
        against_text = explanation["against_alternatives"].strip()
        if against_text:
            lines.append("ИСКЛЮЧЕНИЕ АЛЬТЕРНАТИВ:")
            lines.append(against_text)
            lines.append("")

        lines.append(explanation["confidence_summary"])

        # Join and ensure no triple newlines
        result = "\n".join(lines)
        while "\n\n\n" in result:
            result = result.replace("\n\n\n", "\n\n")

        return result
