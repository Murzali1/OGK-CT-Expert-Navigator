"""Syndrome Layer - Pattern-based syndrome detection with safety gates.

Bridges imaging findings to clinical syndromes with realistic criteria.

Problem: Old logic assigned UIP diagnosis without checking distribution constraints.
Solution: Analyze pattern (distribution, severity, associated findings) AND apply
          distribution safety gates to prevent inappropriate UIP diagnosis.

Architecture:
  Findings (raw imaging features)
    ↓
  SyndromeLayer.identify_syndrome() [with location context + safety gates]
    ↓
  Syndrome ID (pattern name)
    ↓
  SyndromeEngine.detect_syndromes() (returns syndrome objects)
"""

from typing import Set, Optional, Dict, Any
from .uip_distribution_safety_gate import uip_safety_gate


class SyndromeLayer:
    """Detects clinical syndrome patterns from imaging findings."""

    def __init__(self):
        """Initialize syndrome detection logic."""
        pass

    def identify_syndrome(
        self,
        findings: Set[str],
        location_context: Optional[Dict[str, Any]] = None,
        structured_finding: Optional[Any] = None,
    ) -> Optional[str]:
        """Identify which syndrome pattern findings match.

        Analyzes distribution, severity, and key findings to determine
        if pattern matches: definite_uip, probable_uip, indeterminate_uip,
        localized_fibrotic_scar, fibrotic_hp, fibrotic_nsip, organizing_pneumonia,
        or infection patterns.

        Args:
            findings: Set of confirmed imaging findings
            location_context: Optional dict with location info (laterality, distribution, etc)
            structured_finding: Optional StructuredFinding object with location data

        Returns:
            Syndrome pattern ID or None if unclassifiable
        """
        # Check each syndrome in order of diagnostic specificity (most specific first)

        # 1. LOCALIZED GROUND GLASS PATTERN (NEW - TASK 2)
        # Ground glass with focal/patchy distribution and no diffuse findings
        if self._matches_localized_ground_glass(findings):
            return 'localized_ground_glass_pattern'

        # 2. DEFINITE UIP PATTERN (highest specificity)
        if self._matches_definite_uip(findings):
            return 'definite_uip'

        # 3. LOCALIZED FIBROTIC SCAR PATTERN (clinically distinct)
        if self._matches_localized_fibrotic_scar(findings):
            return 'localized_fibrotic_scar_pattern'

        # 3. PROBABLE UIP PATTERN - with distribution safety gate
        if self._matches_probable_uip(findings, location_context, structured_finding):
            return 'probable_uip'

        # 4. FIBROTIC HP PATTERN
        if self._matches_fibrotic_hp(findings):
            return 'fibrotic_hp'

        # 5. FIBROTIC NSIP PATTERN
        if self._matches_fibrotic_nsip(findings):
            return 'fibrotic_nsip'

        # 6. NECROTIZING INFECTION PATTERN (critical)
        if self._matches_necrotizing_infection(findings):
            return 'necrotizing_infection'

        # 7. ACUTE INFECTION PATTERN
        if self._matches_acute_infection(findings):
            return 'acute_infection'

        # 8. ORGANIZING PNEUMONIA PATTERN
        if self._matches_organizing_pneumonia(findings):
            return 'organizing_pneumonia'

        # 9. INDETERMINATE UIP PATTERN (default for reticulation without clear pattern)
        if self._matches_indeterminate_uip(findings):
            return 'indeterminate_uip'

        return None

    # ========== SYNDROME PATTERN MATCHERS ==========

    def _matches_localized_ground_glass(self, findings: Set[str]) -> bool:
        """TASK 2: Localized ground glass pattern.

        Activation criteria:
        Required:
        - ground_glass

        Supporting:
        - focal_process OR patchy_process

        Expected for:
        left_upper + subpleural + focal + asymmetric + ground_glass
        → syndrome activated
        """
        # Required: ground_glass
        if 'ground_glass' not in findings:
            return False

        # Supporting: focal or patchy distribution
        has_localized_distribution = (
            'focal_process' in findings or
            'patchy_process' in findings
        )

        # Localized ground glass should NOT have extensive bilateral findings
        has_extensive_findings = (
            'bilateral_distribution' in findings and
            'reticulation' in findings
        )

        return (
            has_localized_distribution and
            not has_extensive_findings
        )

    def _matches_definite_uip(self, findings: Set[str]) -> bool:
        """Definite UIP requires ALL: bilateral, basal, reticulation, honeycombing, traction."""
        required = {
            'reticulation',
            'honeycombing',
            'traction_bronchiectasis',
            'basal_predominance'
        }

        # Check bilateral distribution
        has_bilateral = 'bilateral_distribution' in findings or (
            'reticulation_bilateral' in findings
        )

        return (
            has_bilateral and
            required.issubset(findings) and
            not self._has_uip_exclusions(findings)
        )

    def _matches_probable_uip(
        self,
        findings: Set[str],
        location_context: Optional[Dict[str, Any]] = None,
        structured_finding: Optional[Any] = None,
    ) -> bool:
        """Probable UIP: bilateral, basal, reticulation, traction (no honeycombing req'd).

        CRITICAL: Apply distribution safety gate to prevent inappropriate UIP diagnosis.
        """
        # Check base UIP criteria
        required = {
            'reticulation',
            'traction_bronchiectasis',
            'basal_predominance'
        }

        # Check bilateral
        has_bilateral = 'bilateral_distribution' in findings or (
            'reticulation_bilateral' in findings
        )

        # Exclude if extensive ground glass (suggests NSIP instead)
        if self._is_extensive_ground_glass(findings):
            return False

        base_match = (
            has_bilateral and
            required.issubset(findings) and
            not self._has_uip_exclusions(findings)
        )

        if not base_match:
            return False

        # SAFETY GATE: Check distribution constraints (especially for honeycombing cases)
        allow_uip, _ = uip_safety_gate.should_allow_probable_uip(
            findings, location_context, structured_finding
        )
        return allow_uip

    def _matches_indeterminate_uip(self, findings: Set[str]) -> bool:
        """Indeterminate UIP: reticulation present but pattern unclear."""
        return 'reticulation' in findings

    def _matches_localized_fibrotic_scar(self, findings: Set[str]) -> bool:
        """Localized fibrotic scar: focal, unilateral, mild, with distortion + strong negatives.

        Criteria:
        - Focal OR upper lobe distribution
        - Unilateral OR upper lobe location
        - Mild severity
        - Architectural distortion present
        - Strong negatives: ≥2 of (no traction, no honeycombing, no air trapping, no ground glass)
        """
        # Distribution: focal or upper
        is_focal_or_upper = (
            'reticulation_focal' in findings or
            'reticulation_upper' in findings or
            'upper_lobe' in findings or
            'focal' in findings
        )

        # Laterality/location: unilateral or upper
        is_unilateral_or_upper = (
            'reticulation_unilateral' in findings or
            'unilateral' in findings or
            'upper_lobe' in findings or
            'reticulation_upper' in findings
        )

        # Severity: mild
        is_mild = 'reticulation_mild' in findings or 'mild' in findings

        # Architecture: distortion present
        has_distortion = (
            'reticulation_with_distortion' in findings or
            'reticulation_architectural_distortion' in findings or
            'architectural_distortion' in findings or
            'with_distortion' in findings
        )

        # Strong negatives: count presence of absence
        negatives = [
            'no_traction_bronchiectasis' in findings or 'reticulation_no_traction' in findings,
            'no_honeycombing' in findings or 'reticulation_no_honeycombing' in findings,
            'no_air_trapping' in findings,
            'no_ground_glass' in findings or 'reticulation_no_ground_glass' in findings,
        ]
        strong_negative_count = sum(negatives)

        # All criteria must be met
        return (
            is_focal_or_upper and
            is_unilateral_or_upper and
            is_mild and
            has_distortion and
            strong_negative_count >= 2  # At least 2 strong negatives
        )

    def _matches_fibrotic_hp(self, findings: Set[str]) -> bool:
        """Fibrotic HP: reticulation + air trapping + upper/centrilobular distribution."""
        has_reticulation = 'reticulation' in findings
        has_air_trapping = 'air_trapping' in findings or 'reticulation_with_air_trapping' in findings

        # Upper or centrilobular distribution
        is_upper_or_centrilobular = (
            'reticulation_upper' in findings or
            'upper_lobe' in findings or
            'centrilobular_nodules' in findings or
            'centrilobular' in findings
        )

        return has_reticulation and has_air_trapping and is_upper_or_centrilobular

    def _matches_fibrotic_nsip(self, findings: Set[str]) -> bool:
        """Fibrotic NSIP: reticulation + ground glass + bilateral."""
        has_reticulation = 'reticulation' in findings
        has_ground_glass = 'ground_glass' in findings or 'reticulation_with_ground_glass' in findings

        is_bilateral = 'bilateral_distribution' in findings or 'reticulation_bilateral' in findings

        # Exclude if honeycombing present (suggests UIP instead)
        if 'honeycombing' in findings:
            return False

        # Exclude if extensive air trapping (suggests HP)
        if self._is_extensive_air_trapping(findings):
            return False

        return has_reticulation and has_ground_glass and is_bilateral

    def _matches_organizing_pneumonia(self, findings: Set[str]) -> bool:
        """Organizing pneumonia: consolidation + bronchial/subpleural + air bronchogram."""
        has_consolidation = 'consolidation' in findings

        # Distribution: bronchial or subpleural
        is_bronchial_or_subpleural = (
            'subpleural_distribution' in findings or
            'subpleural' in findings or
            'peribronchial' in findings or
            'bronchial' in findings
        )

        has_air_bronchogram = 'air_bronchogram' in findings

        return has_consolidation and is_bronchial_or_subpleural and has_air_bronchogram

    def _matches_acute_infection(self, findings: Set[str]) -> bool:
        """Acute infection: consolidation or ground glass + typical distribution."""
        has_consolidation_or_gg = (
            'consolidation' in findings or
            'ground_glass' in findings or
            'reticulation_with_ground_glass' in findings
        )

        # Distribution: centrilobular, random, or lobar
        is_typical_distribution = (
            'centrilobular_nodules' in findings or
            'centrilobular' in findings or
            'lobar_consolidation' in findings
        )

        # Exclude fibrot patterns
        if self._is_fibrotic_pattern(findings):
            return False

        return has_consolidation_or_gg and is_typical_distribution

    def _matches_necrotizing_infection(self, findings: Set[str]) -> bool:
        """Necrotizing infection: consolidation + cavitation + pleural effusion."""
        has_consolidation = 'consolidation' in findings
        has_cavitation = 'cavitation' in findings
        has_pleural = 'pleural_effusion' in findings

        return has_consolidation and has_cavitation and has_pleural

    # ========== HELPER METHODS ==========

    def _has_uip_exclusions(self, findings: Set[str]) -> bool:
        """Check for findings that exclude UIP diagnosis.

        UIP should be EXCLUDED if ANY of:
        - Unilateral distribution
        - Focal/upper lobe location
        - No traction bronchiectasis
        - No honeycombing
        - Mild severity (UIP typically moderate-severe)
        """
        exclusions = 0

        # Unilateral is strong exclusion
        if 'unilateral' in findings or 'reticulation_unilateral' in findings:
            exclusions += 2  # Weight more heavily

        # Focal/upper is strong exclusion
        if 'focal' in findings or 'reticulation_focal' in findings or 'upper_lobe' in findings:
            exclusions += 2

        # Missing traction is significant exclusion
        if 'no_traction_bronchiectasis' in findings or 'reticulation_no_traction' in findings:
            exclusions += 1

        # Missing honeycombing is significant exclusion
        if 'no_honeycombing' in findings or 'reticulation_no_honeycombing' in findings:
            exclusions += 1

        # Mild severity excludes definite UIP
        if 'mild' in findings or 'reticulation_mild' in findings:
            exclusions += 1

        # Need at least 2 strong exclusion factors to rule out
        return exclusions >= 2

    def _is_extensive_ground_glass(self, findings: Set[str]) -> bool:
        """Check if extensive ground glass present (suggests NSIP, not UIP)."""
        return (
            'ground_glass' in findings and
            'reticulation_with_ground_glass' in findings
        )

    def _is_extensive_air_trapping(self, findings: Set[str]) -> bool:
        """Check if extensive air trapping present (suggests HP, not NSIP)."""
        return (
            'air_trapping' in findings or
            'reticulation_with_air_trapping' in findings
        )

    def _is_fibrotic_pattern(self, findings: Set[str]) -> bool:
        """Check if pattern suggests fibrosis (not acute infection)."""
        return (
            'reticulation' in findings or
            'architectural_distortion' in findings or
            'traction_bronchiectasis' in findings
        )

    def get_syndrome_description(self, syndrome_id: str) -> str:
        """Get human-readable description of syndrome.

        Args:
            syndrome_id: Syndrome ID (e.g., 'definite_uip')

        Returns:
            Clinical description
        """
        descriptions = {
            'definite_uip': 'Definite UIP Pattern — bilateral, basal, with honeycombing and traction',
            'probable_uip': 'Probable UIP Pattern — bilateral, basal, with traction (no honeycombing)',
            'indeterminate_uip': 'Indeterminate for UIP — reticulation present but pattern unclear',
            'localized_fibrotic_scar_pattern': 'Localized Fibrotic Scar — focal, unilateral, mild with distortion',
            'fibrotic_hp': 'Fibrotic Hypersensitivity Pneumonitis — upper lobe, air trapping',
            'fibrotic_nsip': 'Fibrotic NSIP — bilateral, ground glass predominant',
            'organizing_pneumonia': 'Organizing Pneumonia — consolidation with air bronchogram',
            'acute_infection': 'Acute Infection — consolidation or ground glass, typical distribution',
            'necrotizing_infection': 'Necrotizing Infection — consolidation with cavitation',
        }
        return descriptions.get(syndrome_id, 'Unknown syndrome')
