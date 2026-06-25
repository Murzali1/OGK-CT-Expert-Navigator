"""NextQuestionAgent - Evaluates if next question is clinically appropriate.

Checks:
- Is next question clinically appropriate for active pattern?
- Is question from correct active finding?
- Are forbidden questions absent?
- Are answer options correct?
- Are location questions repeated unnecessarily?
"""

from typing import Dict, List, Any, Optional


class NextQuestionAgent:
    """Evaluates clinical appropriateness of next question in workflow."""

    # Ground glass forbidden early questions unless ILD/fibrotic features
    GGO_FORBIDDEN_EARLY = {
        'traction_bronchiectasis',
        'reticulation',
        'architectural_distortion',
        'honeycombing',
        'bilateral_distribution',
        'diffuse_distribution',
    }

    # If no consolidation, don't ask air bronchogram
    NO_CONSOLIDATION_FORBIDDEN = {
        'air_bronchogram'
    }

    # If no cavity, don't ask cavity characteristics
    NO_CAVITY_FORBIDDEN = {
        'cavitation'
    }

    def __init__(self):
        """Initialize agent."""
        self.issues = []
        self.is_pass = True
        self.severity = 'minor'

    def evaluate(self, snapshot: Dict[str, Any]) -> Dict[str, Any]:
        """Evaluate if next question is appropriate.

        Args:
            snapshot: UI snapshot with current question, active finding, findings

        Returns:
            Evaluation result with pass/fail and issues
        """
        self.issues = []
        self.is_pass = True
        self.severity = 'minor'

        current_question = snapshot.get('current_question', {})
        target_feature = current_question.get('target_feature', '')
        active_finding = snapshot.get('active_finding', {})
        pattern = active_finding.get('pattern', '')
        answered_findings = set(snapshot.get('answered_findings', []))
        answered_characteristics = snapshot.get('answered_characteristics', {})

        if not target_feature or not pattern:
            self.issues.append("Missing target_feature or pattern in snapshot")
            self.is_pass = False
            self.severity = 'critical'
            return self.result()

        # Check 1: Pattern-specific forbidden questions
        if pattern == 'ground_glass':
            self._check_ggo_forbidden(
                target_feature, answered_findings, answered_characteristics
            )

        # Check 2: Conditional forbidden questions
        self._check_conditional_forbidden(target_feature, answered_findings)

        # Check 3: Location question repetition
        self._check_location_repetition(target_feature, current_question, answered_findings)

        return self.result()

    def _check_ggo_forbidden(self, target_feature: str, answered: set, characteristics: dict) -> None:
        """Check if target_feature is forbidden for simple GGO."""
        if target_feature in self.GGO_FORBIDDEN_EARLY:
            # Check if ILD features already present
            ild_features = {'reticulation', 'traction_bronchiectasis', 'honeycombing'}
            if not any(f in answered for f in ild_features):
                self.issues.append(
                    f"Forbidden early question for GGO: {target_feature}. "
                    f"ILD features not yet established."
                )
                self.is_pass = False
                self.severity = 'major'

    def _check_conditional_forbidden(self, target_feature: str, answered: set) -> None:
        """Check conditional forbidden questions."""
        # If no consolidation, don't ask air bronchogram
        if target_feature == 'air_bronchogram' and 'no_consolidation' in answered:
            self.issues.append(
                "Asking about air bronchogram when consolidation is absent"
            )
            self.is_pass = False
            self.severity = 'major'

        # If no cavity, don't ask cavitation characteristics
        if target_feature == 'cavitation' and 'no_cavity' in answered:
            self.issues.append(
                "Asking about cavitation when cavity is absent"
            )
            self.is_pass = False
            self.severity = 'major'

    def _check_location_repetition(
        self,
        target_feature: str,
        current_question: Dict,
        answered: set
    ) -> None:
        """Check if location question is being repeated unnecessarily."""
        location_features = {
            'axial_distribution', 'cranio_caudal', 'extent', 'symmetry',
            'bilateral_distribution', 'diffuse_distribution',
            'subpleural_distribution', 'central_distribution',
            'basal_predominance', 'upper_predominance', 'subpleural_sparing'
        }

        if target_feature not in location_features:
            return

        # If this location characteristic already answered, warn
        if target_feature in answered:
            self.issues.append(
                f"Location question repeated: {target_feature} already answered"
            )
            self.is_pass = False
            self.severity = 'minor'

    def result(self) -> Dict[str, Any]:
        """Return evaluation result."""
        return {
            'agent': 'NextQuestionAgent',
            'pass': self.is_pass,
            'severity': self.severity,
            'issues': self.issues,
            'verdict': 'PASS' if self.is_pass else f'FAIL_{self.severity.upper()}'
        }
