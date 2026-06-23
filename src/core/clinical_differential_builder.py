"""
Clinical Differential Builder - Formats differential diagnosis for clinical presentation

Converts raw differential diagnosis into structured clinical statements with supporting
and opposing findings, formatted as a radiologist would present them.
"""

from typing import Dict, List, Optional
from .clinical_language_map import (
    get_clinical_description,
    get_pattern_name,
    format_feature_list,
)


class ClinicalDifferentialBuilder:
    """Builds clinical differential diagnosis presentations."""

    def __init__(self):
        """Initialize builder."""
        pass

    def build_differential_statement(
        self,
        primary_diagnosis: str,
        alternative_diagnoses: List[str],
        supporting_findings: Dict[str, List[str]],
        conflicting_findings: Dict[str, List[str]],
        findings: set,
    ) -> Dict[str, str]:
        """Build clinical differential diagnosis statements.

        Args:
            primary_diagnosis: Primary diagnosis ID
            alternative_diagnoses: List of alternative diagnosis IDs
            supporting_findings: Dict of diagnosis → supporting feature list
            conflicting_findings: Dict of diagnosis → conflicting feature list
            findings: Set of all current findings

        Returns:
            Dict with primary_statement and alternatives_statements

        Example:
            Returns:
            {
                "primary_statement": "Типичный UIP-паттерн интерстициального заболевания лёгких.",
                "supporting_findings": [
                    "• Сотовое лёгкое",
                    "• Тракционные бронхоэктазы",
                    "• Базальное преобладание",
                ],
                "conflicting_findings": [],
                "alternatives": [
                    {
                        "diagnosis": "Фиброзная неспецифическая интерстициальная пневмония",
                        "reason": "Менее вероятна из-за отсутствия субплеврального щажения",
                        "key_differences": [
                            "Отсутствие матового стекла как преобладающего компонента",
                        ]
                    }
                ]
            }
        """
        result = {}

        # Primary diagnosis statement
        result["primary_statement"] = self._build_primary_statement(primary_diagnosis)

        # Supporting findings for primary diagnosis
        primary_support = supporting_findings.get(primary_diagnosis, [])
        result["supporting_findings"] = self._format_findings_list(primary_support)

        # Conflicting findings against primary
        primary_conflicts = conflicting_findings.get(primary_diagnosis, [])
        result["conflicting_findings"] = self._format_findings_list(
            primary_conflicts, as_opposing=True
        )

        # Alternative diagnoses with reasoning
        result["alternatives"] = self._build_alternatives_section(
            primary_diagnosis,
            alternative_diagnoses,
            supporting_findings,
            conflicting_findings,
            findings,
        )

        return result

    def _build_primary_statement(self, diagnosis: str) -> str:
        """Build statement for primary diagnosis.

        Example output:
        "Типичный UIP-паттерн интерстициального заболевания лёгких."
        """
        pattern_name = get_pattern_name(diagnosis, full=False)
        return f"Наиболее соответствует {pattern_name}."

    def _format_findings_list(
        self, findings: List[str], as_opposing: bool = False
    ) -> List[str]:
        """Format findings as bulleted clinical list.

        Args:
            findings: List of feature IDs
            as_opposing: If True, format as opposing findings

        Returns:
            List of formatted finding statements

        Example:
            findings = ["honeycombing", "traction_bronchiectasis"]
            Returns: [
                "• Участки сотовой перестройки лёгочной ткани",
                "• Тракционные бронхоэктазы"
            ]
        """
        result = []
        for finding in findings:
            description = get_clinical_description(finding)
            if description:
                # Capitalize first letter for consistency
                text = description[0].upper() + description[1:]
                result.append(f"• {text}")

        return result

    def _build_alternatives_section(
        self,
        primary_diagnosis: str,
        alternatives: List[str],
        supporting_findings: Dict[str, List[str]],
        conflicting_findings: Dict[str, List[str]],
        findings: set,
    ) -> List[Dict]:
        """Build alternative diagnoses with reasoning.

        Args:
            primary_diagnosis: Primary diagnosis ID
            alternatives: List of alternative diagnosis IDs
            supporting_findings: Dict of diagnosis → supporting features
            conflicting_findings: Dict of diagnosis → conflicting features
            findings: All current findings

        Returns:
            List of alternative diagnosis statements

        Example:
            Returns: [
                {
                    "diagnosis": "Фиброзная неспецифическая интерстициальная пневмония",
                    "order": 2,
                    "reason": "NSIP демонстрирует сходные признаки, однако характеризуется...",
                    "supporting_features": [
                        "Симметричное распределение",
                        "Субплевральное щажение"
                    ],
                    "key_differences": [
                        "Отсутствие сотовой перестройки",
                        "Выраженность матового стекла"
                    ]
                }
            ]
        """
        alternatives_list = []

        for order, alt_diagnosis in enumerate(alternatives, start=2):
            alt_name = get_pattern_name(alt_diagnosis, full=True)

            # Get supporting and conflicting for this alternative
            alt_support = supporting_findings.get(alt_diagnosis, [])
            alt_conflicts = conflicting_findings.get(alt_diagnosis, [])

            # Build reasoning
            reason = self._build_reasoning(
                primary_diagnosis, alt_diagnosis, alt_conflicts, findings
            )

            alternatives_list.append(
                {
                    "diagnosis": alt_name,
                    "order": order,
                    "reason": reason,
                    "supporting_features": self._format_findings_list(alt_support),
                    "key_differences": self._format_findings_list(
                        alt_conflicts, as_opposing=True
                    ),
                }
            )

        return alternatives_list

    def _build_reasoning(
        self,
        primary: str,
        alternative: str,
        alt_conflicts: List[str],
        findings: set,
    ) -> str:
        """Build explanation for why alternative is less likely.

        Args:
            primary: Primary diagnosis
            alternative: Alternative diagnosis
            alt_conflicts: Features that conflict with alternative
            findings: All findings

        Returns:
            Clinical reasoning statement

        Example output:
        "NSIP демонстрирует сходные КТ-признаки, однако его вероятность меньше
        из-за наличия сотовой перестройки и базального преобладания, которые более
        специфичны для UIP-паттерна."
        """
        # Map diagnosis pairs to clinical reasoning
        reasoning_map = {
            ("probable_uip", "fibrotic_nsip"): (
                "NSIP демонстрирует сходные КТ-признаки интерстициальных "
                "изменений, однако его вероятность меньше из-за наличия признаков, "
                "более специфичных для UIP-паттерна."
            ),
            ("probable_uip", "fibrotic_hp"): (
                "Гиперчувствительный пневмонит можно исключить из-за наличия "
                "сотовой перестройки и отсутствия выраженной воздушной ловушки и "
                "центрилобулярных узелков, характерных для этого диагноза."
            ),
            ("fibrotic_hp", "probable_uip"): (
                "UIP-паттерн менее вероятен из-за отсутствия сотовой перестройки "
                "и наличия признаков, более типичных для гиперчувствительного пневмонита."
            ),
            ("fibrotic_nsip", "probable_uip"): (
                "UIP-паттерн менее вероятен из-за отсутствия характерной сотовой "
                "перестройки и наличия более выраженного матового стекла."
            ),
        }

        key = (primary, alternative)
        if key in reasoning_map:
            return reasoning_map[key]

        # Fallback reasoning
        alt_name = get_pattern_name(alternative)
        return f"{alt_name} менее вероятен при данной КТ-картине."

    def format_for_report(
        self,
        primary_diagnosis: str,
        alternative_diagnoses: List[str],
        supporting_findings: Dict[str, List[str]],
        conflicting_findings: Dict[str, List[str]],
        findings: set,
    ) -> str:
        """Format differential for inclusion in radiological report.

        Returns:
            Formatted differential section ready for report

        Example output:
        "ДИФФЕРЕНЦИАЛЬНЫЙ ДИАГНОЗ:

        1. Типичный UIP-паттерн интерстициального заболевания лёгких.
        Поддерживающие признаки:
        • Сотовое лёгкое
        • Тракционные бронхоэктазы
        • Базальное преобладание

        2. Фиброзная неспецифическая интерстициальная пневмония.
        Менее вероятна из-за наличия признаков, более специфичных для UIP-паттерна."
        """
        diff_statement = self.build_differential_statement(
            primary_diagnosis,
            alternative_diagnoses,
            supporting_findings,
            conflicting_findings,
            findings,
        )

        lines = ["ДИФФЕРЕНЦИАЛЬНЫЙ ДИАГНОЗ:", ""]

        # Primary diagnosis
        lines.append(f"1. {diff_statement['primary_statement']}")

        if diff_statement["supporting_findings"]:
            lines.append("Поддерживающие признаки:")
            lines.extend(diff_statement["supporting_findings"])
            lines.append("")

        # Alternative diagnoses
        for alt in diff_statement["alternatives"]:
            lines.append(f"{alt['order']}. {alt['diagnosis']}.")
            lines.append(alt["reason"])
            if alt["key_differences"]:
                lines.append("Особенности:")
                lines.extend(alt["key_differences"])
            lines.append("")

        return "\n".join(lines).strip()
