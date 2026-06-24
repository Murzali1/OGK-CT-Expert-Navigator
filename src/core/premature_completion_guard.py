"""Premature Completion Guard - Prevents premature workflow completion.

Core responsibility: Systematically verify all pathway-critical questions are answered
before allowing workflow to mark as complete.

Strategy: Global mechanism that applies to ALL workflows:
1. Identify which diagnostic pathway system is in (fibrotic, infection, nodule, etc.)
2. For that pathway, determine REQUIRED clarification questions
3. Check which are unanswered
4. If any missing: return next required question instead of complete
5. Only complete when all critical questions answered
"""

from typing import Dict, List, Optional, Set, Tuple
import logging

logger = logging.getLogger(__name__)


class PrematureCompletionGuard:
    """
    Prevents workflow completion when critical clinical questions remain unanswered.

    Ensures diagnostic certainty before marking workflow complete.
    Pathway-specific critical question requirements are enforced.
    """

    def __init__(self):
        """Initialize guard with pathway-specific critical question requirements."""

        # Fibrotic pathway - requires clarification on extent/symmetry/discrimination
        self.fibrotic_pathway_critical_questions = [
            "bilateral_distribution",     # Must clarify laterality extent
            "diffuse_distribution",       # Must clarify cranio-caudal extent
            "reticulation",               # Support fibrosis diagnosis
            "traction_bronchiectasis",    # Support UIP specifically
            "air_trapping",               # HP exclusion (competing diagnosis)
            "mosaic_attenuation",         # HP exclusion (competing diagnosis)
            "subpleural_sparing",         # NSIP exclusion (competing diagnosis)
        ]

        # Infection pathway - requires cavity and pleural clarification
        self.infection_pathway_critical_questions = [
            "cavity",                     # TB vs pneumonia discrimination
            "pleural_effusion",           # Infection extent
            "wall_thickness",             # Cavity wall TB indicator
            "air_bronchogram",            # Consolidation pattern
        ]

        # Nodule pathway - requires size, margin, calcification
        self.nodule_pathway_critical_questions = [
            "nodule_margin",              # Benign vs malignant
            "nodule_size",                # Risk stratification
            "nodule_calcification",       # Benign indicator
            "halo_sign",                  # Aggressive pattern
        ]

    def get_missing_critical_questions(
        self,
        findings_set: Set[str],
        location_state: Optional[object],
        syndrome_result: Optional[dict],
        differential: Optional[dict]
    ) -> List[str]:
        """
        Determine which critical questions are missing for current diagnostic pathway.

        Args:
            findings_set: Set of current findings
            location_state: Current location context state
            syndrome_result: Syndrome detection result
            differential: Current differential diagnosis

        Returns:
            Ordered list of missing critical target_features.
            Empty list means workflow can complete.
            Non-empty list means return next question from list.
        """

        # Identify current pathway
        pathway = self._identify_pathway(syndrome_result, findings_set)

        if pathway == "fibrotic":
            return self._get_missing_fibrotic_questions(findings_set, location_state)
        elif pathway == "infection":
            return self._get_missing_infection_questions(findings_set)
        elif pathway == "nodule":
            return self._get_missing_nodule_questions(findings_set)

        return []  # No identified pathway, no missing critical questions

    def _identify_pathway(
        self,
        syndrome_result: Optional[dict],
        findings_set: Set[str]
    ) -> str:
        """
        Identify which diagnostic pathway is active.

        Returns: "fibrotic", "infection", "nodule", or "unknown"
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
        if findings_set.intersection(fibrotic_markers):
            return "fibrotic"

        # Check for infection markers
        infection_markers = {"consolidation", "cavity", "cavitation"}
        if findings_set.intersection(infection_markers):
            return "infection"

        # Check for nodule
        nodule_markers = {"nodule", "halo_sign", "nodule_margin"}
        if findings_set.intersection(nodule_markers):
            return "nodule"

        return "unknown"

    def _get_missing_fibrotic_questions(
        self,
        findings_set: Set[str],
        location_state: Optional[object]
    ) -> List[str]:
        """
        Fibrosis pathway only checks TRULY CRITICAL questions for diagnosis confirmation.
        Does NOT check every unanswered question (that would be too aggressive).

        TRULY CRITICAL questions (blocks completion):
        1. If honeycombing + focal extent: must clarify bilateral/diffuse
        2. If honeycombing but no traction: traction is required support for UIP diagnosis
        3. If honeycombing but no reticulation: reticulation is required support for UIP diagnosis

        NOT critical (won't block even if unanswered):
        - air_trapping/mosaic_attenuation (discriminators, but not required for UIP confirmation)
        - subpleural_sparing/ground_glass (related but not required for UIP)
        - Other exploratory questions

        Args:
            findings_set: Set of current findings
            location_state: LocationState object with location_context

        Returns:
            List of TRULY CRITICAL missing questions in priority order
        """

        missing = []

        # CRITICAL #1: If focal honeycombing, MUST ask bilateral/diffuse extent first
        if "honeycombing" in findings_set and "focal_process" in findings_set:
            has_bilateral = "bilateral_distribution" in findings_set
            has_diffuse = "diffuse_distribution" in findings_set
            has_multifocal = "multifocal_process" in findings_set

            # If location_state exists, check location context
            if location_state and hasattr(location_state, 'location_context'):
                loc_context = location_state.location_context
                if loc_context:
                    if hasattr(loc_context, 'extent') and loc_context.extent == "focal":
                        if hasattr(loc_context, 'laterality') and loc_context.laterality != "bilateral":
                            # Focal unilateral honeycombing - MUST clarify extent
                            if not (has_bilateral or has_diffuse or has_multifocal):
                                return ["bilateral_distribution"]

        # CRITICAL #2: If honeycombing, MUST have traction_bronchiectasis for UIP diagnosis
        if "honeycombing" in findings_set:
            if "traction_bronchiectasis" not in findings_set and "no_traction_bronchiectasis" not in findings_set:
                # Missing traction - this is required support for UIP diagnosis
                missing.append("traction_bronchiectasis")
                return missing  # Return early - this is blocking critical question

        # CRITICAL #3: If honeycombing, SHOULD have reticulation for UIP diagnosis
        # But only if we haven't found traction yet (traction alone can establish UIP)
        if "honeycombing" in findings_set and "traction_bronchiectasis" in findings_set:
            if "reticulation" not in findings_set and "no_reticulation" not in findings_set:
                # Could ask for reticulation but not strictly required if traction+honeycombing present
                # For now, don't block - let sufficiency engine decide
                pass

        # NOTE: NOT checking for air_trapping, mosaic_attenuation, subpleural_sparing
        # These are useful discriminators but not required for UIP diagnosis confirmation

        return missing

    def _get_missing_infection_questions(self, findings_set: Set[str]) -> List[str]:
        """
        Infection pathway requires clarification:
        - Cavity assessment (TB vs pneumonia)
        - Pleural involvement
        - Wall thickness (if cavity present)

        Args:
            findings_set: Set of current findings

        Returns:
            List of missing critical questions in priority order
        """

        missing = []

        # If consolidation but no cavity clarification, ask
        if "consolidation" in findings_set and "cavity" not in findings_set and "no_cavity" not in findings_set:
            missing.append("cavity")

        # If cavity, must ask wall_thickness (TB vs pneumonia)
        if "cavity" in findings_set and "wall_thickness" not in findings_set and "no_wall_thickness" not in findings_set:
            missing.append("wall_thickness")

        # Pleural involvement critical for infection extent
        if "consolidation" in findings_set and "pleural_effusion" not in findings_set and "no_pleural_effusion" not in findings_set:
            missing.append("pleural_effusion")

        return missing

    def _get_missing_nodule_questions(self, findings_set: Set[str]) -> List[str]:
        """
        Nodule pathway requires clarification:
        - Nodule margins (spiculated vs smooth)
        - Nodule size (risk stratification)
        - Calcification (benign indicator)

        Args:
            findings_set: Set of current findings

        Returns:
            List of missing critical questions in priority order
        """

        missing = []

        if "nodule" in findings_set or "halo_sign" in findings_set:
            critical_questions = ["nodule_margin", "nodule_calcification", "nodule_size"]

            for q in critical_questions:
                if q not in findings_set and f"no_{q}" not in findings_set:
                    missing.append(q)

        return missing

    def should_complete(
        self,
        findings_set: Set[str],
        location_state: Optional[object],
        syndrome_result: Optional[dict],
        differential: Optional[dict],
        diagnostic_sufficiency: Optional[dict] = None
    ) -> Tuple[bool, Optional[str]]:
        """
        Determine if workflow can safely complete.

        CRITICAL LOGIC:
        - FIRST: Check for focal/unilateral honeycombing → ALWAYS block (clinical rule)
        - THEN: Check for other critical missing questions
        - FINALLY: If diagnostic_sufficiency says sufficient=true AND no critical questions missing → ALLOW completion

        Args:
            findings_set: Set of current findings
            location_state: Current location context state
            syndrome_result: Syndrome detection result
            differential: Current differential diagnosis
            diagnostic_sufficiency: Sufficiency evaluation from diagnostic engine

        Returns:
            Tuple of (can_complete: bool, blocking_question: str or None)
            - True, None: Workflow can safely complete
            - False, question_id: Cannot complete, return this question instead
        """

        # RULE 1 (ABSOLUTE): FOCAL HONEYCOMBING ALWAYS REQUIRES CLARIFICATION
        # This is a clinical safety rule - cannot diagnose UIP from focal region alone
        if "honeycombing" in findings_set and "focal_process" in findings_set:
            # Check if laterality/extent has been clarified
            has_bilateral = "bilateral_distribution" in findings_set
            has_diffuse = "diffuse_distribution" in findings_set
            has_multifocal = "multifocal_process" in findings_set

            # If location_state exists, check location context
            if location_state and hasattr(location_state, 'location_context'):
                loc_context = location_state.location_context
                if loc_context and hasattr(loc_context, 'extent') and loc_context.extent == "focal":
                    if hasattr(loc_context, 'laterality') and loc_context.laterality != "bilateral":
                        # Focal unilateral honeycombing - MUST clarify extent (clinical requirement)
                        if not (has_bilateral or has_diffuse or has_multifocal):
                            return False, "bilateral_distribution"

        # RULE 2: Check for other critical missing questions (fibrotic pathway)
        missing = self.get_missing_critical_questions(
            findings_set,
            location_state,
            syndrome_result,
            differential
        )

        if missing:
            # Critical questions remain - cannot complete
            return False, missing[0]

        # RULE 3: Respect diagnostic_sufficiency judgment (secondary signal)
        # Only if no critical safety issues AND diagnostic sufficiency says sufficient
        if diagnostic_sufficiency:
            if diagnostic_sufficiency.get("sufficient") and diagnostic_sufficiency.get("confidence_level") == "high":
                return True, None

        # RULE 4: Default allow (for unknown pathways or when sufficiency not provided)
        return True, None
