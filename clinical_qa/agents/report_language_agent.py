"""ReportLanguageAgent - Checks report text for forbidden phrases and quality issues.

Checks:
- No forbidden phrases (nonsense, bad localization, raw keys)
- No raw internal diagnostic keys
- Professional clinical Russian language
"""

from typing import Dict, List, Any


class ReportLanguageAgent:
    """Evaluates report text quality and language correctness."""

    # Absolutely forbidden phrases
    FORBIDDEN_PHRASES = [
        'требуется дополнительная оплата',
        'хи махание',
        'сторонние патологические процессы',
        'в низком легком',
        'верхней части',
        'лёгкости',
    ]

    # Raw internal keys that should NOT appear in report
    FORBIDDEN_KEYS = [
        'ground_glass',
        'honeycombing',
        'traction_bronchiectasis',
        'traction_bronchectasis',
        'reticulation',
        'architectural_distortion',
        'organizing_pneumonia',
        'probable_uip',
        'fibrotic_hp',
        'fibrotic_nsip',
        'consolidation',
        'cavitation',
        'nodule',
        'air_trapping',
        'mosaic_attenuation',
        'tree_in_bud',
        'centrilobular_nodules',
        'pleural_effusion',
        'lymphadenopathy',
    ]

    def __init__(self):
        """Initialize agent."""
        self.issues = []
        self.is_pass = True
        self.severity = 'minor'

    def evaluate(self, snapshot: Dict[str, Any]) -> Dict[str, Any]:
        """Evaluate report text quality.

        Args:
            snapshot: UI snapshot with report text

        Returns:
            Evaluation result with pass/fail and issues
        """
        self.issues = []
        self.is_pass = True
        self.severity = 'minor'

        # Get all report sections
        report = snapshot.get('report', {})
        if not report:
            # No report generated yet - skip evaluation
            return self.result()

        # Combine all report text
        report_text = self._combine_report_text(report)

        if not report_text:
            return self.result()

        # Check for forbidden phrases
        self._check_forbidden_phrases(report_text)

        # Check for raw internal keys
        self._check_forbidden_keys(report_text)

        # Check for duplicate headers
        self._check_duplicate_headers(report_text)

        return self.result()

    def _combine_report_text(self, report: Dict[str, Any]) -> str:
        """Combine all report sections into single text.

        Args:
            report: Report dict with multiple sections

        Returns:
            Combined report text (lowercase)
        """
        sections = []
        for key, value in report.items():
            if isinstance(value, str):
                sections.append(value)
        return ' '.join(sections).lower()

    def _check_forbidden_phrases(self, report_text: str) -> None:
        """Check for forbidden phrases in report.

        Args:
            report_text: Full report text (lowercase)
        """
        for phrase in self.FORBIDDEN_PHRASES:
            phrase_lower = phrase.lower()
            if phrase_lower in report_text:
                self.issues.append(
                    f"Forbidden phrase found: '{phrase}'"
                )
                self.is_pass = False
                self.severity = 'critical'

    def _check_forbidden_keys(self, report_text: str) -> None:
        """Check for raw internal keys in report.

        Args:
            report_text: Full report text (lowercase)
        """
        for key in self.FORBIDDEN_KEYS:
            key_lower = key.lower()
            if key_lower in report_text:
                self.issues.append(
                    f"Raw internal key found: '{key}'. "
                    f"Should use clinical Russian terminology"
                )
                self.is_pass = False
                self.severity = 'major'

    def _check_duplicate_headers(self, report_text: str) -> None:
        """Check for duplicate headers in report.

        Args:
            report_text: Full report text
        """
        # Check for multiple "КТ-данные легких:" headers
        kt_header_count = report_text.count('кт-данные легких')
        if kt_header_count > 1:
            self.issues.append(
                f"Duplicate 'КТ-данные легких' header ({kt_header_count} occurrences). "
                f"Multi-track report should have single header."
            )
            self.is_pass = False
            self.severity = 'major'

    def result(self) -> Dict[str, Any]:
        """Return evaluation result."""
        return {
            'agent': 'ReportLanguageAgent',
            'pass': self.is_pass,
            'severity': self.severity,
            'issues': self.issues,
            'verdict': 'PASS' if self.is_pass else f'FAIL_{self.severity.upper()}'
        }
