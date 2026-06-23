"""Diagnostic Feature Map - Maps diagnoses to discriminating features.

Core responsibility:
- Define which features help identify each diagnosis
- Define which features distinguish diagnosis from competitors
- Calculate diagnostic value of findings (information gain)
- Enable differential-driven question selection
"""

from typing import Dict, List, Set, Tuple


class DiagnosticFeatureMap:
    """Maps diagnoses to their distinguishing features."""

    def __init__(self):
        """Initialize diagnostic feature mappings."""

        # For each diagnosis: features that IDENTIFY it (present in this disease)
        # IDs MUST match DifferentialEngine diagnosis IDs: uip, probable_uip_pattern, fibrotic_nsip, etc.
        self.identifying_features = {
            'uip': {
                'strongly_supporting': {'honeycombing', 'traction_bronchiectasis', 'architectural_distortion'},
                'supporting': {'reticulation', 'basal_predominance'},
                'excluding': {'air_trapping', 'centrilobular_nodules', 'consolidation'}
            },
            'probable_uip_pattern': {
                'strongly_supporting': {'traction_bronchiectasis', 'architectural_distortion', 'reticulation'},
                'supporting': {'ground_glass', 'basal_predominance'},
                'excluding': {'honeycombing', 'air_trapping', 'centrilobular_nodules'}
            },
            'indeterminate_uip_pattern': {
                'strongly_supporting': {'reticulation', 'ground_glass'},
                'supporting': {'traction_bronchiectasis'},
                'excluding': {'honeycombing', 'consolidation_extensive', 'air_trapping_extensive'}
            },
            'fibrotic_nsip': {
                'strongly_supporting': {'ground_glass', 'reticulation', 'traction_bronchiectasis'},
                'supporting': {'consolidation_patchy'},
                'excluding': {'honeycombing', 'air_trapping_extensive'}
            },
            'fibrotic_hp': {
                'strongly_supporting': {'air_trapping', 'centrilobular_nodules', 'ground_glass'},
                'supporting': {'subpleural_sparing'},
                'excluding': {'honeycombing', 'architectural_distortion'}
            },
            'organizing_pneumonia': {
                'strongly_supporting': {'consolidation', 'ground_glass'},
                'supporting': {'air_bronchogram'},
                'excluding': {'honeycombing', 'architectural_distortion', 'traction_bronchiectasis'}
            },
            'acute_infection': {
                'strongly_supporting': {'consolidation', 'air_bronchogram'},
                'supporting': {'ground_glass', 'pleural_effusion'},
                'excluding': {'honeycombing', 'architectural_distortion'}
            },
            'necrotizing_infection': {
                'strongly_supporting': {'cavitation', 'consolidation'},
                'supporting': {'air_bronchogram', 'pleural_effusion'},
                'excluding': {'honeycombing', 'architectural_distortion'}
            },
            'localized_scarring': {
                'strongly_supporting': {'reticulation_focal', 'reticulation_subpleural'},
                'supporting': {'architectural_distortion', 'reticulation_mild'},
                'excluding': {'honeycombing', 'bilateral_distribution', 'air_trapping'}
            },
            'post_inflammatory_fibrosis': {
                'strongly_supporting': {'reticulation', 'ground_glass'},
                'supporting': {'consolidation_patchy'},
                'excluding': {'honeycombing', 'cavitation'}
            }
        }

        # Features that DISTINGUISH diagnosis from its main competitors
        # Note: Store BOTH orderings of each pair to avoid sorting issues
        self.discriminating_features = {
            # UIP vs NSIP (both orderings)
            ('uip', 'fibrotic_nsip'): {
                'favor_uip': {'honeycombing', 'basal_predominance', 'architectural_distortion'},
                'favor_fibrotic_nsip': {'ground_glass_predominant', 'uniform_distribution'}
            },
            ('fibrotic_nsip', 'uip'): {
                'favor_uip': {'honeycombing', 'basal_predominance', 'architectural_distortion'},
                'favor_fibrotic_nsip': {'ground_glass_predominant', 'uniform_distribution'}
            },
            # UIP vs HP (both orderings)
            ('uip', 'fibrotic_hp'): {
                'favor_uip': {'honeycombing', 'architectural_distortion'},
                'favor_fibrotic_hp': {'air_trapping', 'centrilobular_nodules', 'subpleural_sparing'}
            },
            ('fibrotic_hp', 'uip'): {
                'favor_uip': {'honeycombing', 'architectural_distortion'},
                'favor_fibrotic_hp': {'air_trapping', 'centrilobular_nodules', 'subpleural_sparing'}
            },
            # NSIP vs HP (both orderings)
            ('fibrotic_nsip', 'fibrotic_hp'): {
                'favor_fibrotic_nsip': {'uniform_distribution', 'reticulation'},
                'favor_fibrotic_hp': {'air_trapping', 'centrilobular_nodules'}
            },
            ('fibrotic_hp', 'fibrotic_nsip'): {
                'favor_fibrotic_nsip': {'uniform_distribution', 'reticulation'},
                'favor_fibrotic_hp': {'air_trapping', 'centrilobular_nodules'}
            },
            # OP vs Infection (both orderings)
            ('organizing_pneumonia', 'acute_infection'): {
                'favor_organizing_pneumonia': {'consolidation_bronchocentric', 'organizing_pattern'},
                'favor_acute_infection': {'consolidation_lobar', 'pleural_effusion', 'rapid_progression'}
            },
            ('acute_infection', 'organizing_pneumonia'): {
                'favor_organizing_pneumonia': {'consolidation_bronchocentric', 'organizing_pattern'},
                'favor_acute_infection': {'consolidation_lobar', 'pleural_effusion', 'rapid_progression'}
            },
            # OP vs CAP (both orderings)
            ('organizing_pneumonia', 'community_acquired_pneumonia'): {
                'favor_organizing_pneumonia': {'ground_glass', 'organizing_pattern'},
                'favor_community_acquired_pneumonia': {'consolidation_lobar', 'rapid_progression'}
            },
            ('community_acquired_pneumonia', 'organizing_pneumonia'): {
                'favor_organizing_pneumonia': {'ground_glass', 'organizing_pattern'},
                'favor_community_acquired_pneumonia': {'consolidation_lobar', 'rapid_progression'}
            }
        }

        # Priority of features for asking (higher = more diagnostic value)
        self.feature_diagnostic_value = {
            # Distribution features (highest priority - define pattern)
            'air_trapping': 10,
            'subpleural_sparing': 10,
            'mosaic_attenuation': 9,
            'basal_predominance': 9,
            'subpleural_predominance': 9,
            'upper_lobe_predominance': 9,
            'centrilobular_nodules': 9,

            # Pattern features (high priority - define diagnosis)
            'honeycombing': 8,
            'architectural_distortion': 8,
            'traction_bronchiectasis': 8,
            'consolidation_bronchocentric': 8,
            'bronchial_wall_thickening': 8,

            # Severity/extent (medium priority)
            'ground_glass_extent': 6,
            'consolidation_extent': 6,
            'reticulation_extent': 6,

            # Associated findings (lower priority)
            'pleural_effusion': 4,
            'pleural_thickening': 4,
            'mediastinal_lymphadenopathy': 4,

            # Demographics/history (lowest - already known)
            'exposure_history': 2,
            'symptom_duration': 2
        }

    def get_discriminating_features(self, diagnosis1: str, diagnosis2: str) -> Tuple[Set[str], Set[str]]:
        """Get features that distinguish between two diagnoses.

        Args:
            diagnosis1: Primary diagnosis
            diagnosis2: Alternative diagnosis to distinguish from

        Returns:
            (features_favoring_diagnosis1, features_favoring_diagnosis2)
        """
        pair = (diagnosis1, diagnosis2)
        if pair not in self.discriminating_features:
            # Try reversed pair
            pair = (diagnosis2, diagnosis1)
            if pair not in self.discriminating_features:
                return set(), set()
            discriminators = self.discriminating_features[pair]
            # Return in reverse order since we flipped the pair
            favor_alt = discriminators.get(f'favor_{diagnosis1}', set())
            favor_primary = discriminators.get(f'favor_{diagnosis2}', set())
            return favor_primary, favor_alt

        discriminators = self.discriminating_features[pair]
        favor_1 = discriminators.get(f'favor_{diagnosis1}', set())
        favor_2 = discriminators.get(f'favor_{diagnosis2}', set())
        return favor_1, favor_2

    def get_identifying_features(self, diagnosis: str) -> Dict[str, Set[str]]:
        """Get features that identify a diagnosis.

        Args:
            diagnosis: Diagnosis ID

        Returns:
            Dict with 'strongly_supporting', 'supporting', 'excluding'
        """
        return self.identifying_features.get(diagnosis, {
            'strongly_supporting': set(),
            'supporting': set(),
            'excluding': set()
        })

    def score_question_by_diagnostic_value(self,
                                           finding: str,
                                           current_differential: List[str],
                                           current_findings: Set[str]) -> float:
        """Score how well a question would discriminate between current diagnoses.

        Args:
            finding: Finding ID to ask about
            current_differential: List of current diagnostic hypotheses
            current_findings: Already known findings

        Returns:
            Diagnostic value score (higher = more discriminating)
        """
        if len(current_differential) < 2:
            # If only one diagnosis, any discriminating finding is valuable
            return self.feature_diagnostic_value.get(finding, 2.0)

        # Calculate how many diagnoses this finding would discriminate between
        discriminating_count = 0
        primary = current_differential[0]

        for alternative in current_differential[1:]:
            favor_primary, favor_alt = self.get_discriminating_features(primary, alternative)

            if finding in favor_primary or finding in favor_alt:
                discriminating_count += 1

        # Base score from diagnostic value dictionary
        base_score = self.feature_diagnostic_value.get(finding, 2.0)

        # Multiply by how many diagnoses it distinguishes
        discrimination_multiplier = (discriminating_count / (len(current_differential) - 1)) if current_differential else 1.0

        final_score = base_score * (1.0 + discrimination_multiplier)

        return final_score

    def get_discriminating_features_for_differential(self,
                                                     current_differential: List[str]) -> Set[str]:
        """Get all features that would discriminate between current diagnoses.

        Args:
            current_differential: List of diagnostic hypotheses

        Returns:
            Set of finding IDs that discriminate between them
        """
        discriminating = set()

        if len(current_differential) < 2:
            return discriminating

        primary = current_differential[0]

        for alternative in current_differential[1:]:
            favor_primary, favor_alt = self.get_discriminating_features(primary, alternative)
            discriminating.update(favor_primary)
            discriminating.update(favor_alt)

        return discriminating

    def filter_features_by_diagnostic_value(self,
                                            candidate_features: Set[str],
                                            current_differential: List[str]) -> List[Tuple[str, float]]:
        """Filter and rank features by diagnostic value for current differential.

        Args:
            candidate_features: Features to evaluate
            current_differential: Current diagnostic hypotheses

        Returns:
            List of (feature, score) tuples, sorted by score (descending)
        """
        scored = []

        for feature in candidate_features:
            score = self.score_question_by_diagnostic_value(
                feature, current_differential, set()
            )
            scored.append((feature, score))

        # Sort by score descending (highest diagnostic value first)
        return sorted(scored, key=lambda x: x[1], reverse=True)
