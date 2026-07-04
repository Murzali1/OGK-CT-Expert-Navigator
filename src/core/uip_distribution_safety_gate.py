"""
UIP Distribution Safety Gate - Prevents inappropriate UIP diagnosis based on distribution.

Clinical Rule: Confident/Probable UIP requires specific distribution patterns:
- Bilateral involvement (not unilateral/focal)
- Basal/Lower lobe predominance (not upper lobe)
- Subpleural distribution (not peribronchovascular-only)
- Fibrotic features (traction bronchiectasis, reticulation)

Blocking rules prevent UIP when:
- Unilateral or focal distribution
- Upper lobe predominance
- Peribronchovascular-only pattern
- Air trapping (suggests HP instead)
- Mosaic attenuation (suggests HP instead)
"""

from typing import Set, Optional, Dict, Any


class UIPDistributionSafetyGate:
    """Gates UIP diagnosis based on distribution and location context."""

    def should_allow_probable_uip(
        self,
        findings: Set[str],
        location_context: Optional[Dict[str, Any]] = None,
        structured_finding: Optional[Any] = None,
    ) -> tuple[bool, Optional[str]]:
        """
        Determine if probable/confident UIP diagnosis is appropriate.

        Args:
            findings: Set of confirmed imaging features
            location_context: Location distribution info (laterality, lobe, etc)
            structured_finding: StructuredFinding object with location info

        Returns:
            (allow_uip: bool, explanation: Optional[str])
            - allow_uip=True: UIP diagnosis is clinically appropriate
            - allow_uip=False + explanation: UIP is blocked with clinical reason
        """
        if not self._has_honeycombing(findings):
            return True, None  # No honeycombing, different gate

        # ABSOLUTE UIP PRESERVATION RULE: Protect classic/typical UIP patterns
        # If all gold standard UIP features present, NEVER block UIP regardless of other factors
        if self._is_classic_uip(findings, location_context, structured_finding):
            return True, "Classic UIP pattern preserved"

        # Check for UIP-blocking conditions
        blocking_reason = self._check_blocking_conditions(
            findings, location_context, structured_finding
        )
        if blocking_reason:
            return False, blocking_reason

        # Check for UIP-enabling conditions
        if not self._check_enabling_conditions(findings, location_context):
            return False, "Отсутствуют типичные для UIP распределение и сопутствующие признаки."

        return True, None

    def _has_honeycombing(self, findings: Set[str]) -> bool:
        """Check if honeycombing is present."""
        return "honeycombing" in findings

    def _is_classic_uip(
        self,
        findings: Set[str],
        location_context: Optional[Dict[str, Any]],
        structured_finding: Optional[Any],
    ) -> bool:
        """
        Check if this is a CLASSIC/TYPICAL UIP pattern that must be preserved.

        Gold standard UIP requires ALL of:
        1. honeycombing - present
        2. traction_bronchiectasis - present
        3. reticulation - present
        4. architectural_distortion - present
        5. bilateral distribution - TRUE
        6. basal/lower lobe predominance - TRUE
        7. subpleural distribution - TRUE

        Returns: True only if ALL criteria met (never block this UIP)
        """
        # Core histopathological features must all be present
        # NOTE: architectural_distortion is OPTIONAL - it must be explicitly confirmed by user
        required_findings = {
            "honeycombing",
            "traction_bronchiectasis",
            "reticulation",
        }
        if not required_findings.issubset(findings):
            return False  # Missing core UIP features

        # Distribution must be classic UIP (bilateral, basal/lower, subpleural)
        is_bilateral = self._is_bilateral(location_context, structured_finding)
        is_basal_lower = self._is_basal_lower_predominance(location_context, structured_finding)
        is_subpleural = self._is_subpleural(location_context, findings)

        # All distribution criteria must be met
        return is_bilateral and is_basal_lower and is_subpleural

    def _is_bilateral(
        self, location_context: Optional[Dict[str, Any]], structured_finding: Optional[Any]
    ) -> bool:
        """Check if distribution is bilateral (not unilateral)."""
        if not location_context:
            location_context = self._extract_location_from_finding(structured_finding)

        if not location_context:
            return False

        laterality = (location_context.get("laterality") or "").lower()
        symmetry = (location_context.get("symmetry") or "").lower()

        # Bilateral is TRUE if: laterality='bilateral' OR symmetry='symmetric'
        return laterality == "bilateral" or symmetry == "symmetric"

    def _is_basal_lower_predominance(
        self, location_context: Optional[Dict[str, Any]], structured_finding: Optional[Any]
    ) -> bool:
        """Check if lobe distribution is basal/lower (not upper)."""
        if not location_context:
            location_context = self._extract_location_from_finding(structured_finding)

        if not location_context:
            return False

        cranio_caudal = (location_context.get("cranio_caudal") or "").lower()

        # Lower/basal is TRUE if: cranio_caudal IN ['lower', 'basal', 'diffuse']
        # Upper would be FALSE
        return cranio_caudal in ["lower", "basal", "diffuse"]

    def _is_subpleural(
        self,
        location_context: Optional[Dict[str, Any]],
        findings: Set[str],
    ) -> bool:
        """Check if distribution is subpleural."""
        if not location_context:
            return False

        axial_dist = (location_context.get("axial_distribution") or "").lower()

        # Subpleural is TRUE if: axial_distribution IN ['subpleural', 'peripheral']
        return axial_dist in ["subpleural", "peripheral"]

    def _extract_location_from_finding(self, structured_finding: Optional[Any]) -> Optional[Dict[str, Any]]:
        """Extract location_context from structured_finding object."""
        if not structured_finding:
            return None

        location_context = getattr(structured_finding, "location_context", None)
        if location_context:
            if hasattr(location_context, "__dict__"):
                return location_context.__dict__
            elif isinstance(location_context, dict):
                return location_context

        return None

    def _check_blocking_conditions(
        self,
        findings: Set[str],
        location_context: Optional[Dict[str, Any]],
        structured_finding: Optional[Any],
    ) -> Optional[str]:
        """
        Check conditions that absolutely block UIP diagnosis.

        Returns: Explanation string if blocking, None if not blocked
        """
        # CRITICAL: Check findings FIRST - if findings include distribution markers, skip location_context checks
        # Findings have higher priority than location_context from single structured finding
        has_distribution_findings = (
            "basal_predominance" in findings or
            "subpleural_distribution" in findings or
            "bilateral_distribution" in findings or
            "diffuse_process" in findings
        )

        # Only block for unilateral/focal if there are NO distribution findings to override it
        if not has_distribution_findings:
            if self._is_unilateral_or_focal(location_context, structured_finding):
                return "Унилатеральное или очаговое распределение не соответствует типичному UIP-паттерну."

        # Block if upper lobe predominance (but only if NO basal/distribution findings override)
        if "basal_predominance" in findings or "lower_lobe" in findings or "diffuse_process" in findings:
            # Findings explicitly describe appropriate UIP distribution - do not block
            pass
        else:
            # No distribution findings to override - check location_context
            if self._is_upper_lobe_predominant(location_context, structured_finding, findings):
                return "Верхнедолевое преобладание изменений является нетипичным для UIP-паттерна."

        # Block if peribronchovascular-only (no subpleural)
        # But NOT if findings explicitly include subpleural_distribution
        if "subpleural_distribution" not in findings:
            if self._is_peribronchovascular_only(findings):
                return "Перибронхиальное распределение без субплевральных изменений не типично для UIP."

        # Block if air trapping present (suggests HP)
        if "air_trapping" in findings:
            return "Признаки воздушной ловушки предполагают гиперчувствительный пневмонит вместо UIP."

        # Block if mosaic attenuation present (suggests HP)
        if "mosaic_attenuation" in findings:
            return "Мозаичная плотность предполагает гиперчувствительный пневмонит вместо UIP."

        return None

    def _check_enabling_conditions(
        self,
        findings: Set[str],
        location_context: Optional[Dict[str, Any]],
    ) -> bool:
        """
        Check conditions required for UIP diagnosis.

        Returns: True if UIP-enabling conditions are met
        """
        # Must have traction bronchiectasis or reticulation
        has_fibrotic_features = (
            "traction_bronchiectasis" in findings or "reticulation" in findings
        )
        if not has_fibrotic_features:
            return False

        # When location_context is None, be lenient - if we have honeycombing + fibrotic markers,
        # allow UIP even without explicit distribution findings
        if not location_context:
            # No location data provided - pathognomonic findings alone are sufficient
            return True

        # When location_context IS provided, require explicit UIP-appropriate distribution
        has_appropriate_distribution = (
            "basal_predominance" in findings
            or "lower_lobe" in findings
            or "bilateral_distribution" in findings
            or "bilateral_symmetric" in findings
        )

        return has_appropriate_distribution

    def _is_unilateral_or_focal(
        self,
        location_context: Optional[Dict[str, Any]],
        structured_finding: Optional[Any],
    ) -> bool:
        """Check if finding is unilateral or focal.

        LocationContext fields:
        - laterality: "right", "left", or "bilateral"
        - extent: "focal", "multifocal", or "diffuse"
        - symmetry: "symmetric", "asymmetric", or "unilateral"
        """
        if location_context:
            laterality = location_context.get("laterality") or ""
            extent = location_context.get("extent") or ""
            symmetry = location_context.get("symmetry") or ""

            # Unilateral/focal if:
            # - laterality is "left" or "right" (single side)
            # - or extent is "focal"
            if laterality.lower() in ["left", "right"]:
                return True
            if extent.lower() == "focal":
                return True
            if symmetry.lower() == "unilateral":
                return True

        if structured_finding:
            location = getattr(structured_finding, "location", "") or ""
            # Check if location is a single zone (not bilateral)
            if location:
                single_zones = ["left-upper", "left-lower", "right-upper", "right-lower", "right-middle"]
                if any(zone in location.lower() for zone in single_zones):
                    return True

        return False

    def _is_upper_lobe_predominant(
        self,
        location_context: Optional[Dict[str, Any]],
        structured_finding: Optional[Any],
        findings: Set[str],
    ) -> bool:
        """Check if upper lobe is predominant.

        LocationContext field: cranio_caudal = "upper", "middle", "lower", or "diffuse"
        """
        # Check location context
        if location_context:
            cranio_caudal = location_context.get("cranio_caudal") or ""
            # Upper lobe is detected when cranio_caudal is "upper"
            if cranio_caudal.lower() == "upper":
                return True

        # Check structured finding location
        if structured_finding:
            location = getattr(structured_finding, "location", "") or ""
            if location:
                upper_zones = ["left-upper", "right-upper"]
                if any(zone in location.lower() for zone in upper_zones):
                    return True

        # Check findings set
        if "upper_lobe" in findings or "upper_mid_predominance" in findings:
            return True

        return False

    def _is_peribronchovascular_only(self, findings: Set[str]) -> bool:
        """Check if distribution is peribronchovascular without subpleural."""
        has_peribronchovascular = "peribronchovascular" in findings
        has_subpleural = "subpleural_distribution" in findings

        return has_peribronchovascular and not has_subpleural


# Singleton instance for use throughout the system
uip_safety_gate = UIPDistributionSafetyGate()
