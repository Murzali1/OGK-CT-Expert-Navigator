"""
Location Evidence Adapter - Converts location context to clinical evidence

Bridges the architectural gap between LocationEngine and DiagnosticEngine.

Location context (focal, unilateral, asymmetric, etc.) generates derived evidence
findings that influence diagnostic evidence scoring.

Problem: focal + unilateral ground glass still triggered diffuse ILD workflow
Solution: Convert location attributes to evidence findings that suppress inappropriate diagnoses
"""

from typing import Set, Optional, Dict
from dataclasses import dataclass


@dataclass
class LocationContext:
    """Location context from location_context.py"""
    laterality: Optional[str] = None      # bilateral, unilateral
    cranio_caudal: Optional[str] = None   # upper, lower, diffuse
    axial_distribution: Optional[str] = None  # subpleural, central, peribronchovascular
    extent: Optional[str] = None          # focal, patchy, diffuse
    symmetry: Optional[str] = None        # symmetric, asymmetric


class LocationEvidenceAdapter:
    """
    Converts location context into derived evidence findings.

    These findings are clinical evidence that location provides, and they
    suppress or boost diagnoses based on whether they fit the location pattern.

    Example:
    location: focal + unilateral + asymmetric
    derived: {focal_process, unilateral_process, asymmetric_process}
    effect: UIP -15, NSIP -12 (don't match localized pattern)
    """

    def __init__(self):
        """Initialize adapter with location-to-finding mappings."""
        pass

    def convert_to_evidence_findings(
        self,
        location_context: Optional[Dict] = None
    ) -> Set[str]:
        """
        Convert location context to derived evidence findings.

        Args:
            location_context: Dict with keys:
                - laterality: "bilateral", "unilateral"
                - cranio_caudal: "upper", "lower", "diffuse"
                - axial_distribution: "subpleural", "central", "peribronchovascular"
                - extent: "focal", "patchy", "diffuse"
                - symmetry: "symmetric", "asymmetric"

        Returns:
            Set of derived findings like {"focal_process", "unilateral_process", ...}
        """
        if not location_context:
            return set()

        derived_findings = set()

        # ========== EXTENT =========
        # Focal → localized disease (suppress diffuse ILD)
        if location_context.get("extent") == "focal":
            derived_findings.add("focal_process")
        # Patchy → localized/multifocal
        elif location_context.get("extent") == "patchy":
            derived_findings.add("patchy_process")
        # Diffuse → widespread (support diffuse ILD)
        elif location_context.get("extent") == "diffuse":
            derived_findings.add("diffuse_process")

        # ========== LATERALITY =========
        # Unilateral → localized to one side (suppress bilateral-requiring diagnoses)
        if location_context.get("laterality") == "unilateral":
            derived_findings.add("unilateral_process")
        # Bilateral → affects both sides (support diffuse ILD)
        elif location_context.get("laterality") == "bilateral":
            derived_findings.add("bilateral_process")

        # ========== SYMMETRY =========
        # Symmetric → matching both sides (support diagnoses requiring symmetry)
        if location_context.get("symmetry") == "symmetric":
            derived_findings.add("symmetric_distribution")
        # Asymmetric → one side differs (suppress symmetric-requiring diagnoses)
        elif location_context.get("symmetry") == "asymmetric":
            derived_findings.add("asymmetric_distribution")

        # ========== CRANIO-CAUDAL =========
        # Upper → prefer upper lobe involvement
        if location_context.get("cranio_caudal") == "upper":
            derived_findings.add("upper_predominance")
        # Lower → basal predominance (support UIP, NSIP patterns)
        elif location_context.get("cranio_caudal") == "lower":
            derived_findings.add("basal_predominance")
        # Diffuse → uniform distribution
        elif location_context.get("cranio_caudal") == "diffuse":
            derived_findings.add("diffuse_distribution")

        # ========== AXIAL DISTRIBUTION =========
        # Subpleural → peripheral distribution (support UIP, NSIP)
        if location_context.get("axial_distribution") == "subpleural":
            derived_findings.add("subpleural_distribution")
        # Central → perihilar (suggest central/bronchial disease)
        elif location_context.get("axial_distribution") == "central":
            derived_findings.add("central_distribution")
        # Peribronchovascular → around airways (suggest HP, bronchiolitis)
        elif location_context.get("axial_distribution") == "peribronchovascular":
            derived_findings.add("peribronchovascular_distribution")
        # Centrilobular → around terminal bronchioles
        elif location_context.get("axial_distribution") == "centrilobular":
            derived_findings.add("centrilobular_distribution")

        return derived_findings

    def get_suppression_weights(self) -> Dict[str, Dict[str, int]]:
        """
        Get suppression weights for location-derived findings.

        These weights SUPPRESS (negative) or BOOST (positive) diagnoses
        based on whether they fit the location pattern.

        Returns:
            Dict mapping finding_id → {diagnosis: weight_change}
        """
        return {
            # ===== FOCAL PROCESS (suppress diffuse ILD) =====
            "focal_process": {
                "probable_uip": -15,        # UIP needs diffuse basal
                "fibrotic_nsip": -12,       # NSIP needs symmetric diffuse
                "fibrotic_hp": -10,         # HP needs diffuse distribution
                "localized_fibrotic_scar_pattern": +5,  # Focal supports scar
                "organizing_pneumonia": 0,   # OP can be focal
            },

            # ===== PATCHY PROCESS (multifocal, suppress symmetric diagnoses) =====
            "patchy_process": {
                "probable_uip": -8,
                "fibrotic_nsip": -10,
                "fibrotic_hp": +3,          # HP often patchy
                "localized_fibrotic_scar_pattern": +3,
            },

            # ===== DIFFUSE PROCESS (support diffuse ILD) =====
            "diffuse_process": {
                "probable_uip": +8,
                "fibrotic_nsip": +8,
                "fibrotic_hp": +5,
                "localized_fibrotic_scar_pattern": -8,
            },

            # ===== UNILATERAL PROCESS (suppress bilateral-requiring) =====
            "unilateral_process": {
                "probable_uip": -10,        # UIP typically bilateral
                "fibrotic_nsip": -8,        # NSIP typically bilateral
                "fibrotic_hp": -8,          # HP typically bilateral
                "localized_fibrotic_scar_pattern": +8,  # Scar can be unilateral
            },

            # ===== BILATERAL PROCESS (support diffuse ILD) =====
            "bilateral_process": {
                "probable_uip": +8,
                "fibrotic_nsip": +8,
                "fibrotic_hp": +5,
                "localized_fibrotic_scar_pattern": -8,
            },

            # ===== SYMMETRIC DISTRIBUTION (support symmetric-requiring) =====
            "symmetric_distribution": {
                "probable_uip": +5,         # UIP typically symmetric
                "fibrotic_nsip": +8,        # NSIP requires symmetric
                "fibrotic_hp": +3,
                "localized_fibrotic_scar_pattern": -5,
            },

            # ===== ASYMMETRIC DISTRIBUTION (suppress symmetric) =====
            "asymmetric_distribution": {
                "probable_uip": -8,         # UIP should be symmetric
                "fibrotic_nsip": -12,       # NSIP should be symmetric
                "fibrotic_hp": -3,
                "localized_fibrotic_scar_pattern": +8,  # Scars often asymmetric
            },

            # ===== UPPER PREDOMINANCE =====
            "upper_predominance": {
                "probable_uip": -10,        # UIP is basal-predominant
                "fibrotic_nsip": -8,        # NSIP is basal-predominant
                "fibrotic_hp": +5,          # HP can be upper-predominant
                "localized_fibrotic_scar_pattern": +3,
            },

            # ===== BASAL PREDOMINANCE (support UIP, NSIP) =====
            "basal_predominance": {
                "probable_uip": +10,        # Classic UIP distribution
                "fibrotic_nsip": +10,       # NSIP basal-predominant
                "fibrotic_hp": -5,          # HP upper/mid-predominant
                "localized_fibrotic_scar_pattern": -3,
            },

            # ===== DIFFUSE DISTRIBUTION =====
            "diffuse_distribution": {
                "probable_uip": +5,
                "fibrotic_nsip": +8,
                "fibrotic_hp": +3,
                "localized_fibrotic_scar_pattern": -8,
            },

            # ===== SUBPLEURAL DISTRIBUTION (support UIP, NSIP) =====
            "subpleural_distribution": {
                "probable_uip": +8,         # UIP is subpleural-predominant
                "fibrotic_nsip": +10,       # NSIP is subpleural-predominant
                "fibrotic_hp": -5,          # HP is centrilobular
                "localized_fibrotic_scar_pattern": +3,
            },

            # ===== CENTRAL DISTRIBUTION =====
            "central_distribution": {
                "probable_uip": -5,
                "fibrotic_nsip": -8,
                "fibrotic_hp": +3,
                "organizing_pneumonia": +5,  # OP can be peribronchial
            },

            # ===== PERIBRONCHOVASCULAR DISTRIBUTION =====
            "peribronchovascular_distribution": {
                "probable_uip": -5,
                "fibrotic_nsip": -3,
                "fibrotic_hp": +8,          # HP is peribronchovascular
                "organizing_pneumonia": +8,  # OP is peribronchial
            },

            # ===== CENTRILOBULAR DISTRIBUTION =====
            "centrilobular_distribution": {
                "probable_uip": -8,
                "fibrotic_nsip": -5,
                "fibrotic_hp": +10,         # HP is centrilobular-prominent
                "respiratory_bronchiolitis": +8,
            },
        }

    def apply_location_evidence(
        self,
        base_scores: Dict[str, float],
        location_context: Optional[Dict] = None
    ) -> Dict[str, float]:
        """
        Apply location-based evidence adjustments to diagnosis scores.

        Args:
            base_scores: Original scores from evidence engine
            location_context: Location context dict

        Returns:
            Adjusted scores with location evidence applied
        """
        if not location_context:
            return base_scores

        adjusted_scores = base_scores.copy()
        derived_findings = self.convert_to_evidence_findings(location_context)
        suppression_weights = self.get_suppression_weights()

        # Apply suppression/boost weights for each derived finding
        for finding in derived_findings:
            if finding in suppression_weights:
                for diagnosis, weight_change in suppression_weights[finding].items():
                    if diagnosis in adjusted_scores:
                        adjusted_scores[diagnosis] += weight_change

        return adjusted_scores
