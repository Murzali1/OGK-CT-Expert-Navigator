"""Report Engine - Generates radiological reports from findings and diagnoses.

Core responsibility: Transform clinical findings, detected syndromes, and differential
diagnoses into a structured radiological report with description, differential diagnosis,
impression, and diagnostic justification.

Phase 6 Enhancement:
- Clinical Language Layer: professional Russian radiological terminology
- Description Builder: location + pattern + characteristics → fluent clinical prose
- Differential Builder: structured clinical differential with reasoning
- Explainability: transparent diagnostic reasoning for clinician review
- All output matches professional radiologist's language and style
"""

import json
from pathlib import Path
from typing import Dict, List, Optional, Set
from src.core.semantic_layer import SemanticLayer
from src.core.clinical_language_map import (
    get_clinical_description,
    get_pattern_name,
    get_impression,
)
from src.core.clinical_description_builder import ClinicalDescriptionBuilder
from src.core.clinical_differential_builder import ClinicalDifferentialBuilder
from src.core.clinical_explainability import DiagnosticExplainability


class ReportEngine:
    """Generates structured radiological reports with clinical language."""

    def __init__(self, patterns_dir: Optional[str] = None):
        """Initialize Report Engine with pattern definitions.

        Args:
            patterns_dir: Path to directory containing pattern JSON files.
                         Defaults to src/data/patterns/
        """
        if patterns_dir is None:
            current_dir = Path(__file__).parent
            patterns_dir = current_dir.parent / "data" / "patterns"

        self.patterns_dir = Path(patterns_dir)
        self.patterns: Dict[str, dict] = {}
        self.semantic_layer = SemanticLayer()
        self.description_builder = ClinicalDescriptionBuilder()
        self.differential_builder = ClinicalDifferentialBuilder()
        self.explainability = DiagnosticExplainability()
        self._load_patterns()

    def _load_patterns(self) -> None:
        """Load pattern definitions for report phrases."""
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

    def generate_report(self,
                       findings: Set[str],
                       syndromes: List[str],
                       differential: Dict,
                       location_context: Optional[Dict] = None,
                       structured_findings: Optional[List] = None) -> Dict[str, str]:
        """Generate complete radiological report with clinical language.

        Args:
            findings: Set of confirmed finding IDs
            syndromes: List of detected syndrome names
            differential: Dictionary with primary_candidate, alternative_candidates, etc.
            location_context: Location information (laterality, distribution, etc.)
            structured_findings: Optional list of structured findings for multi-track detection

        Returns:
            Dictionary with report sections:
            - description: Clinical description in professional Russian
            - differential_diagnosis: Formatted differential with clinical reasoning
            - impression: Professional clinical impression
            - diagnostic_justification: Transparent diagnostic reasoning
            - multi_track_statement: Optional statement for multi-track cases
        """
        findings = set(findings) if findings else set()
        syndromes = list(syndromes) if syndromes else []
        location_context = location_context or {}
        structured_findings = structured_findings or []

        # Generate sections using clinical builders
        description = self._generate_clinical_description(findings, location_context)
        differential_diagnosis = self._generate_clinical_differential(
            findings, differential, syndromes
        )
        impression = self._generate_clinical_impression(syndromes, differential)
        diagnostic_justification = self._generate_diagnostic_reasoning(
            findings, syndromes, differential
        )

        # Add multi-track independence statement if applicable
        multi_track_statement = ""
        if len(structured_findings) >= 2:
            multi_track_statement = (
                "\n\nВыявленные изменения расположены в разных анатомических зонах и имеют различный "
                "морфологический паттерн, поэтому их следует рассматривать как независимые патологические "
                "процессы, если клинические данные не указывают на единый процесс."
            )

        result = {
            "description": description,
            "differential_diagnosis": differential_diagnosis,
            "impression": impression,
            "diagnostic_justification": diagnostic_justification
        }

        if multi_track_statement:
            result["multi_track_statement"] = multi_track_statement

        # VALIDATION GATE: Check report content before returning
        validation_result = self._validate_report_content(result)
        if not validation_result["valid"]:
            # Report failed validation - log issues but don't fail
            print(f"[REPORT VALIDATION] Issues found: {validation_result['issues']}")
            # Mark report with validation status for caller to decide
            result["validation_status"] = validation_result

        return result

    def _generate_clinical_description(self, findings: Set[str], location_context: Optional[Dict] = None) -> str:
        """Generate professional clinical description using Clinical Description Builder.

        Transforms technical feature IDs into fluent, natural clinical prose that
        reads like a professional radiologist's CT report findings section.

        Example output:
        "В обоих лёгких преимущественно в нижних долях определяются ретикулярные
        изменения, тракционные бронхоэктазы и участки сотовой перестройки лёгочной
        ткани с деформацией архитектоники."
        """
        if not findings:
            return "КТ-данные легких: без выраженных патологических изменений."

        # Use Clinical Description Builder for fluent prose
        description = self.description_builder.build_description(
            findings,
            location_context=location_context or {}
        )

        if description:
            return f"КТ-данные легких: {description}"
        else:
            return "КТ-данные легких: выявлены патологические изменения лёгочной паренхимы."

    def _generate_clinical_differential(self, findings: Set[str],
                                        differential: Dict,
                                        syndromes: List[str] = None) -> str:
        """Generate clinical differential diagnosis using Clinical Differential Builder.

        Formats differential as professional clinical statements with supporting
        and opposing findings, diagnostic reasoning, and alternatives.

        Example output:
        "ДИФФЕРЕНЦИАЛЬНЫЙ ДИАГНОЗ:

        1. Типичный UIP-паттерн интерстициального заболевания лёгких.
        Поддерживающие признаки:
        • Сотовое лёгкое
        • Тракционные бронхоэктазы
        • Базальное преобладание

        2. Фиброзная неспецифическая интерстициальная пневмония.
        Менее вероятна из-за наличия признаков, более специфичных для UIP."
        """
        primary = differential.get('primary_candidate')
        alternatives = differential.get('alternative_candidates', [])
        supporting = differential.get('supporting_findings', {})
        conflicting = differential.get('conflicting_findings', {})

        if not primary:
            # When no primary diagnosis, provide clinical correlation context instead of uncertainty phrase
            return "Дифференциальный диагноз: Выявленные признаки неспецифичны. Требуется клинико-лабораторная корреляция."

        # Use Clinical Differential Builder
        report_text = self.differential_builder.format_for_report(
            primary,
            alternatives or [],
            supporting or {},
            conflicting or {},
            findings
        )

        return report_text

    def _generate_clinical_impression(self, syndromes: List[str], differential: Dict = None) -> str:
        """Generate professional clinical impression using predefined templates.

        Returns impression that matches professional radiologist's reporting style.
        Only outputs "Требуется дополнительная оценка" if confidence is genuinely low.

        Example outputs:
        - "КТ-картина наиболее соответствует типичному UIP-паттерну интерстициального заболевания лёгких."
        - "КТ-картина наиболее соответствует фиброзному гиперчувствительному пневмониту."
        - "Локальные фиброзные изменения рубцового характера, вероятнее поствоспалительного генеза."
        """
        differential = differential or {}
        primary_dx = differential.get('primary_candidate')

        if not primary_dx:
            # Only output uncertainty when truly uncertain, not for ALL missing diagnoses
            # For many findings, absence of a confident diagnosis doesn't mean report is incomplete
            return "Заключение: КТ-картина требует клинико-лабораторной корреляции для окончательного диагноза."

        # Use Clinical Language Map for impression
        impression = get_impression(primary_dx)

        if impression:
            return f"Заключение: {impression}"
        else:
            # Fallback: use pattern name
            pattern_name = get_pattern_name(primary_dx, full=True)
            return f"Заключение: КТ-картина соответствует {pattern_name}."

    def _generate_diagnostic_reasoning(self, findings: Set[str], syndromes: List[str], differential: Dict) -> str:
        """Generate transparent diagnostic reasoning explanation using Explainability builder.

        Explains why the system arrived at this diagnosis, what evidence supports it,
        and why alternatives are less likely. Written for clinician review.

        Example section:
        "ОБОСНОВАНИЕ ДИАГНОЗА:

        Система пришла к выводу о типичном UIP-паттерне на основании КТ-признаков.
        Сотовое лёгкое (honeycombing) с тракционными бронхоэктазами базально-субплевральной
        локализации — классический признак UIP...

        ПОДДЕРЖИВАЮЩИЕ ПРИЗНАКИ:
        • Сотовое лёгкое — наиболее характерный признак
        • Тракционные бронхоэктазы
        • Базальное преобладание

        ИСКЛЮЧЕНИЕ АЛЬТЕРНАТИВ:
        Фиброзная неспецифическая интерстициальная пневмония:
        Отсутствуют характерные признаки: матовое стекло, симметричное распределение."
        """
        primary_dx = differential.get('primary_candidate')
        alternatives = differential.get('alternative_candidates', [])
        supporting = differential.get('supporting_findings', {})
        conflicting = differential.get('conflicting_findings', {})

        if not primary_dx:
            return "Обоснование: Выявленные изменения требуют клинико-лабораторной корреляции для уточнения диагноза."

        # Use Explainability builder
        reasoning_section = self.explainability.format_for_report(
            primary_dx,
            alternatives or [],
            findings,
            supporting or {},
            conflicting or {}
        )

        return reasoning_section

    def _generate_diagnostic_justification(self, findings: Set[str]) -> str:
        """Generate diagnostic justification with proper clinical terminology.

        Lists findings that form the basis of the diagnosis using professional
        Russian radiological terminology. Separates supporting and excluding findings
        for clearer clinical reasoning.
        """
        if not findings:
            return "Основанием для заключения служит отсутствие выраженных патологических изменений."

        # Filter to clinically significant findings (remove characteristic modifiers like _focal, _mild, etc.)
        base_findings = {f for f in findings
                        if not any(keyword in f for keyword in ['_subpleural', '_upper', '_lower', '_focal', '_localized', '_bilateral', '_unilateral', '_mild', '_moderate', '_severe', '_with_']
                                   ) or f.startswith('no_') or f in ['traction_bronchiectasis', 'honeycombing', 'reticulation', 'consolidation', 'ground_glass', 'air_trapping', 'architectural_distortion', 'cavitation']}

        if not base_findings:
            return "Основанием для заключения служат выявленные изменения в легочной паренхиме."

        # Separate positive and negative findings
        positive_findings = [f for f in base_findings if not f.startswith('no_')]
        negative_findings = [f for f in base_findings if f.startswith('no_')]

        justification = "Основанием для заключения являются:\n\n"

        # Add positive findings with clinical terminology
        if positive_findings:
            justification += "Поддерживающие признаки:\n"
            for finding_id in sorted(positive_findings):
                finding_desc = get_clinical_description(finding_id)
                if finding_desc:
                    justification += f"• {finding_desc}\n"
            justification += "\n"

        # Add negative findings (important for differential reasoning)
        if negative_findings:
            justification += "Признаки, исключающие некоторые диагнозы:\n"
            for finding_id in sorted(negative_findings):
                finding_desc = get_clinical_description(finding_id)
                if finding_desc:
                    justification += f"• {finding_desc}\n"

        return justification.rstrip('\n')

    def _get_diagnosis_full_name(self, diagnosis_id: str) -> str:
        """Get human-readable full name for diagnosis ID."""
        names = {
            'uip': 'Usual Interstitial Pneumonia (УИП)',
            'probable_uip_pattern': 'Вероятный UIP-паттерн',
            'indeterminate_uip_pattern': 'Неопределённый UIP-паттерн',
            'fibrotic_hp': 'Фиброзная гиперсенситивная пневмонит',
            'fibrotic_nsip': 'Фиброзная неспецифичная интерстициальная пневмония',
            'post_inflammatory_fibrosis': 'Поствоспалительный фиброз',
            'residual_fibrotic_changes': 'Остаточные фиброзные изменения',
            'localized_scarring': 'Локализованные рубцовые изменения',
            'organizing_pneumonia': 'Организующаяся пневмония (COP/OP)',
            'infectious_inflammatory': 'Инфекционно-воспалительные изменения',
            'drug_induced_lung_disease': 'Лекарственное поражение лёгких',
            'acute_infection': 'Острое инфекционное поражение',
            'necrotizing_infection': 'Некротизирующая инфекция'
        }
        return names.get(diagnosis_id, diagnosis_id)

    def _humanize_finding(self, finding_id: str) -> str:
        """Convert finding ID to human-readable Russian name."""
        if finding_id not in self.patterns:
            return finding_id.replace('_', ' ')

        pattern = self.patterns[finding_id]
        russian_name = pattern.get('russian_name', finding_id)
        return russian_name.lower()

    def validate_report(self, report: Dict[str, str]) -> bool:
        """Validate that report has all required sections and no invalid content.

        Checks:
        - All 4 sections present
        - No empty sections
        - No percentage signs
        - No excessive blank lines
        """
        required_sections = [
            'description',
            'differential_diagnosis',
            'impression',
            'diagnostic_justification'
        ]

        # Check all sections present
        for section in required_sections:
            if section not in report:
                return False
            if not report[section]:
                return False

        # Check for percentages (not allowed)
        report_str = ' '.join(report.values())
        if '%' in report_str:
            return False

        # Check for excessive blank lines (more than 2 consecutive)
        for section_text in report.values():
            if '\n\n\n' in section_text:
                return False

        return True

    def _validate_report_content(self, report: Dict[str, str]) -> Dict:
        """Comprehensive validation gate for report quality and safety.

        Checks for:
        - Forbidden phrases and hallucinations
        - Raw feature IDs
        - Nonsensical text
        - Technical garbage

        Returns:
            Dict with 'valid': bool and 'issues': List[str]
        """
        issues = []

        # Forbidden phrases that indicate hallucinations or errors
        forbidden_phrases = [
            "хи махание",
            "промышленных",
            "КТ-данные воздух",
            "undefined",
            "null",
            "none",
            "debug",
            "[object Object]",
            "рефакт",
            "на основании-признаков",
            "Острая_инфекция",
            "community_acquired_pneumonia",
            "unknown_feature",
            "placeholder",
            "necrotizing_infection"
        ]

        # Check all report sections
        report_text = " ".join([str(v) for v in report.values() if v])

        # Check for forbidden phrases
        for phrase in forbidden_phrases:
            if phrase.lower() in report_text.lower():
                issues.append(f"Forbidden phrase found: '{phrase}'")

        # Check for raw feature IDs (lowercase with underscores, not clinical terms)
        raw_id_patterns = [
            r"ground_glass_predominance",
            r"traction_bronchiectasis",
            r"centrilobular_nodules",
            r"[a-z_]+_syndrome",
            r"no_\w+"
        ]
        import re
        for pattern in raw_id_patterns:
            if re.search(pattern, report_text):
                issues.append(f"Possible raw feature ID detected: '{pattern}'")

        # Check for nonsensical repetition
        if "признаков: ИСКЛЮЧЕНИЕ" in report_text:
            issues.append("Malformed structure: признаков: ИСКЛЮЧЕНИЕ")

        # Check for excessive punctuation errors
        if "на основании-" in report_text or " - " in report_text and "анатом" in report_text:
            issues.append("Possible punctuation error in medical terms")

        return {
            "valid": len(issues) == 0,
            "issues": issues
        }
