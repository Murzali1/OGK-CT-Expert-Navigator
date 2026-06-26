"""
Clinical Description Builder - Formats findings into professional radiological descriptions

Converts structured finding data into natural, fluent clinical prose that reads like
a professional radiologist's CT report findings section.
"""

from typing import Dict, List, Optional, Set
from .clinical_language_map import (
    get_clinical_description,
    format_feature_list,
    build_clinical_description_with_location,
)


class ClinicalDescriptionBuilder:
    """Builds radiological descriptions from findings and location context."""

    def __init__(self):
        """Initialize builder."""
        self.findings = set()
        self.location_context = {}
        self.syndromes = []

    def build_description(
        self,
        findings: Set[str],
        location_context: Optional[Dict] = None,
        syndromes: Optional[List[str]] = None,
    ) -> str:
        """Build comprehensive clinical description from findings.

        Args:
            findings: Set of confirmed finding IDs
            location_context: Dict with location information
            syndromes: List of detected syndromes

        Returns:
            Professional clinical description in Russian

        Example:
            findings = {
                "honeycombing",
                "traction_bronchiectasis",
                "basal_predominance",
                "subpleural_distribution",
                "bilateral_symmetric",
                "location_distribution_lower",
                "location_laterality_bilateral",
            }
            location_context = {
                "laterality": "bilateral",
                "distribution": "lower",
                "axial_distribution": "subpleural",
            }

            Returns:
            "В обоих лёгких преимущественно в нижних долях в субплевральных
            отделах определяются ретикулярные изменения, тракционные бронхоэктазы
            и участки сотовой перестройки лёгочной ткани с деформацией архитектоники."
        """
        self.findings = findings
        self.location_context = location_context or {}
        self.syndromes = syndromes or []

        # Extract different feature categories
        core_features = self._extract_core_features()
        supporting_features = self._extract_supporting_features()
        negative_findings = self._extract_negative_findings()

        # Build description sections
        description = ""

        # Location + Core Features
        if self.location_context or core_features:
            description += self._build_location_and_pattern_section(
                core_features, supporting_features
            )

        # Additional characteristics if relevant
        if supporting_features and len(supporting_features) > 0:
            additional = self._build_additional_characteristics_section(
                supporting_features
            )
            if additional:
                description += " " + additional

        # Note important negative findings
        if negative_findings and len(negative_findings) > 0:
            negative_section = self._build_negative_findings_section(negative_findings)
            if negative_section:
                description += " " + negative_section

        return description.strip()

    def _extract_core_features(self) -> List[str]:
        """Extract core pattern-defining features."""
        core = [
            "honeycombing",
            "traction_bronchiectasis",
            "air_trapping",
            "mosaic_attenuation",
            "ground_glass_predominance",
            "reticulation",
            "consolidation",
            "centrilobular_nodules",
        ]
        return [f for f in core if f in self.findings]

    def _extract_supporting_features(self) -> List[str]:
        """Extract supporting/characteristic features.

        CRITICAL: Only include features that were explicitly selected.
        Do NOT auto-generate architectural_distortion - it must be explicitly confirmed.
        """
        supporting = [
            # REMOVED: architectural_distortion — MUST be explicitly selected, never auto-derived
            "basal_predominance",
            "upper_mid_predominance",
            "subpleural_distribution",
            "subpleural_sparing",
            "bilateral_symmetric",
            "symmetric_distribution",
            "pleural_thickening",
            "unilateral",
            "upper_lobe",
            "scar_like_opacity",
            "lobar_segmental",
            "peribronchovascular",
            "centrilobular_distribution",
            "focal_distribution",
        ]
        base_features = [f for f in supporting if f in self.findings]

        # EXPLICIT ARCHITECTURAL_DISTORTION: Only include if explicitly in findings
        # Never auto-generate this finding - physician must confirm it
        if "architectural_distortion" in self.findings:
            base_features.append("architectural_distortion")

        return base_features

    def _extract_negative_findings(self) -> List[str]:
        """Extract important negative findings (what's NOT present)."""
        # Only include negative findings that are clinically relevant
        relevant_negative = {
            "no_honeycombing": ["fibrotic_hp", "fibrotic_nsip"],
            "no_air_trapping": ["probable_uip", "fibrotic_nsip"],
            "no_centrilobular_nodules": ["probable_uip", "fibrotic_nsip"],
            "no_consolidation": ["probable_uip", "fibrotic_hp"],
            "no_ground_glass": ["fibrotic_nsip", "fibrotic_hp"],
            "no_pleural_effusion": [],  # Usually relevant
        }

        negative = []
        for neg_finding, _ in relevant_negative.items():
            if neg_finding in self.findings:
                negative.append(neg_finding)

        return negative

    def _build_location_and_pattern_section(
        self, core_features: List[str], supporting_features: List[str]
    ) -> str:
        """Build location and main pattern description.

        Example output:
        "В обоих лёгких преимущественно в нижних долях в субплевральных отделах
        определяются ретикулярные изменения, тракционные бронхоэктазы и участки
        сотовой перестройки лёгочной ткани."
        """
        location_parts = []

        # Laterality
        if "location_laterality_bilateral" in self.findings or self.location_context.get(
            "laterality"
        ) == "bilateral":
            location_parts.append("в обоих лёгких")
        elif "location_laterality_unilateral" in self.findings or self.location_context.get(
            "laterality"
        ) == "unilateral":
            location_parts.append("в одном из лёгких")

        # Craniocaudal distribution
        if "location_distribution_lower" in self.findings or self.location_context.get(
            "distribution"
        ) == "lower":
            location_parts.append("преимущественно в нижних долях")
        elif "location_distribution_upper" in self.findings or self.location_context.get(
            "distribution"
        ) == "upper":
            location_parts.append("преимущественно в верхних долях")
        elif (
            "location_distribution_upper_mid" in self.findings
            or self.location_context.get("distribution") == "upper_mid"
        ):
            location_parts.append("в верхних и средних отделах")

        # Axial distribution (subpleural vs centrilobular)
        if "location_axial_distribution_subpleural" in self.findings or (
            self.location_context.get("axial_distribution") == "subpleural"
        ):
            location_parts.append("в субплевральных отделах")
        elif "location_axial_distribution_centrilobular" in self.findings or (
            self.location_context.get("axial_distribution") == "centrilobular"
        ):
            location_parts.append("в центрилобулярном распределении")

        # Extent
        if "location_extent_diffuse" in self.findings:
            location_parts.append("с диффузным распределением")
        elif "location_extent_patchy" in self.findings:
            location_parts.append("с очаговым распределением")

        # Symmetry
        if (
            "location_symmetry_yes" in self.findings
            or self.location_context.get("symmetry") == "symmetric"
        ):
            location_parts.append("с двусторонней симметричностью")

        location_clause = ", ".join(location_parts)

        # Combine core and supporting features for description
        all_features = core_features + supporting_features
        feature_descriptions = format_feature_list(all_features, as_text=True)

        if location_clause and feature_descriptions:
            return f"{location_clause} определяются {feature_descriptions}."
        elif feature_descriptions:
            return f"Определяются {feature_descriptions}."
        elif location_clause:
            return f"{location_clause} видны патологические изменения."
        else:
            return "Выявлены интерстициальные изменения лёгочной ткани."

    def _build_additional_characteristics_section(
        self, supporting_features: List[str]
    ) -> str:
        """Build section describing additional characteristics.

        Example output:
        "Отмечается субплевральное распределение процесса с деформацией архитектоники
        лёгочной ткани."
        """
        if not supporting_features:
            return ""

        descriptions = [get_clinical_description(f) for f in supporting_features]
        if len(descriptions) == 1:
            return f"Отмечается {descriptions[0]}."
        else:
            features_text = format_feature_list(supporting_features, as_text=True)
            return f"Отмечается {features_text}."

    def _build_negative_findings_section(
        self, negative_findings: List[str]
    ) -> str:
        """Build section describing important negative findings.

        Example output:
        "Отсутствуют признаки сотовой перестройки и воздушной ловушки."
        """
        if not negative_findings:
            return ""

        descriptions = [get_clinical_description(f) for f in negative_findings]
        if len(descriptions) == 1:
            return f"{descriptions[0]}."
        else:
            features_text = format_feature_list(negative_findings, as_text=True)
            return f"{features_text}."

    def build_for_syndrome(
        self, syndrome: str, findings: Set[str], location_context: Optional[Dict] = None
    ) -> str:
        """Build description optimized for detected syndrome.

        Args:
            syndrome: Syndrome name (e.g., "probable_uip")
            findings: Set of finding IDs
            location_context: Location information

        Returns:
            Syndrome-specific clinical description
        """
        # Reorder findings to emphasize syndrome-relevant features
        syndrome_priorities = {
            "probable_uip": [
                "honeycombing",
                "traction_bronchiectasis",
                "basal_predominance",
                "subpleural_distribution",
            ],
            "fibrotic_hp": [
                "air_trapping",
                "mosaic_attenuation",
                "centrilobular_nodules",
                "upper_mid_predominance",
            ],
            "fibrotic_nsip": [
                "ground_glass_predominance",
                "reticulation",
                "subpleural_sparing",
                "symmetric_distribution",
            ],
            "organizing_pneumonia": [
                "consolidation",
                "lobar_segmental",
                "peribronchovascular",
            ],
            "localized_fibrotic_scar_pattern": [
                "unilateral",
                "upper_lobe",
                "scar_like_opacity",
                "focal_distribution",
            ],
        }

        # Reorder findings based on syndrome
        priority_order = syndrome_priorities.get(syndrome, [])
        prioritized_findings = [f for f in priority_order if f in findings]
        other_findings = [f for f in findings if f not in prioritized_findings]

        # Rebuild with priority order
        self.findings = set(prioritized_findings + other_findings)
        return self.build_description(self.findings, location_context)
