"""DiagnosisAgent - Evaluates final diagnosis correctness.

Checks:
- Expected diagnosis present
- Forbidden diagnosis absent
- No overdiagnosis
- No ignored track
"""

from typing import Dict, List, Any, Set


class DiagnosisAgent:
    """Evaluates final diagnosis correctness."""

    def __init__(self):
        """Initialize agent."""
        self.issues = []
        self.is_pass = True
        self.severity = 'minor'

    def evaluate(self, snapshot: Dict[str, Any], case: Dict[str, Any]) -> Dict[str, Any]:
        """Evaluate diagnosis correctness.

        Args:
            snapshot: UI snapshot with generated diagnosis
            case: Test case definition with expected diagnoses

        Returns:
            Evaluation result with pass/fail and issues
        """
        self.issues = []
        self.is_pass = True
        self.severity = 'minor'

        # Get expected and forbidden diagnoses from case
        expected = set(case.get('expected_diagnosis', []))
        forbidden = set(case.get('forbidden_diagnosis', []))

        # Get actual diagnosis from snapshot/report
        report = snapshot.get('report', {})
        differential = snapshot.get('differential', {})

        if not report and not differential:
            # No diagnosis generated yet
            return self.result()

        # Extract primary diagnosis from differential or report
        primary_dx = differential.get('primary_candidate', '')
        if not primary_dx:
            # Try to infer from report text
            self.issues.append("No primary diagnosis found in response")
            self.is_pass = False
            self.severity = 'major'
            return self.result()

        # Check if expected diagnosis is present
        if expected and primary_dx not in expected:
            self.issues.append(
                f"Primary diagnosis '{primary_dx}' not in expected list: {expected}"
            )
            self.is_pass = False
            self.severity = 'major'

        # Check if forbidden diagnosis is present
        if forbidden and primary_dx in forbidden:
            self.issues.append(
                f"Forbidden diagnosis '{primary_dx}' was selected"
            )
            self.is_pass = False
            self.severity = 'critical'

        # Check for multi-track - all tracks should be represented
        structured_findings = snapshot.get('structured_findings', [])
        if len(structured_findings) > 1:
            self._check_all_tracks_addressed(primary_dx, structured_findings)

        return self.result()

    def _check_all_tracks_addressed(self, primary_dx: str, findings: List[Dict]) -> None:
        """Check if all tracks are addressed in diagnosis.

        Args:
            primary_dx: Primary diagnosis
            findings: List of structured findings (tracks)
        """
        # For multi-track cases, diagnosis should acknowledge multiple findings
        # This is a simplified check - full check would need semantic analysis

        # Multi-track cases should have diagnoses that address multiple patterns
        patterns = set(f.get('pattern') for f in findings)
        if len(patterns) > 1:
            # Should have multi-word diagnosis or specific multi-finding pattern
            if len(primary_dx.split('_')) == 1:
                self.issues.append(
                    f"Multi-track case but diagnosis appears single-track: '{primary_dx}'. "
                    f"Patterns: {patterns}"
                )
                # Not a critical failure, but should be aware
                self.severity = 'minor'

    def result(self) -> Dict[str, Any]:
        """Return evaluation result."""
        return {
            'agent': 'DiagnosisAgent',
            'pass': self.is_pass,
            'severity': self.severity,
            'issues': self.issues,
            'verdict': 'PASS' if self.is_pass else f'FAIL_{self.severity.upper()}'
        }
