"""Differential Engine - Generates differential diagnoses based on syndromes.

Core responsibility: Given detected syndromes and findings, determine primary
diagnosis candidate and alternative diagnoses with supporting/conflicting evidence.
"""

from typing import Dict, List, Optional, Set


class DifferentialEngine:
    """Generates differential diagnoses based on clinical findings and syndromes."""

    def __init__(self):
        """Initialize Differential Engine."""
        # Diagnosis definitions with their supporting and conflicting findings
        self.diagnoses = {
            'uip': {
                'full_name': 'Usual Interstitial Pneumonia',
                'supporting_findings': [
                    'reticulation',
                    'traction_bronchiectasis',
                    'honeycombing',
                    'subpleural_distribution',
                    'basal_predominance'
                ],
                'conflicting_findings': [
                    'extensive_air_trapping',
                    'diffuse_centrilobular_nodules',
                    'upper_lung_predominance',
                    'extensive_consolidation'
                ]
            },
            'probable_uip_pattern': {
                'full_name': 'Probable UIP Pattern',
                'supporting_findings': [
                    'reticulation',
                    'traction_bronchiectasis',
                    'subpleural_distribution',
                    'basal_predominance'
                ],
                'conflicting_findings': [
                    'honeycombing',
                    'extensive_air_trapping',
                    'diffuse_centrilobular_nodules'
                ]
            },
            'indeterminate_uip_pattern': {
                'full_name': 'Indeterminate for UIP',
                'supporting_findings': [
                    'reticulation'
                ],
                'conflicting_findings': [
                    'honeycombing',
                    'traction_bronchiectasis',
                    'extensive_air_trapping'
                ]
            },
            'fibrotic_hp': {
                'full_name': 'Fibrotic Hypersensitivity Pneumonitis',
                'supporting_findings': [
                    'reticulation',
                    'air_trapping',
                    'ground_glass',
                    'centrilobular_nodules',
                    'upper_lung_predominance'
                ],
                'conflicting_findings': [
                    'honeycombing',
                    'extensive_consolidation'
                ]
            },
            'fibrotic_nsip': {
                'full_name': 'Fibrotic Non-Specific Interstitial Pneumonia',
                'supporting_findings': [
                    'reticulation',
                    'ground_glass',
                    'consolidation'
                ],
                'conflicting_findings': [
                    'honeycombing',
                    'extensive_air_trapping',
                    'centrilobular_nodules'
                ]
            }
        }

    def generate_differential(self,
                            current_findings: Set[str],
                            detected_syndromes: List[str]) -> Dict[str, any]:
        """Generate differential diagnoses based on findings and syndromes.

        Algorithm:
        1. If syndromes detected, use primary syndrome to suggest primary candidate
        2. Analyze findings to add alternative diagnoses
        3. For each candidate, collect supporting and conflicting findings
        4. Generate recommended checks

        Args:
            current_findings: Set of finding IDs confirmed on imaging
            detected_syndromes: List of syndrome names detected (e.g., ['definite_uip'])

        Returns:
            Dictionary with:
            - primary_candidate: Most likely diagnosis ID
            - alternative_candidates: List of alternative diagnosis IDs
            - supporting_findings: Dict mapping diagnosis → supporting findings present
            - conflicting_findings: Dict mapping diagnosis → conflicting findings present
            - recommended_checks: List of suggested additional findings to evaluate
        """
        current_findings = set(current_findings) if current_findings else set()
        detected_syndromes = list(detected_syndromes) if detected_syndromes else []

        # Step 1: Determine primary candidate from syndromes
        primary = self._get_primary_from_syndromes(detected_syndromes)

        # Step 2: Generate alternative candidates based on findings
        alternatives = self._get_alternative_candidates(current_findings, primary)

        # Step 3: Collect all candidates (primary + alternatives)
        all_candidates = [primary] + alternatives if primary else alternatives

        # Step 4: Analyze supporting and conflicting findings for each candidate
        supporting_by_dx = {}
        conflicting_by_dx = {}

        for candidate in all_candidates:
            if candidate in self.diagnoses:
                dx_info = self.diagnoses[candidate]
                supporting = set(dx_info['supporting_findings']) & current_findings
                conflicting = set(dx_info['conflicting_findings']) & current_findings

                supporting_by_dx[candidate] = sorted(list(supporting))
                conflicting_by_dx[candidate] = sorted(list(conflicting))

        # Step 5: Generate recommended checks
        recommended = self._generate_recommended_checks(current_findings, all_candidates)

        return {
            "primary_candidate": primary,
            "alternative_candidates": alternatives,
            "supporting_findings": supporting_by_dx,
            "conflicting_findings": conflicting_by_dx,
            "recommended_checks": recommended
        }

    def _get_primary_from_syndromes(self, detected_syndromes: List[str]) -> Optional[str]:
        """Determine primary diagnosis candidate from detected syndromes.

        Priority: definite_uip > probable_uip > indeterminate_uip
        """
        if not detected_syndromes:
            return None

        # Check in priority order
        if 'definite_uip' in detected_syndromes:
            return 'uip'
        elif 'probable_uip' in detected_syndromes:
            return 'probable_uip_pattern'
        elif 'indeterminate_uip' in detected_syndromes:
            return 'indeterminate_uip_pattern'

        return None

    def _get_alternative_candidates(self, current_findings: Set[str],
                                   primary: Optional[str]) -> List[str]:
        """Generate alternative diagnosis candidates based on findings.

        Logic:
        - If air_trapping or centrilobular_nodules present in fibrotic context → fibrotic_hp
        - If ground_glass + reticulation without honeycombing → fibrotic_nsip
        """
        alternatives = []

        # Check for fibrotic_hp indicators
        if ('air_trapping' in current_findings or
                'centrilobular_nodules' in current_findings):
            if 'reticulation' in current_findings:
                # Fibrotic pattern with air trapping/nodules suggests HP
                if 'fibrotic_hp' not in alternatives and 'fibrotic_hp' != primary:
                    alternatives.append('fibrotic_hp')

        # Check for fibrotic_nsip indicators
        if ('ground_glass' in current_findings and
                'reticulation' in current_findings and
                'honeycombing' not in current_findings):
            # Ground glass + reticulation without honeycombing suggests NSIP
            if 'fibrotic_nsip' not in alternatives and 'fibrotic_nsip' != primary:
                alternatives.append('fibrotic_nsip')

        return alternatives

    def _generate_recommended_checks(self, current_findings: Set[str],
                                    candidates: List[str]) -> List[str]:
        """Generate list of recommended additional findings to evaluate.

        Suggests findings that would help confirm primary or alternative diagnoses.
        """
        recommendations = []

        if not candidates:
            return recommendations

        primary = candidates[0] if candidates else None

        # For UIP pattern, suggest confirming honeycombing
        if primary == 'uip':
            if 'honeycombing' not in current_findings:
                recommendations.append(
                    "Confirm honeycombing to establish definite UIP diagnosis"
                )
            if 'basal_predominance' not in current_findings:
                recommendations.append(
                    "Verify basal and subpleural predominance typical of UIP"
                )

        # For probable UIP, suggest evaluating for honeycombing
        elif primary == 'probable_uip_pattern':
            if 'honeycombing' not in current_findings:
                recommendations.append(
                    "Evaluate for honeycombing to upgrade to definite UIP"
                )

        # For indeterminate, suggest traction bronchiectasis evaluation
        elif primary == 'indeterminate_uip_pattern':
            if 'traction_bronchiectasis' not in current_findings:
                recommendations.append(
                    "Assess for traction bronchiectasis to upgrade certainty"
                )

        # For fibrotic HP alternative, suggest air trapping assessment
        if 'fibrotic_hp' in candidates:
            if 'air_trapping' not in current_findings:
                recommendations.append(
                    "Evaluate for air trapping to support HP diagnosis"
                )

        # For NSIP alternative, suggest pattern evaluation
        if 'fibrotic_nsip' in candidates:
            if 'consolidation' not in current_findings:
                recommendations.append(
                    "Assess for consolidation pattern typical of organizing pneumonia"
                )

        return recommendations

    def get_diagnosis_info(self, diagnosis_id: str) -> Optional[Dict]:
        """Get detailed information about a diagnosis."""
        return self.diagnoses.get(diagnosis_id)

    def list_diagnoses(self) -> List[str]:
        """List all available diagnosis IDs."""
        return sorted(self.diagnoses.keys())
