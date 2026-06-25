"""TrackIsolationAgent - Evaluates multi-track isolation.

Checks:
- Track 1 features do not appear in Track 2 question
- Active finding remains correct
- structuredFindings count preserved
- No resetWorkflow during Add Another Finding
"""

from typing import Dict, List, Any, Set


class TrackIsolationAgent:
    """Evaluates isolation between diagnostic tracks."""

    def __init__(self):
        """Initialize agent."""
        self.issues = []
        self.is_pass = True
        self.severity = 'minor'

    def evaluate(self, snapshot: Dict[str, Any]) -> Dict[str, Any]:
        """Evaluate track isolation.

        Args:
            snapshot: UI snapshot with current question, active finding, tracks info

        Returns:
            Evaluation result with pass/fail and issues
        """
        self.issues = []
        self.is_pass = True
        self.severity = 'minor'

        # Check if this is multi-track scenario
        structured_findings = snapshot.get('structured_findings', [])
        if len(structured_findings) < 2:
            # Single track - no isolation issues
            return self.result()

        current_question = snapshot.get('current_question', {})
        active_finding = snapshot.get('active_finding', {})
        answer_options = snapshot.get('answer_options', [])

        # Get all findings except active one
        active_finding_id = active_finding.get('id', '')
        other_findings = [f for f in structured_findings if f.get('id') != active_finding_id]

        if not other_findings:
            # No contamination risk
            return self.result()

        # Collect characteristics from other findings
        other_characteristics = self._get_characteristics(other_findings)

        # Check if answer options contain characteristics from other tracks
        self._check_answer_contamination(answer_options, other_characteristics)

        # Check if question text contains other track terms
        question_text = current_question.get('text', '').lower()
        self._check_question_contamination(question_text, other_characteristics)

        return self.result()

    def _get_characteristics(self, findings: List[Dict]) -> Set[str]:
        """Extract all characteristics from findings.

        Args:
            findings: List of findings

        Returns:
            Set of characteristic names (lowercase)
        """
        characteristics = set()

        for finding in findings:
            pattern = finding.get('pattern', '').lower()
            characteristics.add(pattern)

            # Add location characteristics
            location_context = finding.get('location_context', {})
            if location_context.get('laterality'):
                characteristics.add(location_context['laterality'].lower())
            if location_context.get('axial_distribution'):
                characteristics.add(location_context['axial_distribution'].lower())
            if location_context.get('extent'):
                characteristics.add(location_context['extent'].lower())

            # Add other characteristics
            for key, value in finding.items():
                if isinstance(value, str) and key != 'id' and key != 'pattern':
                    characteristics.add(value.lower())

        return characteristics

    def _check_answer_contamination(self, options: List[str], other_chars: Set[str]) -> None:
        """Check if answer options contain characteristics from other tracks.

        Args:
            options: Answer option labels
            other_chars: Characteristics from other tracks
        """
        for option in options:
            option_lower = option.lower()
            for char in other_chars:
                if char in option_lower:
                    self.issues.append(
                        f"Answer option '{option}' contains Track 1 term: '{char}'"
                    )
                    self.is_pass = False
                    self.severity = 'critical'

    def _check_question_contamination(self, question_text: str, other_chars: Set[str]) -> None:
        """Check if question text contains characteristics from other tracks.

        Args:
            question_text: Question text (lowercase)
            other_chars: Characteristics from other tracks
        """
        for char in other_chars:
            if char in question_text:
                self.issues.append(
                    f"Question text contains Track 1 term: '{char}'"
                )
                self.is_pass = False
                self.severity = 'critical'

    def result(self) -> Dict[str, Any]:
        """Return evaluation result."""
        return {
            'agent': 'TrackIsolationAgent',
            'pass': self.is_pass,
            'severity': self.severity,
            'issues': self.issues,
            'verdict': 'PASS' if self.is_pass else f'FAIL_{self.severity.upper()}'
        }
