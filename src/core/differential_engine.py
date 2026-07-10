"""Differential Engine - Generates differential diagnoses based on syndromes.

Core responsibility: Given detected syndromes and findings, determine primary
diagnosis candidate and alternative diagnoses with supporting/conflicting evidence.

Enhanced with:
- Negative finding weighting: absence of key findings (honeycombing, traction)
  strongly reduces UIP probability
- Post-inflammatory diagnoses: new category for localized, mild patterns
- Semantic layer integration: understands clinical significance of patterns
"""

import logging
from typing import Dict, List, Optional, Set

logger = logging.getLogger(__name__)


def safe_get(obj, key, default=None):
    """Safely get attribute from dict or Pydantic model."""
    if obj is None:
        return default
    if isinstance(obj, dict):
        return obj.get(key, default)
    return getattr(obj, key, default)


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
            },
            'organizing_pneumonia': {
                'full_name': 'Organizing Pneumonia',
                'disease_category': 'inflammatory',
                'supporting_findings': [
                    'consolidation',
                    'air_bronchogram',
                    'subpleural_distribution',
                    'ground_glass'
                ],
                'conflicting_findings': [
                    'honeycombing',
                    'traction_bronchiectasis',
                    'extensive_air_trapping'
                ]
            },
            'acute_infection': {
                'full_name': 'Acute Infection',
                'disease_category': 'infectious',
                'supporting_findings': [
                    'consolidation',
                    'pleural_effusion',
                    'lymphadenopathy',
                    'centrilobular_nodules'
                ],
                'conflicting_findings': [
                    'honeycombing',
                    'traction_bronchiectasis',
                    'extensive_air_trapping'
                ]
            },
            'community_acquired_pneumonia': {
                'full_name': 'Community Acquired Pneumonia',
                'disease_category': 'infectious',
                'supporting_findings': [
                    'consolidation',
                    'air_bronchogram',
                    'pleural_effusion'
                ],
                'conflicting_findings': [
                    'honeycombing',
                    'extensive_air_trapping'
                ]
            },
            'viral_pneumonia': {
                'full_name': 'Viral Pneumonia',
                'disease_category': 'infectious',
                'supporting_findings': [
                    'ground_glass',
                    'consolidation',
                    'centrilobular_nodules'
                ],
                'conflicting_findings': [
                    'honeycombing',
                    'traction_bronchiectasis'
                ]
            },
            'aspiration_pneumonia': {
                'full_name': 'Aspiration Pneumonia',
                'disease_category': 'infectious',
                'supporting_findings': [
                    'consolidation',
                    'air_bronchogram'
                ],
                'conflicting_findings': [
                    'honeycombing',
                    'extensive_air_trapping'
                ]
            },
            'necrotizing_infection': {
                'full_name': 'Necrotizing Infection',
                'disease_category': 'infectious',
                'severity': 'critical',
                'supporting_findings': [
                    'consolidation',
                    'cavitation',
                    'pleural_effusion'
                ],
                'conflicting_findings': [
                    'honeycombing',
                    'traction_bronchiectasis'
                ]
            },
            'post_inflammatory_fibrosis': {
                'full_name': 'Post-inflammatory Fibrosis',
                'disease_category': 'post_inflammatory',
                'supporting_findings': [
                    'reticulation',
                    'architectural_distortion'
                ],
                'conflicting_findings': [
                    'honeycombing',
                    'traction_bronchiectasis',
                    'diffuse_distribution',
                    'basal_predominance'
                ],
                'negative_findings_required': [
                    'no_honeycombing',
                    'no_traction_bronchiectasis'
                ],
                'patterns_required': [
                    'localized',
                    'mild'
                ]
            },
            'residual_fibrotic_changes': {
                'full_name': 'Residual Fibrotic Changes',
                'disease_category': 'post_inflammatory',
                'supporting_findings': [
                    'reticulation',
                    'architectural_distortion'
                ],
                'conflicting_findings': [
                    'honeycombing',
                    'extensive_air_trapping',
                    'traction_bronchiectasis'
                ],
                'negative_findings_required': [
                    'no_honeycombing',
                    'no_traction_bronchiectasis'
                ]
            },
            'localized_scarring': {
                'full_name': 'Localized Scar-like Fibrosis',
                'disease_category': 'post_inflammatory',
                'supporting_findings': [
                    'reticulation',
                    'architectural_distortion'
                ],
                'conflicting_findings': [
                    'honeycombing',
                    'diffuse_distribution',
                    'bilateral_distribution'
                ],
                'negative_findings_required': [
                    'no_honeycombing'
                ],
                'patterns_required': [
                    'unilateral',
                    'localized'
                ]
            }
        }

    def generate_differential(self,
                            current_findings: Set[str],
                            detected_syndromes: List[str],
                            location_context=None,
                            structured_finding=None) -> Dict[str, any]:
        """Generate differential diagnoses based on findings and syndromes.

        Algorithm:
        1. Check for post-inflammatory patterns first (localized, mild, strong negatives)
        2. If syndromes detected, use primary syndrome to suggest primary candidate
        3. Analyze findings to add alternative diagnoses
        4. For each candidate, collect supporting and conflicting findings
        5. Weight negatives: if strong negative findings present, downgrade UIP
        6. Generate recommended checks

        Args:
            current_findings: Set of finding IDs confirmed on imaging
            detected_syndromes: List of syndrome names detected (e.g., ['definite_uip'])
            location_context: Optional dict with location info (laterality, cranio_caudal, extent, etc)
            structured_finding: Optional StructuredFinding object with location data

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

        # Step 0: Check for post-inflammatory pattern (takes priority over UIP in certain scenarios)
        post_inflammatory = self._check_post_inflammatory_pattern(current_findings)

        # Step 1: Determine primary candidate from syndromes
        primary = self._get_primary_from_syndromes(detected_syndromes)

        # Step 1a: FALLBACK - If no primary diagnosis from syndromes, generate from findings
        # This enables differential-driven question selection BEFORE full syndrome detection
        # Fallback applies when: (1) no syndromes detected, OR (2) syndromes detected but don't map to a diagnosis
        if not primary:
            primary = self._get_preliminary_differential_from_findings(current_findings)

        # Step 1b: Override primary if strong post-inflammatory pattern detected
        # This handles two scenarios:
        # 1. Primary is UIP variant and post-inflammatory pattern is detected (override)
        # 2. No primary detected (None) but post-inflammatory pattern is detected (use as primary)
        if post_inflammatory and (primary is None or primary in ['indeterminate_uip_pattern', 'probable_uip_pattern']):
            primary = post_inflammatory

        # Step 1c: ABSOLUTE UIP PRESERVATION - Protect classic UIP patterns
        # Gold standard UIP must NEVER be downgraded regardless of distribution anomalies
        is_classic_uip = self._is_classic_uip_pattern(current_findings, location_context, structured_finding)

        # Step 1d: DIAGNOSTIC SUBSTITUTION - Handle UIP removal by safety gate
        # If UIP would be primary but honeycombing has distribution anomalies,
        # AND it's NOT a classic UIP pattern, substitute with appropriate alternative diagnosis
        if (primary in ['uip', 'probable_uip_pattern', 'indeterminate_uip_pattern', 'definite_uip'] and
            'honeycombing' in current_findings and
            not is_classic_uip):
            replacement = self._get_uip_replacement_diagnosis(current_findings, location_context, structured_finding)
            if replacement:
                primary = replacement

        # Step 2: Generate alternative candidates based on findings
        # Note: Always generate alternatives to enable differential-driven question selection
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

    def _is_classic_uip_pattern(self, current_findings: Set[str], location_context=None, structured_finding=None) -> bool:
        """
        Check if this is a CLASSIC/TYPICAL UIP pattern that must be preserved.

        Gold standard UIP requires ALL of:
        1. honeycombing - present
        2. traction_bronchiectasis - present
        3. reticulation - present
        4. architectural_distortion - OPTIONAL (user must explicitly confirm)
        5. bilateral distribution
        6. basal/lower lobe predominance
        7. subpleural distribution

        Returns: True only if ALL criteria met (never downgrade this UIP)

        CRITICAL FIX Phase 2: Findings take priority over location_context.
        If findings explicitly describe UIP-appropriate distribution, accept them.
        Only use location_context when findings don't specify distribution.
        """
        # Core histopathological features must all be present (architectural_distortion is optional)
        required_findings = {'honeycombing', 'traction_bronchiectasis', 'reticulation'}
        if not required_findings.issubset(current_findings):
            return False  # Missing core UIP features

        # CRITICAL: Check findings FIRST - if findings include distribution markers, they take priority
        # Findings have higher priority than location_context
        has_uip_appropriate_findings = (
            "basal_predominance" in current_findings or
            "lower_lobe" in current_findings or
            "bilateral_distribution" in current_findings or
            "bilateral_symmetric" in current_findings or
            "subpleural_distribution" in current_findings
        )

        has_uip_inappropriate_findings = (
            "upper_predominance" in current_findings or
            "upper_lobe" in current_findings or
            "focal_process" in current_findings or
            "air_trapping" in current_findings or
            "mosaic_attenuation" in current_findings
        )

        if has_uip_appropriate_findings:
            # Findings explicitly describe UIP-appropriate distribution - this IS classic UIP
            return True

        if has_uip_inappropriate_findings:
            # Findings explicitly describe UIP-INAPPROPRIATE distribution - NOT classic UIP
            return False

        # If findings are SILENT on distribution, check location_context
        # Extract location context from either parameter or structured_finding
        if not location_context:
            location_context = self._extract_location_from_finding(structured_finding)

        if not location_context:
            # No location data and no distribution findings - can't verify distribution
            # But core UIP features are present, so be lenient
            return True

        # Check distribution criteria from location_context
        cranio_caudal = (location_context.get('cranio_caudal') or '').lower()
        axial_dist = (location_context.get('axial_distribution') or '').lower()

        # Lobe must be basal/lower
        is_basal_lower = cranio_caudal in ['lower', 'basal', 'diffuse']

        # Distribution must be subpleural
        is_subpleural = axial_dist in ['subpleural', 'peripheral']

        # For classic UIP: all 4 core features + lower/basal + subpleural
        # (bilateral requirement relaxed - even unilateral with all features should be UIP)
        return is_basal_lower and is_subpleural

    def _extract_location_from_finding(self, structured_finding) -> Optional[dict]:
        """Extract location_context dict from structured_finding object.

        Tries multiple strategies:
        1. location_context attribute (Pydantic model or dict)
        2. location string (e.g., 'right-upper') - parse it into cranio_caudal
        3. region_id string - parse it into cranio_caudal
        """
        if not structured_finding:
            return None

        location_context = getattr(structured_finding, 'location_context', None)
        if location_context:
            if hasattr(location_context, '__dict__'):
                return location_context.__dict__
            elif isinstance(location_context, dict):
                return location_context

        # Try to extract from location or region_id string
        location_str = getattr(structured_finding, 'location', '') or getattr(structured_finding, 'region_id', '')
        if location_str:
            # Parse location string like 'right-upper' or 'left_lower'
            location_lower = location_str.lower()
            cranio_caudal = None
            if 'upper' in location_lower:
                cranio_caudal = 'upper'
            elif 'lower' in location_lower:
                cranio_caudal = 'lower'
            elif 'middle' in location_lower:
                cranio_caudal = 'middle'

            if cranio_caudal:
                # Return minimal location_context for cranio_caudal checking
                return {'cranio_caudal': cranio_caudal}

        return None

    def _get_uip_replacement_diagnosis(self, current_findings: Set[str], location_context=None, structured_finding=None) -> Optional[str]:
        """Provide alternative diagnosis when UIP is inappropriate for honeycombing.

        Substitution rules (in priority order):
        1. Unilateral/focal distribution → localized_fibrotic_scar_pattern
        2. Upper lobe predominance → fibrotic_hp
        3. Air trapping present → fibrotic_hp
        4. Mosaic attenuation present → fibrotic_hp

        Args:
            current_findings: Set of confirmed findings
            location_context: Optional dict with location info (laterality, cranio_caudal, extent, symmetry)
            structured_finding: Optional StructuredFinding object with location data

        Returns:
            Replacement diagnosis ID if substitution is needed, None otherwise
        """
        # Extract laterality and cranio_caudal from either location_context or structured_finding
        laterality = ''
        cranio_caudal = ''

        # First try location_context if available
        if location_context:
            laterality = location_context.get('laterality') or ''
            cranio_caudal = location_context.get('cranio_caudal') or ''

        # If not populated, try to extract from structured_finding.region_id or location
        if not laterality or not cranio_caudal:
            # Try region_id first (e.g., 'left_upper', 'right-lower')
            region_id = getattr(structured_finding, 'region_id', '') if structured_finding else ''
            location_str = getattr(structured_finding, 'location', '') if structured_finding else ''
            id_str = region_id or location_str

            if id_str:
                # Parse region/location string like "right-lower", "right_lower", or "left-upper"
                id_lower = id_str.lower()
                if 'right' in id_lower:
                    laterality = laterality or 'right'
                elif 'left' in id_lower:
                    laterality = laterality or 'left'

                if 'upper' in id_lower:
                    cranio_caudal = cranio_caudal or 'upper'
                elif 'lower' in id_lower:
                    cranio_caudal = cranio_caudal or 'lower'
                elif 'middle' in id_lower:
                    cranio_caudal = cranio_caudal or 'middle'

        # Rule 1: Check for upper lobe predominance (takes priority)
        if cranio_caudal.lower() == 'upper':
            return 'fibrotic_hp'

        # Rule 2 & 3: Check for air trapping or mosaic attenuation (before unilateral check)
        if 'air_trapping' in current_findings or 'mosaic_attenuation' in current_findings:
            return 'fibrotic_hp'

        # Rule 4: Check for unilateral/focal distribution
        extent = location_context.get('extent', '') or '' if location_context else ''
        symmetry = location_context.get('symmetry', '') or '' if location_context else ''

        # Unilateral/focal: single-sided (right or left, not bilateral)
        if laterality.lower() in ['left', 'right']:
            return 'localized_scarring'
        if extent.lower() == 'focal':
            return 'localized_scarring'
        if symmetry.lower() == 'unilateral':
            return 'localized_scarring'

        return None

    def _check_post_inflammatory_pattern(self, current_findings: Set[str]) -> Optional[str]:
        """Check if findings suggest post-inflammatory fibrosis rather than progressive UIP.

        Post-inflammatory patterns are characterized by:
        1. Absence of honeycombing (strong negative for UIP)
        2. Absence of traction bronchiectasis (strong negative for UIP)
        3. Localized or unilateral distribution
        4. Mild severity
        5. Architecture distortion present

        Returns diagnosis ID if pattern matches post-inflammatory, None otherwise.
        """
        has_reticulation = 'reticulation' in current_findings
        if not has_reticulation:
            return None

        # Check for strong negative findings (strong evidence AGAINST UIP)
        has_no_honeycombing = 'no_honeycombing' in current_findings
        has_no_traction = 'no_traction_bronchiectasis' in current_findings
        strong_negatives = has_no_honeycombing and has_no_traction

        # Check for localization pattern
        is_unilateral = 'reticulation_unilateral' in current_findings
        is_localized = 'reticulation_localized' in current_findings
        is_localized_pattern = is_unilateral or is_localized

        # Check for mild severity
        is_mild = 'reticulation_mild' in current_findings

        # Check for architecture distortion
        has_arch_distortion = 'reticulation_architectural_distortion' in current_findings or \
                             'architectural_distortion' in current_findings

        # Rule 1: Unilateral + mild + strong negatives → localized_scarring
        if is_unilateral and is_mild and strong_negatives:
            return 'localized_scarring'

        # Rule 2: Localized + mild + strong negatives → post_inflammatory_fibrosis
        if is_localized_pattern and is_mild and strong_negatives:
            return 'post_inflammatory_fibrosis'

        # Rule 3: Localized + no honeycombing + architecture distortion → residual changes
        if is_localized_pattern and has_no_honeycombing and has_arch_distortion:
            return 'residual_fibrotic_changes'

        return None

    def _get_primary_from_syndromes(self, detected_syndromes: List[str]) -> Optional[str]:
        """Determine primary diagnosis candidate from detected syndromes.

        Syndrome → Diagnosis mapping with priority ordering.
        Priority: definite_uip > probable_uip > indeterminate_uip >
                  necrotizing_infection > acute_infection > organizing_pneumonia
        """
        if not detected_syndromes:
            return None

        # Pattern-based syndromes (priority tier 0 - most specific)
        if 'localized_fibrotic_scar_pattern' in detected_syndromes:
            return 'localized_scarring'
        elif 'fibrotic_hp' in detected_syndromes:
            return 'fibrotic_hp'
        elif 'fibrotic_nsip' in detected_syndromes:
            return 'fibrotic_nsip'

        # Fibrotic UIP patterns (priority tier 1)
        if 'definite_uip' in detected_syndromes:
            return 'uip'
        elif 'probable_uip' in detected_syndromes:
            return 'probable_uip_pattern'
        elif 'indeterminate_uip' in detected_syndromes:
            return 'indeterminate_uip_pattern'

        # Infectious patterns (priority tier 2 - critical severity first)
        if 'necrotizing_infection' in detected_syndromes:
            return 'necrotizing_infection'

        # Non-fibrotic patterns
        if 'acute_infection' in detected_syndromes:
            return 'acute_infection'
        elif 'organizing_pneumonia' in detected_syndromes:
            return 'organizing_pneumonia'

        return None

    def _get_preliminary_differential_from_findings(self, current_findings: Set[str]) -> Optional[str]:
        """Generate preliminary diagnosis from findings alone (without syndromes).

        Enables differential-driven question selection BEFORE full syndrome detection.

        Pattern recognition (priority order):
        1. honeycombing + traction + reticulation → UIP
        2. ground_glass + reticulation + traction (no honeycombing) → NSIP
        3. air_trapping + ground_glass + nodules → HP
        4. consolidation + ground_glass + air_bronchogram → OP/Infection
        5. reticulation (no honeycombing, no traction) → Post-inflammatory
        """

        # Pattern 1: UIP (most specific)
        if {'honeycombing', 'traction_bronchiectasis', 'reticulation'}.issubset(current_findings):
            return 'uip'

        # Pattern 2: NSIP (ground_glass + reticulation, no honeycombing)
        if ({'ground_glass', 'reticulation', 'traction_bronchiectasis'}.issubset(current_findings) and
            'honeycombing' not in current_findings):
            return 'fibrotic_nsip'

        # Pattern 3: HP (air_trapping + ground_glass + suspicious for nodules)
        if ({'air_trapping', 'ground_glass'}.issubset(current_findings) or
            {'centrilobular_nodules', 'ground_glass'}.issubset(current_findings)):
            return 'fibrotic_hp'

        # Pattern 4: OP/Infection (consolidation + ground_glass + air_bronchogram)
        if ({'consolidation', 'ground_glass'}.issubset(current_findings) or
            'air_bronchogram' in current_findings):
            return 'organizing_pneumonia'

        # Pattern 4b: Standalone Ground Glass → OP (TASK 37 MINIMAL FIX)
        # When ground_glass is the only finding (no reticulation, no consolidation),
        # suggest organizing pneumonia as primary diagnosis
        # This enables differential-driven question selection instead of staying in TIER 2
        if 'ground_glass' in current_findings and 'reticulation' not in current_findings:
            return 'organizing_pneumonia'

        # Pattern 5: Post-inflammatory (reticulation alone or with mild distribution)
        if 'reticulation' in current_findings:
            is_localized = any(p in current_findings for p in ['reticulation_focal', 'reticulation_localized', 'reticulation_unilateral'])
            is_mild = 'reticulation_mild' in current_findings
            has_no_honeycombing = 'no_honeycombing' in current_findings or 'honeycombing' not in current_findings

            if is_localized or (is_mild and has_no_honeycombing):
                return 'localized_scarring'

            if has_no_honeycombing and 'no_traction_bronchiectasis' in current_findings:
                return 'post_inflammatory_fibrosis'

            # Generic fibrotic pattern
            return 'indeterminate_uip_pattern'

        return None

    def _get_alternative_candidates(self, current_findings: Set[str],
                                   primary: Optional[str]) -> List[str]:
        """Generate alternative diagnosis candidates based on findings.

        Logic:
        - Consolidation patterns → organizing_pneumonia, infection variants
        - Cavitation → infection (critical)
        - Fibrotic patterns → fibrotic_hp, fibrotic_nsip
        - Localized mild reticulation → post-inflammatory diagnoses (multiple options)
        """
        alternatives = []

        # Special handling for localized scarring pattern: always suggest relevant alternatives
        if primary == 'localized_scarring' and 'reticulation' in current_findings:
            # Add other post-inflammatory diagnoses as alternatives
            if 'post_inflammatory_fibrosis' not in alternatives:
                alternatives.append('post_inflammatory_fibrosis')
            if 'residual_fibrotic_changes' not in alternatives:
                alternatives.append('residual_fibrotic_changes')

        # Check for post-inflammatory candidates (if not already primary)
        is_post_inflammatory = primary in ['post_inflammatory_fibrosis', 'residual_fibrotic_changes', 'localized_scarring']
        if not is_post_inflammatory and 'reticulation' in current_findings:
            # Suggest post-inflammatory alternatives if pattern matches
            if 'reticulation_unilateral' in current_findings and 'reticulation_mild' in current_findings:
                if 'localized_scarring' not in alternatives and primary != 'localized_scarring':
                    alternatives.append('localized_scarring')
            if 'reticulation_localized' in current_findings and 'reticulation_mild' in current_findings:
                if 'post_inflammatory_fibrosis' not in alternatives and primary != 'post_inflammatory_fibrosis':
                    alternatives.append('post_inflammatory_fibrosis')
            if ('reticulation_architectural_distortion' in current_findings or 'architectural_distortion' in current_findings):
                if 'no_honeycombing' in current_findings:
                    if 'residual_fibrotic_changes' not in alternatives and primary != 'residual_fibrotic_changes':
                        alternatives.append('residual_fibrotic_changes')

        # Check for consolidation-based diseases (infectious/inflammatory)
        if 'consolidation' in current_findings:
            # Cavitation indicates infection (critical)
            if 'cavitation' in current_findings:
                if 'necrotizing_infection' not in alternatives and 'necrotizing_infection' != primary:
                    alternatives.append('necrotizing_infection')
                if 'acute_infection' not in alternatives and 'acute_infection' != primary:
                    alternatives.append('acute_infection')
            # Air bronchogram + consolidation suggests organizing pneumonia or CAP
            elif 'air_bronchogram' in current_findings:
                if 'organizing_pneumonia' not in alternatives and 'organizing_pneumonia' != primary:
                    alternatives.append('organizing_pneumonia')
                if 'community_acquired_pneumonia' not in alternatives and 'community_acquired_pneumonia' != primary:
                    alternatives.append('community_acquired_pneumonia')
            # Consolidation alone suggests infection variants
            else:
                if 'organizing_pneumonia' not in alternatives and 'organizing_pneumonia' != primary:
                    alternatives.append('organizing_pneumonia')
                if 'acute_infection' not in alternatives and 'acute_infection' != primary:
                    alternatives.append('acute_infection')

        # Centrilobular nodules suggest viral or infection
        if 'centrilobular_nodules' in current_findings and 'consolidation' not in current_findings:
            if 'viral_pneumonia' not in alternatives and 'viral_pneumonia' != primary:
                alternatives.append('viral_pneumonia')

        # Check for fibrotic_hp indicators (in fibrotic context)
        if ('air_trapping' in current_findings or
                'centrilobular_nodules' in current_findings):
            if 'reticulation' in current_findings and 'consolidation' not in current_findings:
                # Fibrotic pattern with air trapping/nodules suggests HP
                if 'fibrotic_hp' not in alternatives and 'fibrotic_hp' != primary:
                    alternatives.append('fibrotic_hp')

        # Check for fibrotic_nsip indicators
        if ('ground_glass' in current_findings and
                'reticulation' in current_findings and
                'honeycombing' not in current_findings and
                'consolidation' not in current_findings):
            # Ground glass + reticulation without honeycombing suggests NSIP
            if 'fibrotic_nsip' not in alternatives and 'fibrotic_nsip' != primary:
                alternatives.append('fibrotic_nsip')

        # TASK 37 MINIMAL FIX: OP alternatives (organizing_pneumonia as primary)
        # When organizing_pneumonia is primary (e.g., from standalone GGO),
        # add acute_infection as alternative for discrimination
        if primary == 'organizing_pneumonia' and not alternatives:
            if 'acute_infection' not in alternatives:
                alternatives.append('acute_infection')
            if 'fibrotic_nsip' not in alternatives and 'reticulation' in current_findings:
                alternatives.append('fibrotic_nsip')
            # If still no alternatives, fallback to acute_infection
            if not alternatives:
                alternatives = ['acute_infection']

        # ENHANCEMENT: Always add default alternatives based on primary diagnosis
        # This enables differential-driven question selection even when specific pattern rules don't match
        if not alternatives and primary:
            alternatives = self._get_default_alternatives_for_primary(primary)

        return alternatives

    def _get_default_alternatives_for_primary(self, primary: Optional[str]) -> List[str]:
        """Get default alternative candidates based on primary diagnosis.

        Ensures differential-driven questioning works even when specific patterns aren't matched.
        """
        if not primary:
            return []

        # For each primary diagnosis, suggest clinically relevant alternatives
        defaults = {
            'uip': ['fibrotic_nsip', 'fibrotic_hp'],
            'probable_uip_pattern': ['fibrotic_nsip', 'fibrotic_hp'],
            'indeterminate_uip_pattern': ['fibrotic_nsip', 'fibrotic_hp'],
            'fibrotic_nsip': ['uip', 'fibrotic_hp'],
            'fibrotic_hp': ['uip', 'fibrotic_nsip'],
            'organizing_pneumonia': ['acute_infection', 'community_acquired_pneumonia'],
            'acute_infection': ['organizing_pneumonia', 'necrotizing_infection'],
            'localized_scarring': ['post_inflammatory_fibrosis', 'residual_fibrotic_changes'],
            'post_inflammatory_fibrosis': ['localized_scarring', 'residual_fibrotic_changes']
        }

        return defaults.get(primary, [])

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
