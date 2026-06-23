"""
Regression test suite for Phase 5.6 - Syndrome Formation Layer

Tests verify:
1. Syndrome detection based on findings + location
2. Syndrome constraints filter questions appropriately
3. Allowed/suppressed question domains enforced
4. Different syndromes guide to different question paths
"""

import unittest
from src.core.workflow_engine import WorkflowEngine
from src.core.syndrome_formation_engine import SyndromeFormationEngine
from src.core.location_context import LocationContext, LocationState


class TestSyndromeFormationEngine(unittest.TestCase):
    """Test SyndromeFormationEngine detection logic."""

    def setUp(self):
        """Initialize engine."""
        self.engine = SyndromeFormationEngine()

    def test_localized_inflammatory_syndrome_detection(self):
        """
        Test detection of localized inflammatory syndrome.

        Requirements:
        - ground_glass_predominance
        - consolidation
        - focal + asymmetric location
        """
        findings = {"ground_glass_predominance", "consolidation"}

        location_state = LocationState()
        location_state.location_context = LocationContext(
            laterality="right",
            cranio_caudal="upper",
            axial_distribution="subpleural",
            extent="focal",
            symmetry="asymmetric"
        )

        result = self.engine.determine_syndrome(findings, location_state)

        self.assertIsNotNone(result.primary_syndrome)
        self.assertEqual(result.primary_syndrome, "localized_inflammatory_syndrome")
        self.assertGreater(result.confidence, 0.6)

        # Check that OP discriminators are ALLOWED
        self.assertIn("cavity", result.allowed_question_domains)
        self.assertIn("halo", result.allowed_question_domains)
        self.assertIn("air_bronchogram", result.allowed_question_domains)

        # Check that diffuse ILD discriminators are SUPPRESSED
        self.assertIn("air_trapping", result.suppressed_features)
        self.assertIn("mosaic_attenuation", result.suppressed_features)
        self.assertIn("subpleural_sparing", result.suppressed_features)

    def test_diffuse_fibrotic_syndrome_detection(self):
        """
        Test detection of diffuse fibrotic syndrome.

        Requirements:
        - reticulation
        - bilateral_symmetric
        - Supporting: traction, honeycombing, architectural_distortion
        """
        findings = {
            "reticulation",
            "bilateral_symmetric",
            "traction_bronchiectasis",
            "honeycombing"
        }

        location_state = LocationState()
        location_state.location_context = LocationContext(
            extent="diffuse",
            symmetry="symmetric"
        )

        result = self.engine.determine_syndrome(findings, location_state)

        self.assertEqual(result.primary_syndrome, "diffuse_fibrotic_syndrome")
        self.assertGreater(result.confidence, 0.6)

        # Check ILD discriminators ALLOWED
        self.assertIn("air_trapping", result.allowed_question_domains)
        self.assertIn("subpleural_sparing", result.allowed_question_domains)
        self.assertIn("mosaic_attenuation", result.allowed_question_domains)

        # Check OP discriminators SUPPRESSED
        self.assertIn("cavity", result.suppressed_features)
        self.assertIn("halo", result.suppressed_features)

    def test_airway_centered_syndrome_detection(self):
        """
        Test detection of airway-centered syndrome.

        Requirements:
        - centrilobular_nodules (required)
        - Supporting: tree_in_bud, air_trapping, bronchial_wall
        """
        findings = {"centrilobular_nodules", "tree_in_bud", "air_trapping"}

        result = self.engine.determine_syndrome(findings, None)

        self.assertEqual(result.primary_syndrome, "airway_centered_syndrome")
        self.assertGreater(result.confidence, 0.6)

        # Verify constraints
        self.assertIn("tree_in_bud", result.allowed_question_domains)
        self.assertIn("air_trapping", result.allowed_question_domains)

    def test_no_syndrome_detected_minimal_findings(self):
        """Test that minimal findings don't trigger false syndrome detection."""
        findings = {"ground_glass_predominance"}

        result = self.engine.determine_syndrome(findings, None)

        # GGO alone shouldn't trigger any syndrome (missing consolidation for LIS)
        self.assertIsNone(result.primary_syndrome)
        self.assertEqual(result.confidence, 0.0)


class TestSyndromeConstraintsInQuestionSelection(unittest.TestCase):
    """Test that QuestionEngine respects syndrome constraints."""

    def setUp(self):
        """Initialize workflow."""
        self.workflow = WorkflowEngine()

    def test_localized_inflammatory_blocks_ild_discriminators(self):
        """
        Test Scenario A from spec:

        Findings: ground_glass, focal, unilateral, consolidation
        Expected: localized_inflammatory_syndrome
        Forbidden: air_trapping, mosaic, subpleural_sparing (ILD discriminators)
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

        # Get syndrome info
        syndrome_info = result.get("syndrome_formation", {})
        self.assertEqual(
            syndrome_info.get("primary_syndrome"),
            "localized_inflammatory_syndrome"
        )

        # Get next question
        next_question = result.get("next_question", {})
        target_feature = next_question.get("target_feature")

        # Assert next question is NOT an ILD discriminator
        forbidden_features = {
            "air_trapping",
            "mosaic_attenuation",
            "subpleural_sparing",
            "centrilobular_nodules"
        }
        self.assertNotIn(
            target_feature, forbidden_features,
            f"Next question {target_feature} is forbidden for {syndrome_info.get('primary_syndrome')}"
        )

    def test_diffuse_fibrotic_allows_ild_discriminators(self):
        """
        Test Scenario B from spec:

        Findings: reticulation, traction, honeycombing, bilateral
        Expected: diffuse_fibrotic_syndrome
        Allowed: air_trapping, subpleural_sparing (ILD discriminators)
        """
        location_state = LocationState()
        location_state.location_context = LocationContext(
            extent="diffuse",
            symmetry="symmetric"
        )
        location_state.answered_fields = {
            "laterality", "cranio_caudal", "axial_distribution", "extent", "symmetry"
        }

        findings = {
            "reticulation",
            "traction_bronchiectasis",
            "honeycombing",
            "bilateral_symmetric"
        }
        result = self.workflow.execute_workflow(findings, location_state=location_state)

        # Get syndrome info
        syndrome_info = result.get("syndrome_formation", {})
        self.assertEqual(
            syndrome_info.get("primary_syndrome"),
            "diffuse_fibrotic_syndrome"
        )

        # Verify allowed question domains include ILD discriminators
        allowed_domains = syndrome_info.get("allowed_question_domains", [])
        self.assertIn("air_trapping", allowed_domains)
        self.assertIn("subpleural_sparing", allowed_domains)
        self.assertIn("mosaic_attenuation", allowed_domains)

    def test_airway_centered_syndrome_constraints(self):
        """
        Test Scenario C from spec:

        Findings: tree_in_bud, centrilobular_nodules
        Expected: airway_centered_syndrome
        """
        location_state = LocationState()
        location_state.answered_fields = {
            "laterality", "cranio_caudal", "axial_distribution", "extent", "symmetry"
        }

        findings = {"tree_in_bud", "centrilobular_nodules"}
        result = self.workflow.execute_workflow(findings, location_state=location_state)

        # Get syndrome info
        syndrome_info = result.get("syndrome_formation", {})
        self.assertEqual(
            syndrome_info.get("primary_syndrome"),
            "airway_centered_syndrome"
        )

        # Verify no cavity/honeycombing in allowed domains (suppressed for this syndrome)
        suppressed_features = syndrome_info.get("suppressed_features", [])
        self.assertIn("honeycombing", suppressed_features)
        self.assertIn("cavity", suppressed_features)


class TestSyndromeMultipleSecondaryDetection(unittest.TestCase):
    """Test detection of secondary syndromes."""

    def setUp(self):
        """Initialize engine."""
        self.engine = SyndromeFormationEngine()

    def test_secondary_syndromes_listed(self):
        """Test that secondary syndromes are identified when available."""
        findings = {
            "ground_glass_predominance",
            "consolidation",
            "tree_in_bud",
            "centrilobular_nodules"
        }

        location_state = LocationState()
        location_state.location_context = LocationContext(
            extent="focal",
            symmetry="asymmetric"
        )

        result = self.engine.determine_syndrome(findings, location_state)

        # Primary should be identified
        self.assertIsNotNone(result.primary_syndrome)

        # Secondary syndromes may be present if findings support multiple syndromes
        self.assertIsInstance(result.secondary_syndromes, list)


class TestSyndromeFormationIntegration(unittest.TestCase):
    """Integration tests for syndrome formation in complete workflow."""

    def setUp(self):
        """Initialize workflow."""
        self.workflow = WorkflowEngine()

    def test_syndrome_persists_across_findings(self):
        """
        Test that syndrome stays consistent as findings are added.

        Scenario: Start with GGO + consolidation → should remain localized_inflammatory
        as more findings are added.
        """
        location_state = LocationState()
        location_state.location_context = LocationContext(
            extent="focal",
            symmetry="asymmetric"
        )
        location_state.answered_fields = {
            "laterality", "cranio_caudal", "axial_distribution", "extent", "symmetry"
        }

        # Start with basic OP pattern
        findings_1 = {"ground_glass_predominance", "consolidation"}
        result_1 = self.workflow.execute_workflow(findings_1, location_state=location_state)
        syndrome_1 = result_1.get("syndrome_formation", {}).get("primary_syndrome")

        # Add more findings
        findings_2 = findings_1 | {"air_bronchogram", "halo"}
        result_2 = self.workflow.execute_workflow(findings_2, location_state=location_state)
        syndrome_2 = result_2.get("syndrome_formation", {}).get("primary_syndrome")

        # Syndrome should remain consistent
        self.assertEqual(syndrome_1, "localized_inflammatory_syndrome")
        self.assertEqual(syndrome_2, "localized_inflammatory_syndrome")

    def test_syndrome_output_in_api_response(self):
        """Verify syndrome_formation dict is included in workflow result."""
        findings = {"ground_glass_predominance", "consolidation"}

        location_state = LocationState()
        location_state.location_context = LocationContext(extent="focal")
        location_state.answered_fields = {"extent"}

        result = self.workflow.execute_workflow(findings, location_state=location_state)

        # Check syndrome_formation in result
        self.assertIn("syndrome_formation", result)
        syndrome_data = result["syndrome_formation"]

        # Verify required keys
        self.assertIn("primary_syndrome", syndrome_data)
        self.assertIn("secondary_syndromes", syndrome_data)
        self.assertIn("confidence", syndrome_data)
        self.assertIn("allowed_question_domains", syndrome_data)
        self.assertIn("suppressed_features", syndrome_data)


if __name__ == "__main__":
    unittest.main()
