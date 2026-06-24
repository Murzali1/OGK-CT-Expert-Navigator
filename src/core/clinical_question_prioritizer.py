"""Clinical Question Prioritizer - Selects best next question by clinical relevance.

Core responsibility: When multiple questions could be asked, pick the MOST CLINICALLY
IMPORTANT one, not just the first unanswered one.

Avoids checklist behavior by:
1. Scoring questions by clinical priority (fibrosis-defining > discriminators > support)
2. Penalizing redundant questions already answered by location_context
3. Penalizing wrong-pathway questions for current diagnosis
4. Returning ONLY the single best question
"""

from typing import Dict, List, Optional, Set
import logging

logger = logging.getLogger(__name__)


class ClinicalQuestionPrioritizer:
    """Scores and ranks candidate questions by clinical relevance."""

    def __init__(self):
        """Initialize with clinical priority mappings."""

        # Fibrotic pathway - UIP diagnosis requires these in order
        self.fibrotic_priority_order = [
            "traction_bronchiectasis",      # TIER 1: Defining fibrosis
            "reticulation",                  # TIER 1: Defining fibrosis
            "architectural_distortion",      # TIER 2: Supporting fibrosis
            "air_trapping",                  # TIER 3: HP exclusion
            "mosaic_attenuation",            # TIER 3: HP exclusion
            "centrilobular_nodules",         # TIER 3: HP exclusion
            "subpleural_sparing",            # TIER 4: NSIP exclusion
        ]

        # Questions that are just location confirmation (low priority)
        self.location_confirmation_questions = {
            "upper_lobe_predominance",
            "mid_lobe_location",
            "lower_lobe_location",
            "lower_predominance",
            "upper_predominance",
            "unilateral_or_focal",
            "bilateral_or_widespread",
            "widespread_distribution",
            "bilateral_symmetric",
            "asymmetric_distribution",
        }

        # Wrong-pathway questions for fibrotic patterns
        self.wrong_pathway_for_fibrotic = {
            "air_bronchogram",          # Consolidation/infection, not fibrosis
            "consolidation",            # Consolidation/infection, not fibrosis
            "ground_glass",             # Ask only after ruling out fibrosis
            "ground_glass_predominance", # Ask only after ruling out fibrosis
            "cavity",                   # Infection, not fibrotic ILD
        }

        # SYNDROME-SPECIFIC PRIORITY TABLES
        # When active_syndrome is detected, these tables override generic pathway rules

        # Localized inflammatory syndrome (ground_glass + consolidation + air_bronchogram)
        self.localized_inflammatory_syndrome_priority = {
            "cavity": 100,              # TIER 1: TB vs pneumonia discrimination
            "tree_in_bud": 95,              # TIER 1: Infectious pattern (bronchiolitis)
            "centrilobular_nodules": 90,    # TIER 1: Hypersensitivity or infectious
            "halo_sign": 85,                # TIER 2: Aggressive infection indicator
            "lymphadenopathy": 70,          # TIER 2: TB/histoplasmosis indicator
            "bronchiectasis": 60,           # TIER 3: Infection sequela
            "pleural_effusion": 30,         # TIER 4: Late finding, NOT first priority
            "pleural_thickening": 20,       # TIER 4: NOT first priority
            "loculated_pleural_fluid": 15,  # TIER 4: NOT first priority
        }

        # Cavitary syndrome (consolidation + cavity)
        self.cavitary_syndrome_priority = {
            "wall_thickness": 100,          # TIER 1: TB (thick wall) vs pneumonia (thin)
            "air_bronchogram": 90,          # TIER 1: Internal bronchi in cavity
            "tree_in_bud": 80,              # TIER 2: TB airway involvement
            "halo_sign": 70,                # TIER 2: Aggressive TB
            "pleural_effusion": 40,         # TIER 3: TB dissemination
            "pleural_thickening": 30,       # TIER 3: TB sequela
            "lymphadenopathy": 60,          # TIER 2: TB indicator
        }

        # Halo sign syndrome (nodule + halo)
        self.halo_sign_syndrome_priority = {
            "immunocompromised": 100,       # TIER 1: AIDS, transplant, chemo context
            "cavity": 80,               # TIER 2: Fungal (aspergillus) progression
            "tree_in_bud": 70,              # TIER 2: Fungal bronchitis
            "lymphadenopathy": 60,          # TIER 2: Fungal dissemination
            "pleural_effusion": 30,         # TIER 3: Late complication
        }

        # Localized ground glass syndrome
        self.localized_ground_glass_priority = {
            "consolidation": 95,            # TIER 1: Organizing pneumonia
            "air_bronchogram": 90,          # TIER 1: Pneumonia indicator
            "tree_in_bud": 80,              # TIER 2: Viral/mycoplasma pneumonia
            "cavity": 70,                   # TIER 2: Fungal or TB progression
            "pleural_effusion": 35,         # TIER 3: Secondary finding
        }

    def score_question(
        self,
        question: str,
        current_findings: Set[str],
        location_context: Optional[Dict],
        active_pathway: str,
        active_syndrome: Optional[str] = None
    ) -> float:
        """
        Score a candidate question by clinical relevance.

        CRITICAL PRIORITY ORDER:
        1. Syndrome-specific scoring (if active_syndrome provided)
        2. Pathway-specific scoring (fibrotic, infection, nodule)
        3. Location-based penalties
        4. Checklist penalties

        Scoring:
        +100: Syndrome-critical or fibrosis-defining questions
        +80: Critical differential exclusion
        +50: Supporting evidence questions
        -100: Already answered by location_context
        -100: Wrong pathway for current findings
        -100: Checklist/redundant questions

        Args:
            question: Target feature/question ID
            current_findings: Set of confirmed findings
            location_context: Location context dict
            active_pathway: Current diagnostic pathway
            active_syndrome: Active detected syndrome (if any)

        Returns:
            Clinical priority score (higher is better)
        """
        score = 0.0

        # RULE 0: SYNDROME-SPECIFIC SCORING (HIGHEST PRIORITY)
        # If active_syndrome is detected, use syndrome-specific priority table
        if active_syndrome:
            if active_syndrome == "localized_inflammatory_syndrome":
                syndrome_scores = self.localized_inflammatory_syndrome_priority
            elif active_syndrome == "cavitary_syndrome":
                syndrome_scores = self.cavitary_syndrome_priority
            elif active_syndrome == "halo_sign_syndrome":
                syndrome_scores = self.halo_sign_syndrome_priority
            elif active_syndrome == "localized_ground_glass_pattern":
                syndrome_scores = self.localized_ground_glass_priority
            else:
                syndrome_scores = {}

            # If question is in syndrome-specific table, use that score
            if question in syndrome_scores:
                return float(syndrome_scores[question])
            # Unknown questions in active syndrome context get low score
            elif question in self.location_confirmation_questions:
                return -50.0  # Don't ask location questions when syndrome active
            else:
                return -30.0  # Unknown questions get penalty

        # RULE 1: If already answered by location_context, heavily penalize
        location_answers = self._get_location_answers(location_context)
        if question in location_answers:
            logger.debug(f"Question '{question}' already answered by location_context")
            return -100.0

        # RULE 2: If wrong pathway, heavily penalize
        if active_pathway == "fibrotic" and question in self.wrong_pathway_for_fibrotic:
            logger.debug(f"Question '{question}' wrong pathway for fibrotic pattern")
            return -100.0

        # RULE 3: Base score by clinical tier
        if active_pathway == "fibrotic":
            if question in self.fibrotic_priority_order:
                tier = self.fibrotic_priority_order.index(question)
                if tier == 0:
                    score += 100  # TIER 1: Fibrosis-defining
                elif tier == 1:
                    score += 95   # TIER 1: Fibrosis-defining
                elif tier == 2:
                    score += 90   # TIER 2: Strong support
                elif tier <= 5:
                    score += 80   # TIER 3: Exclusion/discrimination
                else:
                    score += 50   # TIER 4: Additional support
            elif question in self.location_confirmation_questions:
                score -= 50  # Low priority checklist
            else:
                score += 30  # Unknown but not forbidden

        # RULE 4: Bonus if supports current leading diagnosis
        if "honeycombing" in current_findings:
            if question in ["traction_bronchiectasis", "reticulation"]:
                score += 10  # These are REQUIRED for UIP diagnosis
            elif question in ["air_trapping", "mosaic_attenuation"]:
                score += 5   # These rule out UIP (HP instead)

        return score

    def select_best_question(
        self,
        candidate_questions: List[str],
        current_findings: Set[str],
        location_context: Optional[Dict],
        active_pathway: str,
        active_syndrome: Optional[str] = None
    ) -> Optional[str]:
        """
        Select the single best question from candidates.

        CRITICAL: If active_syndrome is provided, use syndrome-specific priorities.
        This ensures questions are asked in clinically correct order within a syndrome context.

        Args:
            candidate_questions: List of candidate question IDs
            current_findings: Set of confirmed findings
            location_context: Location context dict
            active_pathway: Current diagnostic pathway
            active_syndrome: Active detected syndrome (e.g., 'localized_inflammatory_syndrome')

        Returns:
            Single best question ID, or None if all candidates score <= 0
        """
        if not candidate_questions:
            return None

        # Score all candidates
        scores = {}
        for q in candidate_questions:
            scores[q] = self.score_question(
                q,
                current_findings,
                location_context,
                active_pathway,
                active_syndrome
            )

        # Log scores for transparency
        logger.debug("Question Priority Scores:")
        for q in sorted(scores.keys(), key=lambda x: scores[x], reverse=True):
            logger.debug(f"  {q}: {scores[q]:+.1f}")

        if active_syndrome:
            logger.info(f"[SYNDROME-SPECIFIC] Active syndrome: {active_syndrome}")

        # Find highest scorer
        best_question = max(candidate_questions, key=lambda x: scores[x])
        best_score = scores[best_question]

        # If best score is too low, return None (no good question to ask)
        if best_score < 0:
            logger.debug(f"Best question '{best_question}' scores too low ({best_score}), rejecting")
            return None

        logger.info(f"Selected best question: {best_question} (score: {best_score:+.1f})")
        return best_question

    def _get_location_answers(self, location_context: Optional[Dict]) -> Set[str]:
        """
        Extract which location questions have already been answered.

        Args:
            location_context: Location context dict

        Returns:
            Set of location-based feature names
        """
        if not location_context:
            return set()

        answers = set()

        # Map location context fields to location-based feature names
        laterality = location_context.get("laterality")
        if laterality == "bilateral":
            answers.add("bilateral_distribution")
            answers.add("bilateral_symmetric")
        elif laterality == "unilateral" or laterality in ["left", "right"]:
            answers.add("unilateral_or_focal")

        cranio_caudal = location_context.get("cranio_caudal")
        if cranio_caudal == "lower":
            answers.add("lower_lobe_location")
            answers.add("lower_predominance")
        elif cranio_caudal == "upper":
            answers.add("upper_lobe_predominance")
            answers.add("upper_predominance")
        elif cranio_caudal == "middle":
            answers.add("mid_lobe_location")

        extent = location_context.get("extent")
        if extent == "focal":
            answers.add("unilateral_or_focal")
        elif extent in ["diffuse", "multifocal"]:
            answers.add("widespread_distribution")
            answers.add("bilateral_or_widespread")

        symmetry = location_context.get("symmetry")
        if symmetry == "symmetric":
            answers.add("bilateral_symmetric")
        elif symmetry == "asymmetric":
            answers.add("asymmetric_distribution")

        return answers

    def identify_active_pathway(self, findings: Set[str]) -> str:
        """
        Identify current diagnostic pathway from findings.

        Args:
            findings: Set of confirmed findings

        Returns:
            Pathway name: "fibrotic", "infection", "nodule", etc.
        """
        # Check for fibrotic markers (highest priority)
        fibrotic_markers = {
            "honeycombing",
            "reticulation",
            "traction_bronchiectasis",
            "architectural_distortion",
            "basal_predominance",
            "subpleural_distribution"
        }
        if findings.intersection(fibrotic_markers):
            return "fibrotic"

        # Check for infection markers
        infection_markers = {"consolidation", "cavity", "cavitation"}
        if findings.intersection(infection_markers):
            return "infection"

        # Check for nodule
        nodule_markers = {"nodule", "halo_sign", "nodule_margin"}
        if findings.intersection(nodule_markers):
            return "nodule"

        return "unknown"
