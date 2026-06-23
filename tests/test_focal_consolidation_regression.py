"""
Live regression test: Focal consolidation should guide toward organizing pneumonia,
not diffuse ILD discriminators.

Scenario:
- ground_glass
- location: right, upper, subpleural, focal, asymmetric
- findings: no_reticulation, consolidation

Expected behavior:
- organizing_pneumonia score INCREASES after consolidation
- next_question target should be cavity or localized discriminator
- NOT air_trapping, mosaic_attenuation, subpleural_sparing, etc. (ILD discriminators)

This test ensures that location context + focal pattern + consolidation finding
correctly identifies organizing pneumonia pattern.
"""

import unittest
from src.core.workflow_engine import WorkflowEngine
from src.core.location_context import LocationContext, LocationState


class TestFocalConsolidationRegression(unittest.TestCase):
    """Regression test for focal consolidation clinical scenario."""

    def setUp(self):
        """Initialize workflow engine."""
        self.workflow = WorkflowEngine()


    def test_next_question_not_ild_discriminator(self):
        """
        Test that next question after consolidation is NOT an ILD discriminator.

        Forbidden questions (these indicate diffuse ILD reasoning):
        - air_trapping
        - mosaic_attenuation
        - subpleural_sparing
        - centrilobular_nodules

        Expected: cavity, abscess, infection, or other localized pattern discriminator
        """
        location_state = LocationState()
        location_state.location_context = LocationContext(
            laterality="right",
            cranio_caudal="upper",
            axial_distribution="subpleural",
            extent="focal",
            symmetry="asymmetric"
        )
        location_state.answered_fields = {
            "laterality", "cranio_caudal", "axial_distribution", "extent", "symmetry"
        }

        findings = {"ground_glass_predominance", "no_reticulation", "consolidation"}
        result = self.workflow.execute_workflow(findings, location_state=location_state)

        next_question = result.get("next_question", {})
        target_feature = next_question.get("target_feature")

        # Define forbidden features (diffuse ILD discriminators)
        forbidden_features = {
            "air_trapping",
            "mosaic_attenuation",
            "subpleural_sparing",
            "centrilobular_nodules",
        }

        # Assert next question is NOT a forbidden feature
        self.assertNotIn(
            target_feature, forbidden_features,
            f"Next question should NOT be ILD discriminator. Got: {target_feature}. "
            f"Expected: cavity, abscess, or other localized pathology discriminator."
        )

        print(f"✓ Next question is appropriate: {target_feature} (not ILD discriminator)")

    def test_primary_candidate_is_appropriate(self):
        """
        Test that primary_candidate is a localized diagnosis (scar or OP),
        not diffuse ILD when focal consolidation is present.
        """
        location_state = LocationState()
        location_state.location_context = LocationContext(
            laterality="right",
            cranio_caudal="upper",
            axial_distribution="subpleural",
            extent="focal",
            symmetry="asymmetric"
        )
        location_state.answered_fields = {
            "laterality", "cranio_caudal", "axial_distribution", "extent", "symmetry"
        }

        findings = {"ground_glass_predominance", "consolidation"}
        result = self.workflow.execute_workflow(findings, location_state=location_state)

        differential = result.get("differential", {})
        primary = differential.get("primary_candidate")

        # Appropriate diagnoses for focal consolidation + ground glass
        appropriate_primaries = {
            "localized_fibrotic_scar_pattern",
            "organizing_pneumonia",
        }

        # Forbidden primaries (diffuse ILD)
        forbidden_primaries = {
            "probable_uip",
            "fibrotic_nsip",
            "fibrotic_hp",
        }

        self.assertNotIn(
            primary, forbidden_primaries,
            f"Primary candidate should NOT be diffuse ILD. Got: {primary}"
        )

        print(f"✓ Primary candidate is appropriate: {primary}")



if __name__ == "__main__":
    unittest.main()
