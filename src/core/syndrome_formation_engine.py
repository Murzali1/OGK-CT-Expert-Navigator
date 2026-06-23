"""
Syndrome Formation Engine - Intermediate Clinical Reasoning Layer

Translates findings + location into active clinical syndromes that constrain:
1. Differential diagnosis reasoning
2. Allowed questions

Implements clinical axiom: finding → syndrome → diagnosis (not direct finding → diagnosis)
"""

from dataclasses import dataclass
from typing import List, Set, Dict, Optional, Tuple
from .location_context import LocationContext


@dataclass
class SyndromeProfile:
    """Clinical syndrome definition with detection criteria and constraints."""

    name: str
    description: str

    # Detection criteria
    required_findings: Set[str]  # All must be present
    supporting_findings: Set[str]  # ≥1 should be present
    location_features: Dict[str, any]  # Location requirements (e.g., {"extent": "focal"})

    # Diagnostic associations
    primary_diagnoses: List[str]  # Expected diagnoses for this syndrome
    secondary_diagnoses: List[str]  # Less common diagnoses

    # Question constraints
    allowed_question_domains: Set[str]  # Questions allowed in this syndrome
    suppressed_question_domains: Set[str]  # Questions forbidden in this syndrome
    suppressed_features: Set[str]  # Specific features forbidden


@dataclass
class SyndromeDetectionResult:
    """Result of syndrome detection algorithm."""

    primary_syndrome: Optional[str]
    secondary_syndromes: List[str]
    confidence: float
    allowed_question_domains: Set[str]
    suppressed_question_domains: Set[str]
    suppressed_features: Set[str]
    reasoning: str


class SyndromeFormationEngine:
    """Detects active clinical syndromes from findings and location context."""

    def __init__(self):
        """Initialize syndrome profiles."""
        self.syndromes = self._initialize_syndromes()

    def _initialize_syndromes(self) -> Dict[str, SyndromeProfile]:
        """Define syndrome detection profiles."""

        return {
            # ==================== LOCALIZED INFLAMMATORY SYNDROME ====================
            "localized_inflammatory_syndrome": SyndromeProfile(
                name="localized_inflammatory_syndrome",
                description="Focal, asymmetric inflammatory/consolidative process",
                required_findings={"ground_glass_predominance", "consolidation"},
                supporting_findings={"air_bronchogram", "halo", "reverse_halo"},
                location_features={"extent": "focal", "symmetry": "asymmetric"},
                primary_diagnoses=[
                    "organizing_pneumonia",
                    "acute_infection",
                    "necrotizing_infection",
                ],
                secondary_diagnoses=[
                    "pulmonary_infarction",
                    "alveolar_hemorrhage",
                    "aspiration_pneumonia",
                ],
                allowed_question_domains={
                    "cavity",
                    "air_bronchogram",
                    "halo",
                    "reverse_halo",
                    "necrosis",
                    "pleural_effusion",
                    "distribution",
                    "laterality",
                },
                suppressed_question_domains={
                    "air_trapping",
                    "mosaic_attenuation",
                    "subpleural_sparing",
                    "centrilobular_nodules",
                    "honeycombing",
                    "traction_bronchiectasis",
                },
                suppressed_features={
                    "air_trapping",
                    "mosaic_attenuation",
                    "subpleural_sparing",
                    "honeycombing",
                    "traction_bronchiectasis",
                },
            ),
            # ==================== DIFFUSE FIBROTIC SYNDROME ====================
            "diffuse_fibrotic_syndrome": SyndromeProfile(
                name="diffuse_fibrotic_syndrome",
                description="Widespread fibrotic reticulation with architectural distortion",
                required_findings={"reticulation", "bilateral_symmetric"},
                supporting_findings={
                    "traction_bronchiectasis",
                    "honeycombing",
                    "architectural_distortion",
                },
                location_features={"extent": "diffuse", "symmetry": "symmetric"},
                primary_diagnoses=["probable_uip", "fibrotic_nsip", "fibrotic_hp"],
                secondary_diagnoses=["autoimmune_pulmonary_fibrosis"],
                allowed_question_domains={
                    "subpleural_sparing",
                    "air_trapping",
                    "mosaic_attenuation",
                    "ground_glass_predominance",
                    "distribution",
                    "basal_predominance",
                },
                suppressed_question_domains={
                    "cavity",
                    "halo",
                    "reverse_halo",
                    "necrosis",
                    "air_bronchogram",
                    "consolidation",
                },
                suppressed_features={
                    "cavity",
                    "halo",
                    "necrosis",
                    "air_bronchogram",
                    "focal_process",
                },
            ),
            # ==================== AIRWAY-CENTERED SYNDROME ====================
            "airway_centered_syndrome": SyndromeProfile(
                name="airway_centered_syndrome",
                description="Centrilobular/small-airway centered pattern",
                required_findings={"centrilobular_nodules"},
                supporting_findings={
                    "tree_in_bud",
                    "air_trapping",
                    "bronchial_wall_thickening",
                },
                location_features={"distribution": "centrilobular"},
                primary_diagnoses=["fibrotic_hp", "bronchiolitis", "infection"],
                secondary_diagnoses=["hypersensitivity_pneumonitis"],
                allowed_question_domains={
                    "mosaic",
                    "tree_in_bud",
                    "air_trapping",
                    "centrilobular",
                    "bronchial_wall",
                },
                suppressed_question_domains={
                    "honeycombing",
                    "cavity",
                    "basal_predominance",
                    "consolidation",
                },
                suppressed_features={
                    "honeycombing",
                    "cavity",
                    "basal_predominance",
                    "consolidation",
                },
            ),
            # ==================== ALVEOLAR FILLING SYNDROME ====================
            "alveolar_filling_syndrome": SyndromeProfile(
                name="alveolar_filling_syndrome",
                description="Acute alveolar filling pattern (ground glass + consolidation, DIFFUSE distribution)",
                required_findings={"ground_glass_predominance", "consolidation"},
                supporting_findings={
                    "crazy_paving",
                    "air_bronchogram",
                    "bilateral_symmetric",
                },
                location_features={"extent": "diffuse"},  # Key distinction: diffuse, not focal
                primary_diagnoses=[
                    "infection",
                    "pulmonary_edema",
                    "alveolar_hemorrhage",
                ],
                secondary_diagnoses=["acute_respiratory_distress"],
                allowed_question_domains={
                    "consolidation",
                    "air_bronchogram",
                    "halo",
                    "crazy_paving",
                    "distribution",
                },
                suppressed_question_domains={
                    "honeycombing",
                    "traction_bronchiectasis",
                    "air_trapping",
                },
                suppressed_features={
                    "honeycombing",
                    "traction_bronchiectasis",
                    "advanced_fibrosis",
                },
            ),
            # ==================== MOSAIC SMALL-AIRWAY SYNDROME ====================
            "mosaic_small_airway_syndrome": SyndromeProfile(
                name="mosaic_small_airway_syndrome",
                description="Air trapping with mosaic perfusion pattern",
                required_findings={"air_trapping", "mosaic_attenuation"},
                supporting_findings={"tree_in_bud", "bronchial_wall_thickening"},
                location_features={"distribution": "lobular"},
                primary_diagnoses=["fibrotic_hp", "bronchiolitis"],
                secondary_diagnoses=["small_airway_disease"],
                allowed_question_domains={
                    "air_trapping",
                    "mosaic_attenuation",
                    "tree_in_bud",
                    "centrilobular_nodules",
                    "bronchial_wall",
                },
                suppressed_question_domains={
                    "honeycombing",
                    "cavity",
                    "consolidation",
                    "basal_predominance",
                },
                suppressed_features={
                    "honeycombing",
                    "cavity",
                    "consolidation",
                    "basal_predominance",
                },
            ),
            # ==================== NODULAR PERILYMPHATIC SYNDROME ====================
            "nodular_perilymphatic_syndrome": SyndromeProfile(
                name="nodular_perilymphatic_syndrome",
                description="Perilymphatic nodular distribution (upper predominance)",
                required_findings={"perilymphatic_nodules", "upper_lobe_predominance"},
                supporting_findings={"mediastinal_lymphadenopathy", "hilar_involvement"},
                location_features={"cranio_caudal": "upper", "distribution": "perilymphatic"},
                primary_diagnoses=["sarcoidosis", "silicosis"],
                secondary_diagnoses=["talcosis", "coal_worker_pneumoconiosis"],
                allowed_question_domains={
                    "nodule_size",
                    "mediastinal_lymph",
                    "upper_lobe",
                    "perilymphatic",
                },
                suppressed_question_domains={
                    "consolidation",
                    "cavity",
                    "traction_bronchiectasis",
                },
                suppressed_features={
                    "consolidation",
                    "traction_bronchiectasis",
                    "basal_predominance",
                },
            ),
        }

    def determine_syndrome(
        self,
        findings: Set[str],
        location_state: Optional["LocationState"] = None,
    ) -> SyndromeDetectionResult:
        """
        Determine active clinical syndrome(s) from findings and location.

        Args:
            findings: Set of detected findings
            location_state: Optional location context

        Returns:
            SyndromeDetectionResult with primary syndrome, alternatives, and constraints
        """
        findings_set = set(findings) if findings else set()
        location_dict = (
            location_state.location_context.__dict__
            if location_state and location_state.location_context
            else {}
        )

        # Score each syndrome
        syndrome_scores: Dict[str, Tuple[float, str]] = {}
        for syndrome_name, profile in self.syndromes.items():
            score, reasoning = self._score_syndrome(findings_set, location_dict, profile)
            syndrome_scores[syndrome_name] = (score, reasoning)

        # Sort by score
        sorted_syndromes = sorted(
            syndrome_scores.items(), key=lambda x: x[1][0], reverse=True
        )

        # Extract top syndrome and alternatives
        if sorted_syndromes and sorted_syndromes[0][1][0] > 0:
            primary_syndrome = sorted_syndromes[0][0]
            primary_score = sorted_syndromes[0][1][0]
            primary_reasoning = sorted_syndromes[0][1][1]
        else:
            primary_syndrome = None
            primary_score = 0.0
            primary_reasoning = "No syndrome detected"

        secondary_syndromes = [
            name for name, (score, _) in sorted_syndromes[1:] if score > 0
        ]

        # Aggregate constraints
        if primary_syndrome:
            primary_profile = self.syndromes[primary_syndrome]
            allowed_domains = primary_profile.allowed_question_domains
            suppressed_domains = primary_profile.suppressed_question_domains
            suppressed_features = primary_profile.suppressed_features
        else:
            allowed_domains = set()
            suppressed_domains = set()
            suppressed_features = set()

        return SyndromeDetectionResult(
            primary_syndrome=primary_syndrome,
            secondary_syndromes=secondary_syndromes,
            confidence=primary_score,
            allowed_question_domains=allowed_domains,
            suppressed_question_domains=suppressed_domains,
            suppressed_features=suppressed_features,
            reasoning=primary_reasoning,
        )

    def _score_syndrome(
        self, findings: Set[str], location: Dict, profile: SyndromeProfile
    ) -> Tuple[float, str]:
        """
        Score how well findings match a syndrome.

        Returns:
            (score, reasoning) where score = 0-1.0
        """
        # Required findings must all be present
        if not profile.required_findings.issubset(findings):
            missing = profile.required_findings - findings
            return (
                0.0,
                f"Missing required findings: {missing}",
            )

        # Score based on supporting findings
        score = 0.7  # Base score for meeting required findings
        supporting_count = len(profile.supporting_findings & findings)
        if profile.supporting_findings:
            supporting_bonus = (
                supporting_count / len(profile.supporting_findings)
            ) * 0.25
            score += supporting_bonus

        # Score based on location match
        location_match_score = self._score_location_match(location, profile.location_features)
        score += location_match_score * 0.05

        # Cap at 1.0
        score = min(score, 1.0)

        reasoning = f"Syndrome {profile.name}: score={score:.2f} (required met, {supporting_count}/{len(profile.supporting_findings)} supporting)"

        return (score, reasoning)

    def _score_location_match(self, location: Dict, requirements: Dict) -> float:
        """Score how well location matches syndrome requirements."""
        if not requirements:
            return 1.0  # No location requirements

        matches = 0
        total = len(requirements)

        for key, required_value in requirements.items():
            if location.get(key) == required_value:
                matches += 1

        return matches / total if total > 0 else 1.0
