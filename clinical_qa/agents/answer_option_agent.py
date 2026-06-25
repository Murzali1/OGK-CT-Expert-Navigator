"""AnswerOptionAgent - Evaluates if answer options are correctly isolated by feature type.

Checks:
- YES/NO questions have only: Есть/Нет/Сомневаюсь
- Distribution options only appear for distribution questions
- No unrelated options like Bilateral in consolidation
"""

from typing import Dict, List, Any, Set


class AnswerOptionAgent:
    """Evaluates correctness of answer options for a question."""

    # Features that are simple YES/NO questions
    YES_NO_FEATURES = {
        'consolidation', 'cavity', 'honeycombing', 'reticulation',
        'ground_glass', 'traction_bronchiectasis', 'air_trapping',
        'mosaic_attenuation', 'nodule', 'pleural_effusion',
        'pleural_thickening', 'lymphadenopathy', 'tree_in_bud',
        'centrilobular_nodules', 'architectural_distortion',
        'halo_sign'
    }

    # Features that allow location/distribution options
    LOCATION_FEATURES = {
        'axial_distribution', 'cranio_caudal', 'extent', 'symmetry',
        'bilateral_distribution', 'diffuse_distribution',
        'subpleural_distribution', 'central_distribution',
        'peribronchovascular_distribution',
        'basal_predominance', 'upper_predominance', 'subpleural_sparing'
    }

    # Valid location/distribution answer options
    LOCATION_OPTIONS = {
        'bilateral', 'diffuse', 'focal', 'subpleural', 'central',
        'peribronchovascular', 'basal', 'upper', 'lower', 'symmetric',
        'asymmetric'
    }

    # Forbidden options in YES/NO questions
    FORBIDDEN_IN_YES_NO = {
        'bilateral', 'diffuse', 'focal', 'subpleural', 'central', 'basal', 'upper', 'lower',
        'basic', 'with_air_bronchogram', 'with_cavitation',
        'organizing_pneumonia', 'infectious', 'necrotizing',
        'symmetric', 'asymmetric'
    }

    def __init__(self):
        """Initialize agent."""
        self.issues = []
        self.is_pass = True
        self.severity = 'minor'

    def evaluate(self, snapshot: Dict[str, Any]) -> Dict[str, Any]:
        """Evaluate if answer options are correctly isolated.

        Args:
            snapshot: UI snapshot with current question and answer options

        Returns:
            Evaluation result with pass/fail and issues
        """
        self.issues = []
        self.is_pass = True
        self.severity = 'minor'

        current_question = snapshot.get('current_question', {})
        target_feature = current_question.get('target_feature', '')
        answer_options = snapshot.get('answer_options', [])

        if not target_feature:
            self.issues.append("Missing target_feature in snapshot")
            self.is_pass = False
            self.severity = 'critical'
            return self.result()

        if not answer_options:
            self.issues.append("No answer options found in snapshot")
            self.is_pass = False
            self.severity = 'critical'
            return self.result()

        # Normalize answer options to lowercase for comparison
        options_lower = [opt.lower() for opt in answer_options]

        # Check answer options based on feature type
        if target_feature in self.YES_NO_FEATURES:
            self._check_yes_no_features(target_feature, options_lower, answer_options)
        elif target_feature in self.LOCATION_FEATURES:
            self._check_location_features(target_feature, options_lower)
        else:
            # Unknown feature - should at least have yes/no/uncertain
            self._check_yes_no_features(target_feature, options_lower, answer_options)

        return self.result()

    def _check_yes_no_features(
        self,
        target_feature: str,
        options_lower: List[str],
        original_options: List[str]
    ) -> None:
        """Check YES/NO question has only yes/no/uncertain."""
        required_options = {'есть', 'нет', 'сомневаюсь'}
        found_required = set()

        # Find required options
        for req_opt in required_options:
            if any(req_opt in opt for opt in options_lower):
                found_required.add(req_opt)

        # Check all required options present
        if len(found_required) < 3:
            missing = required_options - found_required
            self.issues.append(
                f"YES/NO question missing required options: {missing}. "
                f"Found: {found_required}"
            )
            self.is_pass = False
            self.severity = 'critical'

        # Check for forbidden options
        for i, opt in enumerate(options_lower):
            original = original_options[i]
            for forbidden in self.FORBIDDEN_IN_YES_NO:
                if forbidden in opt:
                    self.issues.append(
                        f"Forbidden option '{forbidden}' in YES/NO question "
                        f"for '{target_feature}': {original}"
                    )
                    self.is_pass = False
                    self.severity = 'critical'

        # Check total count (should be 3 for basic yes/no/uncertain)
        if len(original_options) > 3:
            self.issues.append(
                f"YES/NO question has {len(original_options)} options, "
                f"expected max 3. Options: {original_options}"
            )
            self.is_pass = False
            self.severity = 'major'

    def _check_location_features(
        self,
        target_feature: str,
        options_lower: List[str]
    ) -> None:
        """Check location/distribution features have appropriate options."""
        # Location features should have location options
        found_location_options = 0

        for opt in options_lower:
            for loc_opt in self.LOCATION_OPTIONS:
                if loc_opt in opt:
                    found_location_options += 1
                    break

        if found_location_options == 0:
            # Should have some location options
            self.issues.append(
                f"Location feature '{target_feature}' has no location options. "
                f"Options: {options_lower}"
            )
            self.is_pass = False
            self.severity = 'major'

    def result(self) -> Dict[str, Any]:
        """Return evaluation result."""
        return {
            'agent': 'AnswerOptionAgent',
            'pass': self.is_pass,
            'severity': self.severity,
            'issues': self.issues,
            'verdict': 'PASS' if self.is_pass else f'FAIL_{self.severity.upper()}'
        }
