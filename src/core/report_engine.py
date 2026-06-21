"""Report Engine - Generates radiological reports from findings and diagnoses.

Core responsibility: Transform clinical findings, detected syndromes, and differential
diagnoses into a structured radiological report with description, differential diagnosis,
impression, and diagnostic justification.
"""

import json
from pathlib import Path
from typing import Dict, List, Optional, Set


class ReportEngine:
    """Generates structured radiological reports."""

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
                       differential: Dict) -> Dict[str, str]:
        """Generate complete radiological report.

        Args:
            findings: Set of confirmed finding IDs
            syndromes: List of detected syndrome names
            differential: Dictionary with primary_candidate, alternative_candidates, etc.

        Returns:
            Dictionary with report sections:
            - description: Clinical description from findings
            - differential_diagnosis: Formatted differential with supporting/conflicting
            - impression: Clinical impression based on syndrome
            - diagnostic_justification: List of findings supporting diagnosis
        """
        findings = set(findings) if findings else set()
        syndromes = list(syndromes) if syndromes else []

        description = self._generate_description(findings)
        differential_diagnosis = self._generate_differential_diagnosis(
            findings, differential
        )
        impression = self._generate_impression(syndromes)
        diagnostic_justification = self._generate_diagnostic_justification(findings)

        return {
            "description": description,
            "differential_diagnosis": differential_diagnosis,
            "impression": impression,
            "diagnostic_justification": diagnostic_justification
        }

    def _generate_description(self, findings: Set[str]) -> str:
        """Generate clinical description from findings using report_phrases.

        For each finding, get its report_phrases and create coherent description.
        """
        if not findings:
            return "КТ-данные легких: без выраженных патологических изменений."

        phrases = []

        # Maintain order of findings for consistency
        for finding_id in sorted(findings):
            if finding_id not in self.patterns:
                continue

            pattern = self.patterns[finding_id]
            report_phrases = pattern.get('report_phrases', {})

            # Use 'basic' phrase as default
            phrase = report_phrases.get('basic')
            if phrase:
                phrases.append(phrase)

        if not phrases:
            return "КТ-данные легких: выявлены интерстициальные изменения."

        # Join phrases with proper punctuation
        description = "\n".join(phrases)
        return description

    def _generate_differential_diagnosis(self, findings: Set[str],
                                        differential: Dict) -> str:
        """Generate differential diagnosis section with supporting/conflicting findings.

        Format:
        1. Diagnosis Name

        За (Supporting):
        * finding 1
        * finding 2

        Против (Conflicting):
        * finding 1
        """
        primary = differential.get('primary_candidate')
        alternatives = differential.get('alternative_candidates', [])
        supporting = differential.get('supporting_findings', {})
        conflicting = differential.get('conflicting_findings', {})

        candidates = []
        if primary:
            candidates.append(primary)
        candidates.extend(alternatives)

        if not candidates:
            return "Дифференциальный диагноз: требуется дополнительная оценка."

        sections = []
        for idx, candidate in enumerate(candidates, 1):
            # Get diagnosis full name
            full_name = self._get_diagnosis_full_name(candidate)

            section = f"{idx}. {full_name}"

            # Add supporting findings
            supporting_list = supporting.get(candidate, [])
            if supporting_list:
                section += "\n\nЗа:\n"
                for finding in supporting_list:
                    finding_name = self._humanize_finding(finding)
                    section += f"• {finding_name}\n"
                section = section.rstrip('\n')

            # Add conflicting findings
            conflicting_list = conflicting.get(candidate, [])
            if conflicting_list:
                section += "\n\nПротив:\n"
                for finding in conflicting_list:
                    finding_name = self._humanize_finding(finding)
                    section += f"• {finding_name}\n"
                section = section.rstrip('\n')

            sections.append(section)

        return "\n\n".join(sections)

    def _generate_impression(self, syndromes: List[str]) -> str:
        """Generate clinical impression based on detected syndromes.

        Uses predefined templates for each syndrome type.
        """
        if not syndromes:
            return "Заключение: Требуется клиническая корреляция и дополнительное обследование."

        # Map syndromes to impression templates
        templates = {
            'definite_uip': (
                'КТ-картина наиболее соответствует UIP-паттерну интерстициального '
                'заболевания лёгких.'
            ),
            'probable_uip': (
                'КТ-картина наиболее соответствует вероятному UIP-паттерну '
                'интерстициального заболевания лёгких.'
            ),
            'indeterminate_uip': (
                'Выявленные изменения не позволяют достоверно отнести процесс к '
                'типичному UIP-паттерну. Требуется клиническая корреляция.'
            )
        }

        # Get first matching syndrome (in priority order)
        for syndrome in syndromes:
            if syndrome in templates:
                return templates[syndrome]

        return "Заключение: Интерстициальные изменения, требующие уточнения."

    def _generate_diagnostic_justification(self, findings: Set[str]) -> str:
        """Generate diagnostic justification listing supporting findings.

        Lists findings that form the basis of the diagnosis.
        """
        if not findings:
            return "Основанием для заключения служит отсутствие выраженных патологических изменений."

        # Get humanized names for findings
        finding_names = []
        for finding_id in sorted(findings):
            finding_name = self._humanize_finding(finding_id)
            if finding_name:
                finding_names.append(finding_name)

        if not finding_names:
            return "Основанием для заключения служат выявленные изменения в легочной паренхиме."

        justification = "Основанием для заключения являются:\n"
        for finding_name in finding_names:
            justification += f"• {finding_name}\n"

        return justification.rstrip('\n')

    def _get_diagnosis_full_name(self, diagnosis_id: str) -> str:
        """Get human-readable full name for diagnosis ID."""
        names = {
            'uip': 'Usual Interstitial Pneumonia (УИП)',
            'probable_uip_pattern': 'Вероятный UIP-паттерн',
            'indeterminate_uip_pattern': 'Неопределённый UIP-паттерн',
            'fibrotic_hp': 'Фиброзная гиперсенситивная пневмонит',
            'fibrotic_nsip': 'Фиброзная неспецифичная интерстициальная пневмония'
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
