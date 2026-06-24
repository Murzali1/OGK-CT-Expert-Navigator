"""Clinical Facts Registry - Single source of truth for all clinical findings.

Solves architectural problem: prevents duplicate questions by maintaining
a global registry of all established clinical facts.

Problem solved:
- ground_glass_with_traction → establishes traction_bronchiectasis = present
- Later, Question Engine should NOT ask "Is traction_bronchiectasis present?"

Solution:
- Central registry tracks all clinical facts and their sources
- All engines query registry before asking questions
- No more duplicate questions across different workflows
"""

from typing import Dict, Set, Optional, Literal
from enum import Enum


class FactStatus(Enum):
    """Status of a clinical fact."""
    PRESENT = "present"      # Explicitly confirmed
    ABSENT = "absent"        # Explicitly denied/not found
    UNKNOWN = "unknown"      # Not yet determined


class ClinicalFact:
    """A single clinical fact with metadata."""

    def __init__(
        self,
        concept_name: str,
        status: FactStatus,
        severity: Optional[str] = None,
        source: Optional[str] = None
    ):
        self.concept_name = concept_name  # e.g., "traction_bronchiectasis"
        self.status = status              # present, absent, unknown
        self.severity = severity          # mild, moderate, severe, etc.
        self.source = source              # how was this discovered? e.g., "ground_glass_workflow"

    def __repr__(self) -> str:
        parts = [f"{self.concept_name}={self.status.value}"]
        if self.severity:
            parts.append(f"severity={self.severity}")
        if self.source:
            parts.append(f"source={self.source}")
        return f"ClinicalFact({', '.join(parts)})"


class ClinicalFactsRegistry:
    """Global registry of all established clinical facts."""

    # Mapping: finding_id → clinical concept name
    # Multiple findings can map to the same concept
    FINDING_TO_CONCEPT = {
        # Base findings
        'reticulation': 'reticulation',
        'honeycombing': 'honeycombing',
        'traction_bronchiectasis': 'traction_bronchiectasis',
        'ground_glass': 'ground_glass',
        'consolidation': 'consolidation',
        'air_trapping': 'air_trapping',
        'architectural_distortion': 'architectural_distortion',
        'emphysema': 'emphysema',
        'nodules': 'nodules',
        'cavity': 'cavitation',  # Variant name for cavitation
        'cavitation': 'cavitation',
        'halo_sign': 'halo_sign',
        'pleural_effusion': 'pleural_effusion',
        'air_bronchogram': 'air_bronchogram',
        'tree_in_bud': 'tree_in_bud',

        # Characteristic findings (from reticulation workflow)
        'reticulation_with_traction': 'traction_bronchiectasis',
        'reticulation_no_traction': 'traction_bronchiectasis',
        'reticulation_with_honeycombing': 'honeycombing',
        'reticulation_no_honeycombing': 'honeycombing',
        'reticulation_with_ground_glass': 'ground_glass',
        'reticulation_no_ground_glass': 'ground_glass',
        'reticulation_with_air_trapping': 'air_trapping',
        'reticulation_architectural_distortion': 'architectural_distortion',

        # Characteristic findings (from ground_glass workflow)
        'ground_glass_with_traction': 'traction_bronchiectasis',
        'ground_glass_with_honeycombing': 'honeycombing',
        'ground_glass_with_air_trapping': 'air_trapping',

        # Severity modifiers
        'traction_bronchiectasis_mild': 'traction_bronchiectasis',
        'traction_bronchiectasis_moderate': 'traction_bronchiectasis',
        'traction_bronchiectasis_severe': 'traction_bronchiectasis',
        'reticulation_mild': 'reticulation',
        'reticulation_moderate': 'reticulation',
        'reticulation_severe': 'reticulation',

        # Negative findings
        'no_traction_bronchiectasis': 'traction_bronchiectasis',
        'no_honeycombing': 'honeycombing',
        'no_air_trapping': 'air_trapping',
        'no_ground_glass': 'ground_glass',
        'no_consolidation': 'consolidation',
        'no_emphysema': 'emphysema',
        'no_cavitation': 'cavitation',
        'no_cavity': 'cavitation',
        'no_halo_sign': 'halo_sign',
        'no_pleural_effusion': 'pleural_effusion',
        'no_air_bronchogram': 'air_bronchogram',
        'no_tree_in_bud': 'tree_in_bud',
        'no_nodules': 'nodules',

        # Derived location features (from LocationEvidenceAdapter)
        'bilateral_process': 'bilateral_process',
        'unilateral_process': 'unilateral_process',
        'focal_process': 'focal_process',
        'patchy_process': 'patchy_process',
        'diffuse_process': 'diffuse_process',
        'symmetric_distribution': 'symmetric_distribution',
        'asymmetric_distribution': 'asymmetric_distribution',
        'basal_predominance': 'basal_predominance',
        'upper_predominance': 'upper_predominance',
        'diffuse_distribution': 'diffuse_distribution',
        'subpleural_distribution': 'subpleural_distribution',
        'central_distribution': 'central_distribution',
        'peribronchovascular_distribution': 'peribronchovascular_distribution',
        'centrilobular_distribution': 'centrilobular_distribution',
    }

    def __init__(self):
        """Initialize empty registry."""
        self.facts: Dict[str, ClinicalFact] = {}

    def extract_severity(self, finding_id: str) -> Optional[str]:
        """Extract severity from finding ID."""
        for severity in ['mild', 'moderate', 'severe']:
            if f'_{severity}' in finding_id:
                return severity
        return None

    def register_findings(self, findings: Set[str], source: str = "user_answer") -> None:
        """Register all clinical facts derived from findings.

        Args:
            findings: Set of finding IDs from current workflow
            source: Where these findings came from (workflow name)
        """
        for finding_id in findings:
            if finding_id not in self.FINDING_TO_CONCEPT:
                continue  # Unknown finding, skip

            concept = self.FINDING_TO_CONCEPT[finding_id]
            severity = self.extract_severity(finding_id)

            # Determine status
            if finding_id.startswith('no_') or '_no_' in finding_id:
                status = FactStatus.ABSENT
            else:
                status = FactStatus.PRESENT

            # Create or update fact
            fact = ClinicalFact(
                concept_name=concept,
                status=status,
                severity=severity,
                source=source
            )

            # Store (or update if existing)
            self.facts[concept] = fact

    def get_fact_status(self, concept_name: str) -> FactStatus:
        """Get status of a clinical fact.

        Args:
            concept_name: Clinical concept (e.g., 'traction_bronchiectasis')

        Returns:
            FactStatus.PRESENT, ABSENT, or UNKNOWN
        """
        if concept_name not in self.facts:
            return FactStatus.UNKNOWN

        return self.facts[concept_name].status

    def is_known(self, concept_name: str) -> bool:
        """Check if a clinical fact is known (present or absent)."""
        return self.get_fact_status(concept_name) != FactStatus.UNKNOWN

    def is_present(self, concept_name: str) -> bool:
        """Check if a clinical fact is known to be present."""
        return self.get_fact_status(concept_name) == FactStatus.PRESENT

    def is_absent(self, concept_name: str) -> bool:
        """Check if a clinical fact is known to be absent."""
        return self.get_fact_status(concept_name) == FactStatus.ABSENT

    def get_known_facts(self) -> Dict[str, ClinicalFact]:
        """Get all known facts (excluding UNKNOWN)."""
        return {
            name: fact for name, fact in self.facts.items()
            if fact.status != FactStatus.UNKNOWN
        }

    def get_unknown_facts(self, concepts: Set[str]) -> Set[str]:
        """Filter a set of concepts to only those that are unknown.

        Args:
            concepts: Set of concept names to check

        Returns:
            Subset of concepts that are UNKNOWN
        """
        return {c for c in concepts if not self.is_known(c)}

    def __repr__(self) -> str:
        """Debug representation."""
        return f"ClinicalFactsRegistry({len(self.facts)} facts)"

    def get_registered_findings(self) -> Set[str]:
        """Return set of all registered findings (concept names).

        Includes:
        - User-provided findings (ground_glass, reticulation, etc.)
        - Derived location findings (upper_predominance, etc.)
        - Characteristics (consolidated_severity, etc.)

        Returns:
            Set of all concept names in registry
        """
        return set(self.facts.keys())

    def debug_print(self) -> str:
        """Return detailed debug info."""
        lines = ["Clinical Facts Registry:"]
        for concept, fact in sorted(self.facts.items()):
            lines.append(f"  {fact}")
        return "\n".join(lines)
