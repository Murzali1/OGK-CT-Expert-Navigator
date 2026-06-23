"""Concept Resolution Layer - Deduplicates findings across characteristic and primary workflows.

Core Problem:
- reticulation_with_traction (characteristic) = same clinical concept as traction_bronchiectasis (related)
- reticulation_with_honeycombing (characteristic) = same clinical concept as honeycombing (related)
- System was asking same question twice in different workflows

Solution:
- Map findings to clinical concepts (e.g., "traction_bronchiectasis", "honeycombing")
- Track which concepts have been resolved
- Skip related finding questions if their concept already resolved in characteristic workflow
- One clinical fact asked once, regardless of workflow origin
"""

from typing import Dict, Set, Tuple, Optional


class ConceptResolutionLayer:
    """Maps findings to clinical concepts and tracks resolution status."""

    def __init__(self):
        """Initialize concept mapping."""
        # Maps finding IDs to clinical concepts
        # Format: finding_id → (concept_name, concept_value)
        # Where concept_value is 'present', 'absent', or None for uncertain
        self.concept_mapping = {
            # Traction Bronchiectasis Concept
            'reticulation_with_traction': ('traction_bronchiectasis', 'present'),
            'reticulation_no_traction': ('traction_bronchiectasis', 'absent'),
            'reticulation_traction_changes': ('traction_bronchiectasis', 'present'),
            'reticulation_no_traction_changes': ('traction_bronchiectasis', 'absent'),
            'reticulation_no_traction_bronchiectasis': ('traction_bronchiectasis', 'absent'),
            'traction_bronchiectasis': ('traction_bronchiectasis', 'present'),
            'no_traction_bronchiectasis': ('traction_bronchiectasis', 'absent'),

            # Honeycombing Concept
            'reticulation_with_honeycombing': ('honeycombing', 'present'),
            'reticulation_no_honeycombing': ('honeycombing', 'absent'),
            'reticulation_honeycombing_association': ('honeycombing', 'present'),
            'reticulation_no_honeycombing_association': ('honeycombing', 'absent'),
            'honeycombing': ('honeycombing', 'present'),
            'no_honeycombing': ('honeycombing', 'absent'),

            # Ground Glass Concept
            'reticulation_with_ground_glass': ('ground_glass', 'present'),
            'reticulation_no_ground_glass': ('ground_glass', 'absent'),
            'reticulation_ground_glass_association': ('ground_glass', 'present'),
            'ground_glass': ('ground_glass', 'present'),
            'no_ground_glass': ('ground_glass', 'absent'),

            # Air Trapping Concept
            'reticulation_with_air_trapping': ('air_trapping', 'present'),
            'air_trapping': ('air_trapping', 'present'),
            'no_air_trapping': ('air_trapping', 'absent'),

            # Consolidation Concept
            'consolidation': ('consolidation', 'present'),
            'no_consolidation': ('consolidation', 'absent'),

            # Cavitation Concept
            'cavitation': ('cavitation', 'present'),
            'no_cavitation': ('cavitation', 'absent'),

            # Pleural Effusion Concept
            'pleural_effusion': ('pleural_effusion', 'present'),
            'no_pleural_effusion': ('pleural_effusion', 'absent'),
        }

    def resolve_concept(self, finding: str) -> Optional[Tuple[str, str]]:
        """Map a finding to its clinical concept.

        Args:
            finding: Finding ID (e.g., 'reticulation_with_traction')

        Returns:
            Tuple of (concept_name, concept_value) or None if not mapped
            Examples:
                'reticulation_with_traction' → ('traction_bronchiectasis', 'present')
                'no_honeycombing' → ('honeycombing', 'absent')
                'ground_glass' → ('ground_glass', 'present')
        """
        return self.concept_mapping.get(finding)

    def get_resolved_concepts(self, findings: Set[str]) -> Dict[str, str]:
        """Extract all resolved clinical concepts from findings.

        Args:
            findings: Set of finding IDs

        Returns:
            Dict mapping concept_name → resolved value
            Example: {'traction_bronchiectasis': 'present', 'honeycombing': 'absent'}
        """
        resolved = {}

        for finding in findings:
            concept_info = self.resolve_concept(finding)
            if concept_info:
                concept_name, concept_value = concept_info
                # If concept already resolved with different value, note conflict
                if concept_name in resolved:
                    if resolved[concept_name] != concept_value:
                        # Conflict: same concept with different values
                        # Keep the most recent one (from findings iteration order)
                        # In practice, this shouldn't happen with proper question workflow
                        pass
                resolved[concept_name] = concept_value

        return resolved

    def is_concept_resolved(self, concept_name: str, findings: Set[str]) -> bool:
        """Check if a clinical concept has been resolved.

        Args:
            concept_name: Name of the clinical concept (e.g., 'traction_bronchiectasis')
            findings: Set of finding IDs

        Returns:
            True if the concept has been resolved (present or absent)
        """
        resolved = self.get_resolved_concepts(findings)
        return concept_name in resolved

    def get_concept_value(self, concept_name: str, findings: Set[str]) -> Optional[str]:
        """Get the resolved value for a concept.

        Args:
            concept_name: Name of the clinical concept
            findings: Set of finding IDs

        Returns:
            'present', 'absent', or None if not resolved
        """
        resolved = self.get_resolved_concepts(findings)
        return resolved.get(concept_name)

    def get_unresolved_related_findings(self,
                                       related_findings: Set[str],
                                       current_findings: Set[str]) -> Set[str]:
        """Filter related findings to exclude those whose concepts are already resolved.

        Args:
            related_findings: Set of potential related finding IDs
            current_findings: Set of already-answered finding IDs

        Returns:
            Set of related findings whose concepts haven't been resolved yet
        """
        resolved_concepts = self.get_resolved_concepts(current_findings)
        unresolved = set()

        for related_finding in related_findings:
            concept_info = self.resolve_concept(related_finding)
            if concept_info:
                concept_name, _ = concept_info
                # Only include if concept is NOT yet resolved
                if concept_name not in resolved_concepts:
                    unresolved.add(related_finding)
            else:
                # If no concept mapping, include it (fallback for unmapped findings)
                unresolved.add(related_finding)

        return unresolved

    def add_finding_concept_mapping(self, finding_id: str, concept_name: str, concept_value: str) -> None:
        """Dynamically add a new finding-to-concept mapping.

        Allows extensibility without changing the base mapping.

        Args:
            finding_id: The finding ID
            concept_name: The clinical concept name
            concept_value: The concept value ('present', 'absent', etc.)
        """
        self.concept_mapping[finding_id] = (concept_name, concept_value)

    def list_concepts(self) -> Set[str]:
        """Get all clinical concepts in the system.

        Returns:
            Set of concept names (e.g., {'traction_bronchiectasis', 'honeycombing', ...})
        """
        return {concept for concept, _ in self.concept_mapping.values()}

    def list_findings_for_concept(self, concept_name: str) -> Set[str]:
        """Get all findings that map to a given concept.

        Args:
            concept_name: Name of the clinical concept

        Returns:
            Set of finding IDs that resolve to this concept
        """
        return {
            finding for finding, (concept, _) in self.concept_mapping.items()
            if concept == concept_name
        }
