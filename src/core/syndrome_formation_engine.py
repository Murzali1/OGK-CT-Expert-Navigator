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
            # ==================== FOCAL SYNDROMES (checked FIRST) ====================
            # 1. HALO SIGN SYNDROME (pathognomonic for fungal)
            "halo_sign_syndrome": SyndromeProfile(
                name="halo_sign_syndrome",
                description="Halo sign with nodule - pathognomonic for invasive fungal infection",
                required_findings={"halo_sign", "nodule"},
                supporting_findings={"ground_glass_predominance", "immunocompromised"},
                location_features={"extent": "focal"},
                primary_diagnoses=[
                    "invasive_aspergillosis",
                    "invasive_fungal_infection",
                    "acute_infection",
                ],
                secondary_diagnoses=[
                    "fungal_pneumonia",
                    "opportunistic_infection",
                ],
                allowed_question_domains={
                    "nodule",
                    "halo_sign",
                    "immunocompromised",
                    "fungal_risk_factors",
                    "antifungal_therapy",
                    "ground_glass",
                    "consolidation",
                },
                suppressed_question_domains={
                    "reticulation",
                    "honeycombing",
                    "traction_bronchiectasis",
                    "air_trapping",
                    "mosaic_attenuation",
                    "subpleural_sparing",
                    "tree_in_bud",
                    "centrilobular_nodules",
                },
                suppressed_features={
                    "reticulation",
                    "honeycombing",
                    "traction_bronchiectasis",
                    "air_trapping",
                    "mosaic_attenuation",
                    "subpleural_sparing",
                    "tree_in_bud",
                    "centrilobular_nodules",
                },
            ),
            # 2. CAVITARY SYNDROME (cavity present)
            "cavitary_syndrome": SyndromeProfile(
                name="cavitary_syndrome",
                description="Focal cavitary lesion - infectious or necrotizing process",
                required_findings={"cavity"},
                supporting_findings={"consolidation", "air_fluid_level", "wall_thickness"},
                location_features={"extent": "focal"},
                primary_diagnoses=[
                    "tuberculosis",
                    "fungal_infection",
                    "lung_abscess",
                    "necrotizing_infection",
                ],
                secondary_diagnoses=[
                    "necrotic_malignancy",
                    "aspiration_pneumonia",
                ],
                allowed_question_domains={
                    "cavity",
                    "wall_thickness",
                    "air_fluid_level",
                    "consolidation",
                    "pleural_effusion",
                    "pleural_thickening",
                    "tree_in_bud",
                },
                suppressed_question_domains={
                    "reticulation",
                    "honeycombing",
                    "traction_bronchiectasis",
                    "air_trapping",
                    "mosaic_attenuation",
                    "subpleural_sparing",
                    "centrilobular_nodules",
                },
                suppressed_features={
                    "reticulation",
                    "honeycombing",
                    "traction_bronchiectasis",
                    "air_trapping",
                    "mosaic_attenuation",
                    "subpleural_sparing",
                    "centrilobular_nodules",
                },
            ),
            # 3. LOCALIZED NODULAR SYNDROME (nodule without halo or cavity)
            "localized_nodular_syndrome": SyndromeProfile(
                name="localized_nodular_syndrome",
                description="Focal nodule - benign or malignant process",
                required_findings={"nodule"},
                supporting_findings={"spiculation", "mass"},
                location_features={"extent": "focal"},
                primary_diagnoses=[
                    "solitary_pulmonary_nodule",
                    "bronchogenic_carcinoma",
                    "metastasis",
                    "fungal_nodule",
                ],
                secondary_diagnoses=[
                    "granuloma",
                    "hamartoma",
                ],
                allowed_question_domains={
                    "nodule",
                    "nodule_margin",
                    "nodule_size",
                    "nodule_calcification",
                    "spiculation",
                    "mass",
                },
                suppressed_question_domains={
                    "reticulation",
                    "honeycombing",
                    "traction_bronchiectasis",
                    "air_trapping",
                    "mosaic_attenuation",
                    "subpleural_sparing",
                    "tree_in_bud",
                    "centrilobular_nodules",
                    "cavity",
                    "consolidation",
                },
                suppressed_features={
                    "reticulation",
                    "honeycombing",
                    "traction_bronchiectasis",
                    "air_trapping",
                    "mosaic_attenuation",
                    "subpleural_sparing",
                    "tree_in_bud",
                    "centrilobular_nodules",
                    "cavity",
                    "consolidation",
                },
            ),
            # ==================== LOCALIZED INFLAMMATORY SYNDROME ====================
            "localized_inflammatory_syndrome": SyndromeProfile(
                name="localized_inflammatory_syndrome",
                description="Focal, asymmetric inflammatory/consolidative process",
                required_findings={"ground_glass", "consolidation"},  # Match actual finding names
                supporting_findings={"air_bronchogram", "halo_sign", "reverse_halo"},  # Match actual finding names
                location_features={"extent": "focal"},  # Asymmetry optional, focal is key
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

        Algorithm:
        1. Check FOCAL SYNDROMES first (halo, cavity, nodular, focal GGO, inflammatory)
        2. If no focal syndrome matches, check DIFFUSE SYNDROMES
        3. Return first matching syndrome with highest score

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

        # DEFINE FOCAL AND DIFFUSE SYNDROME GROUPS
        focal_syndromes = {
            "halo_sign_syndrome",
            "cavitary_syndrome",
            "localized_nodular_syndrome",
            "localized_inflammatory_syndrome"
        }

        diffuse_syndromes = {
            "diffuse_fibrotic_syndrome",
            "airway_centered_syndrome",
            "alveolar_filling_syndrome",
            "mosaic_small_airway_syndrome",
            "nodular_perilymphatic_syndrome",
        }

        # PHASE 1: Check FOCAL SYNDROMES first (CRITICAL priority)
        focal_scores: Dict[str, Tuple[float, str]] = {}
        for syndrome_name in focal_syndromes:
            if syndrome_name in self.syndromes:
                profile = self.syndromes[syndrome_name]
                score, reasoning = self._score_syndrome(findings_set, location_dict, profile)
                focal_scores[syndrome_name] = (score, reasoning)

        # CRITICAL SAFETY CHECK (Session 19):
        # If focal honeycombing detected without bilateral/diffuse, suppress diffuse fibrotic syndromes
        is_focal_hc = self._is_focal_honeycombing_without_bilateral(findings_set, location_dict)

        # PHASE 2: Check DIFFUSE SYNDROMES second (lower priority)
        diffuse_scores: Dict[str, Tuple[float, str]] = {}
        for syndrome_name in diffuse_syndromes:
            if syndrome_name in self.syndromes:
                profile = self.syndromes[syndrome_name]

                # SAFETY: Suppress diffuse_fibrotic_syndrome if focal honeycombing detected
                if is_focal_hc and syndrome_name == "diffuse_fibrotic_syndrome":
                    diffuse_scores[syndrome_name] = (0.0, "Suppressed: focal honeycombing without bilateral is not diffuse fibrotic pattern")
                    continue

                score, reasoning = self._score_syndrome(findings_set, location_dict, profile)
                diffuse_scores[syndrome_name] = (score, reasoning)

        # Combine scores: focal first, then diffuse
        all_scores = {**focal_scores, **diffuse_scores}

        # Sort by score
        sorted_syndromes = sorted(
            all_scores.items(), key=lambda x: x[1][0], reverse=True
        )

        # Extract top syndrome and alternatives
        # KEY RULE: Once focal syndrome detected, skip diffuse patterns
        primary_syndrome = None
        primary_score = 0.0
        primary_reasoning = "No syndrome detected"

        if sorted_syndromes and sorted_syndromes[0][1][0] > 0:
            best_syndrome = sorted_syndromes[0][0]
            best_score = sorted_syndromes[0][1][0]

            # If best syndrome is focal, use it and skip diffuse alternates
            if best_syndrome in focal_syndromes:
                primary_syndrome = best_syndrome
                primary_score = best_score
                primary_reasoning = sorted_syndromes[0][1][1]
                # Filter secondary to only other focal syndromes
                secondary_syndromes = [
                    name for name, (score, _) in sorted_syndromes[1:]
                    if score > 0 and name in focal_syndromes
                ]
            else:
                # Best is diffuse, use it normally
                primary_syndrome = best_syndrome
                primary_score = best_score
                primary_reasoning = sorted_syndromes[0][1][1]
                # Secondary can include other diffuse syndromes
                secondary_syndromes = [
                    name for name, (score, _) in sorted_syndromes[1:]
                    if score > 0
                ]
        else:
            secondary_syndromes = []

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

        Scoring algorithm:
        1. All required findings must be present (hard constraint)
        2. Base score = 0.7 + bonus for # of required findings
           (Syndromes with more required findings get higher base)
        3. Supporting bonus = (# matching supporting) / (# supporting) * 0.25
        4. Location bonus = location match * 0.05
        5. Cap at 1.0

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

        # Score based on required findings count
        # Syndromes with more specific (more) requirements score higher
        # This makes localized_inflammatory_syndrome (2 required) beat localized_ground_glass_pattern (1 required)
        num_required = len(profile.required_findings)
        base_score = 0.7 + (min(num_required - 1, 2) * 0.05)  # Max +0.1 for being very specific

        # Score based on supporting findings
        score = base_score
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

        reasoning = f"Syndrome {profile.name}: score={score:.2f} (required met, {supporting_count}/{len(profile.supporting_findings)} supporting, specificity bonus for {num_required} required)"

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

    def _is_focal_honeycombing_without_bilateral(
        self,
        findings: Set[str],
        location: Dict
    ) -> bool:
        """
        CRITICAL SAFETY CHECK (Session 19):
        Detect focal honeycombing without bilateral/diffuse indicators.

        Focal honeycombing in one region is NOT UIP.
        UIP requires bilateral or diffuse involvement.

        Returns:
            True if pattern is focal honeycombing without bilateral evidence
        """
        if "honeycombing" not in findings:
            return False

        # Check if pattern is focal or asymmetric
        is_focal = location.get("extent") == "focal"
        is_asymmetric = location.get("symmetry") == "asymmetric"

        # Check if bilateral or diffuse indicators present
        has_bilateral = "bilateral_distribution" in findings
        has_diffuse = location.get("extent") == "diffuse"

        # If focal/asymmetric without bilateral/diffuse, this is a safety concern
        if (is_focal or is_asymmetric) and not (has_bilateral or has_diffuse):
            return True

        return False
