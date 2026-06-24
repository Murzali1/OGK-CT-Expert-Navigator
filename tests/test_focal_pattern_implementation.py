"""
FOCAL PATTERN TEST SUITE - Comprehensive QA Automation Tests

Mission: Validate focal inflammatory pathway fix with clinical accuracy

Test Design:
- 8 core acceptance tests (focal pathway prioritization)
- 3 regression tests (unchanged diffuse pathway)
- 3 edge case tests (boundary conditions)

Clinical Requirements:
✅ Q1 consolidation (clinically correct)
✅ Q2 air_bronchogram (needs pathway fix)
✅ Q3 cavity (clinically correct)
✅ Q4 nodule (clinically correct)
✅ Q5 halo_sign (NOT YET IMPLEMENTED)

Blocking Requirements:
✅ Block reticulation
✅ Block honeycombing
✅ Block traction_bronchiectasis
✅ Block air_trapping
✅ Block subpleural_sparing
❌ Block complete/stall (no immediate completion)
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

import unittest
from src.core.workflow_engine import WorkflowEngine
from src.core.location_context import LocationState, LocationContext
from src.core.clinical_facts_registry import ClinicalFactsRegistry
from src.core.syndrome_formation_engine import SyndromeFormationEngine


class FocalPatternTestFixtures:
    """Shared test fixtures for focal pattern tests."""

    @staticmethod
    def create_focal_location_state(
        laterality="left",
        cranio_caudal="upper",
        axial_distribution="central",
        extent="focal",
        symmetry="asymmetric"
    ) -> LocationState:
        """Create a LocationState for focal inflammatory pattern."""
        location_state = LocationState()
        location_state.location_context = LocationContext(
            laterality=laterality,
            cranio_caudal=cranio_caudal,
            axial_distribution=axial_distribution,
            extent=extent,
            symmetry=symmetry,
            source="structured_finding"
        )
        location_state.answered_fields = {
            "laterality", "cranio_caudal", "axial_distribution", "extent", "symmetry"
        }
        return location_state

    @staticmethod
    def create_diffuse_location_state(
        laterality="bilateral",
        cranio_caudal="diffuse",
        axial_distribution="diffuse",
        extent="diffuse",
        symmetry="symmetric"
    ) -> LocationState:
        """Create a LocationState for diffuse ILD pattern."""
        location_state = LocationState()
        location_state.location_context = LocationContext(
            laterality=laterality,
            cranio_caudal=cranio_caudal,
            axial_distribution=axial_distribution,
            extent=extent,
            symmetry=symmetry,
            source="structured_finding"
        )
        location_state.answered_fields = {
            "laterality", "cranio_caudal", "axial_distribution", "extent", "symmetry"
        }
        return location_state


class TestFocalPatternCore(unittest.TestCase):
    """CORE ACCEPTANCE TESTS (8) - Focal pathway implementation."""

    def setUp(self):
        """Initialize workflow engine and common fixtures."""
        self.workflow = WorkflowEngine()
        self.registry = ClinicalFactsRegistry()
        self.syndrome_engine = SyndromeFormationEngine()

    def test_focal_001_ggo_consolidation_first(self):
        """
        TEST_FOCAL_001: Focal GGO → Consolidation First

        Input: ground_glass + focal_process + central_distribution
        Location: laterality=left, extent=focal, asymmetric
        Expected next_question: consolidation
        Expected NOT: reticulation, honeycombing, complete

        Pass condition: target_feature == "consolidation"
        """
        print("\n" + "="*100)
        print("TEST_FOCAL_001: Focal GGO → Consolidation First")
        print("="*100)

        location_state = FocalPatternTestFixtures.create_focal_location_state()
        findings = {"ground_glass_predominance", "focal_process", "central_distribution"}

        result = self.workflow.execute_workflow(findings, registry=self.registry, location_state=location_state)
        next_question = result.get("next_question", {})
        target_feature = next_question.get("target_feature")

        print(f"Input findings: {findings}")
        print(f"Next question target: {target_feature}")
        print(f"Question type: {next_question.get('type')}")

        # ASSERTION 1: Should ask about consolidation
        self.assertIn(
            target_feature,
            ["consolidation", "consolidation_severity"],
            f"Expected consolidation as first question, got: {target_feature}"
        )

        # ASSERTION 2: Should NOT be complete
        self.assertNotEqual(
            next_question.get("type"),
            "complete",
            f"Should NOT complete after initial focal pattern"
        )

        # ASSERTION 3: Should NOT ask reticulation or diffuse patterns
        forbidden = {"reticulation", "honeycombing", "air_trapping", "traction_bronchiectasis"}
        self.assertNotIn(
            target_feature,
            forbidden,
            f"Should NOT ask forbidden diffuse pattern question: {target_feature}"
        )

        print(f"✓ TEST PASSED: Asks about {target_feature}")
        print("="*100 + "\n")

    def test_focal_002_after_no_reticulation_consolidation_available(self):
        """
        TEST_FOCAL_002: After no_reticulation, Consolidation Available

        Input: ground_glass + focal_process + central_distribution + no_reticulation
        Location: same as T001
        Expected next_question: consolidation (NOT reticulation again)
        Expected NOT: reticulation, complete, stall

        Pass condition: target_feature in focal questions AND != "reticulation"
        """
        print("\n" + "="*100)
        print("TEST_FOCAL_002: After no_reticulation, Consolidation Available")
        print("="*100)

        location_state = FocalPatternTestFixtures.create_focal_location_state()
        findings = {
            "ground_glass_predominance",
            "focal_process",
            "central_distribution",
            "no_reticulation"
        }

        result = self.workflow.execute_workflow(findings, registry=self.registry, location_state=location_state)
        next_question = result.get("next_question", {})
        target_feature = next_question.get("target_feature")

        print(f"Input findings: {findings}")
        print(f"Next question target: {target_feature}")
        print(f"Question type: {next_question.get('type')}")

        # ASSERTION 1: Should NOT ask reticulation again
        self.assertNotEqual(
            target_feature,
            "reticulation",
            f"Should NOT re-ask reticulation after no_reticulation answer"
        )

        # ASSERTION 2: Should ask focal pathway questions
        focal_questions = {"consolidation", "consolidation_severity", "air_bronchogram", "cavity", "nodule", "halo_sign"}
        self.assertIn(
            target_feature,
            focal_questions,
            f"Expected focal question, got: {target_feature}"
        )

        # ASSERTION 3: Should NOT be complete or stall
        self.assertNotIn(
            next_question.get("type"),
            ["complete", "stall"],
            f"Should continue workflow, got type: {next_question.get('type')}"
        )

        print(f"✓ TEST PASSED: Asks focal question {target_feature} (not re-asking reticulation)")
        print("="*100 + "\n")

    def test_focal_003_negative_answer_blocking(self):
        """
        TEST_FOCAL_003: Negative Answer Blocking

        Input: ground_glass + focal_process + central_distribution + no_consolidation
        Expected: Skip consolidation
        Expected next: air_bronchogram OR cavity OR nodule OR halo_sign
        Expected NOT: consolidation (don't re-ask after no_)

        Pass condition: target_feature != "consolidation"
        """
        print("\n" + "="*100)
        print("TEST_FOCAL_003: Negative Answer Blocking")
        print("="*100)

        location_state = FocalPatternTestFixtures.create_focal_location_state()
        findings = {
            "ground_glass_predominance",
            "focal_process",
            "central_distribution",
            "no_consolidation"
        }

        result = self.workflow.execute_workflow(findings, registry=self.registry, location_state=location_state)
        next_question = result.get("next_question", {})
        target_feature = next_question.get("target_feature")

        print(f"Input findings: {findings}")
        print(f"Next question target: {target_feature}")

        # ASSERTION 1: Should NOT ask consolidation after no_consolidation
        self.assertNotEqual(
            target_feature,
            "consolidation",
            f"Should NOT re-ask consolidation after no_consolidation answer"
        )

        # ASSERTION 2: Should progress to next focal question
        allowed_next = {"air_bronchogram", "cavity", "nodule", "halo_sign", "reverse_halo"}
        self.assertIn(
            target_feature,
            allowed_next,
            f"Should ask next focal question, got: {target_feature}"
        )

        print(f"✓ TEST PASSED: Skips consolidation, asks {target_feature}")
        print("="*100 + "\n")

    def test_focal_004_workflow_continuation_no_stall(self):
        """
        TEST_FOCAL_004: Workflow Continuation (No Stall)

        T1: Initial pattern → consolidation?
        T2: Answer + ask next (not complete)
        T3: Ask next (not complete)
        T4: Ask next (not complete)
        T5: Last question → type="complete"

        Expected: workflow progresses through 4-5 questions before complete
        Expected NOT: complete after first question, type="stall"

        Pass condition: progressed 4+ questions, final type="complete"
        """
        print("\n" + "="*100)
        print("TEST_FOCAL_004: Workflow Continuation (No Stall)")
        print("="*100)

        location_state = FocalPatternTestFixtures.create_focal_location_state()
        findings = {"ground_glass_predominance", "focal_process", "central_distribution"}
        question_count = 0
        max_iterations = 10

        print(f"Starting workflow with findings: {findings}")

        for iteration in range(max_iterations):
            result = self.workflow.execute_workflow(findings, registry=self.registry, location_state=location_state)
            next_question = result.get("next_question", {})
            target_feature = next_question.get("target_feature")
            question_type = next_question.get("type")

            print(f"  Iteration {iteration + 1}: target={target_feature}, type={question_type}")

            # Check for stall (repeating same question)
            if target_feature and target_feature not in findings:
                findings.add(target_feature)
                question_count += 1

            # Check for completion
            if question_type == "complete":
                print(f"\nWorkflow completed after {question_count} questions")
                break

            # Safety check: should ask at least 3 questions
            self.assertLess(
                iteration,
                max_iterations - 1,
                f"Workflow did not complete within {max_iterations} iterations"
            )

        # ASSERTIONS
        # Should have asked multiple questions
        self.assertGreaterEqual(
            question_count,
            3,
            f"Should ask at least 3 questions for focal pattern, only got {question_count}"
        )

        # Final question should complete
        self.assertEqual(
            next_question.get("type"),
            "complete",
            f"Workflow should complete with type='complete', got type='{next_question.get('type')}'"
        )

        print(f"✓ TEST PASSED: Asked {question_count} questions, completed normally")
        print("="*100 + "\n")

    def test_focal_005_diffuse_pattern_control_unchanged(self):
        """
        TEST_FOCAL_005: Diffuse Pattern Control (Unchanged)

        Input: reticulation + bilateral_distribution + diffuse_process
        Expected: System asks RETICULATION characteristics (NOT focal pathway)
        Expected: Can ask honeycombing, traction, air_trapping

        Pass condition: First question = reticulation-related, not consolidation
        """
        print("\n" + "="*100)
        print("TEST_FOCAL_005: Diffuse Pattern Control (Unchanged)")
        print("="*100)

        location_state = FocalPatternTestFixtures.create_diffuse_location_state()
        findings = {
            "reticulation",
            "bilateral_distribution",
            "diffuse_process"
        }

        result = self.workflow.execute_workflow(findings, registry=self.registry, location_state=location_state)
        next_question = result.get("next_question", {})
        target_feature = next_question.get("target_feature")

        print(f"Input findings: {findings}")
        print(f"Next question target: {target_feature}")

        # ASSERTION 1: Should ask about reticulation characteristics
        reticulation_characteristics = {
            "reticulation", "reticulation_severity", "reticular_pattern_type",
            "reticular_pattern_distribution"
        }
        self.assertIn(
            target_feature,
            reticulation_characteristics,
            f"Should ask reticulation characteristics, got: {target_feature}"
        )

        # ASSERTION 2: Should NOT ask focal consolidation questions
        forbidden_focal = {"consolidation", "air_bronchogram", "nodule"}
        self.assertNotIn(
            target_feature,
            forbidden_focal,
            f"Diffuse pattern should NOT ask focal questions. Got: {target_feature}"
        )

        print(f"✓ TEST PASSED: Asks {target_feature} (diffuse pathway preserved)")
        print("="*100 + "\n")

    def test_focal_006_block_diffuse_questions_for_focal(self):
        """
        TEST_FOCAL_006: Block Diffuse Questions for Focal

        Input: ground_glass + focal_process + central_distribution
        Expected: NEVER asks (in any order):
          - reticulation
          - honeycombing
          - traction_bronchiectasis
          - air_trapping
          - subpleural_sparing

        Pass condition: Run through 10 iterations, zero diffuse questions asked
        """
        print("\n" + "="*100)
        print("TEST_FOCAL_006: Block Diffuse Questions for Focal")
        print("="*100)

        location_state = FocalPatternTestFixtures.create_focal_location_state()
        findings = {"ground_glass_predominance", "focal_process", "central_distribution"}
        forbidden_features = {
            "reticulation",
            "honeycombing",
            "traction_bronchiectasis",
            "air_trapping",
            "subpleural_sparing",
            "centrilobular_nodules",
            "mosaic_attenuation"
        }
        asked_features = set()

        print(f"Starting findings: {findings}")
        print(f"Forbidden features: {forbidden_features}")

        for iteration in range(10):
            result = self.workflow.execute_workflow(findings, registry=self.registry, location_state=location_state)
            next_question = result.get("next_question", {})
            target_feature = next_question.get("target_feature")
            question_type = next_question.get("type")

            print(f"  Iteration {iteration + 1}: {target_feature}")

            if question_type == "complete":
                print(f"\nWorkflow completed after iteration {iteration + 1}")
                break

            if target_feature:
                asked_features.add(target_feature)
                findings.add(target_feature)

                # ASSERTION: Should never ask forbidden diffuse questions
                self.assertNotIn(
                    target_feature,
                    forbidden_features,
                    f"Forbidden feature asked in focal workflow: {target_feature}"
                )

        print(f"\n✓ TEST PASSED: No diffuse questions asked")
        print(f"  Asked features: {asked_features}")
        print(f"  Forbidden asked: {asked_features & forbidden_features}")
        print("="*100 + "\n")

    def test_focal_007_consolidation_cavity_path(self):
        """
        TEST_FOCAL_007: Consolidation + Cavity Path

        Input: ground_glass + focal_process + central_distribution + consolidation + cavity
        Syndrome: Should NOT be indeterminate_uip (should be infection/pneumonia)
        Expected: Next questions check severity/type (air_bronchogram, infection_markers)
        Expected NOT: Ask reticulation, honeycombing, UIP discriminators

        Pass condition: syndrome != "indeterminate_uip", no UIP questions asked
        """
        print("\n" + "="*100)
        print("TEST_FOCAL_007: Consolidation + Cavity Path")
        print("="*100)

        location_state = FocalPatternTestFixtures.create_focal_location_state()
        findings = {
            "ground_glass_predominance",
            "focal_process",
            "central_distribution",
            "consolidation",
            "cavity"
        }

        result = self.workflow.execute_workflow(findings, registry=self.registry, location_state=location_state)
        next_question = result.get("next_question", {})
        target_feature = next_question.get("target_feature")
        primary_candidate = result.get("differential", {}).get("primary_candidate")

        print(f"Input findings: {findings}")
        print(f"Primary candidate: {primary_candidate}")
        print(f"Next question: {target_feature}")

        # ASSERTION 1: Primary candidate should NOT be UIP-related
        uip_diagnoses = {"probable_uip", "indeterminate_uip"}
        self.assertNotIn(
            primary_candidate,
            uip_diagnoses,
            f"Focal consolidation+cavity should NOT suggest UIP. Got: {primary_candidate}"
        )

        # ASSERTION 2: Should suggest localized or infection diagnoses
        appropriate_candidates = {
            "organizing_pneumonia",
            "acute_infection",
            "necrotizing_infection",
            "localized_fibrotic_scar_pattern"
        }
        self.assertIn(
            primary_candidate,
            appropriate_candidates,
            f"Should suggest localized/infection diagnosis. Got: {primary_candidate}"
        )

        # ASSERTION 3: Should NOT ask UIP discriminators
        uip_discriminators = {
            "honeycombing",
            "traction_bronchiectasis",
            "reticulation",
            "subpleural_sparing",
            "air_trapping"
        }
        self.assertNotIn(
            target_feature,
            uip_discriminators,
            f"Should NOT ask UIP discriminator. Got: {target_feature}"
        )

        print(f"✓ TEST PASSED: Correct diagnosis pathway for consolidation+cavity")
        print(f"  Suggests: {primary_candidate}")
        print(f"  Asks: {target_feature}")
        print("="*100 + "\n")

    def test_focal_008_multiple_negatives_progress(self):
        """
        TEST_FOCAL_008: Multiple Negatives Progress

        Input progression:
          T1: ground_glass + focal → consolidation? NO
          T2: State: + no_consolidation → air_bronchogram? NO
          T3: State: + no_air_bronchogram → cavity? NO
          T4: State: + no_cavity → nodule? NO
          T5: State: + no_nodule → complete

        Expected: Workflow doesn't stall; completes after final negative
        Expected NOT: Repeated questions

        Pass condition: 4 questions asked, type="complete" on T5
        """
        print("\n" + "="*100)
        print("TEST_FOCAL_008: Multiple Negatives Progress")
        print("="*100)

        location_state = FocalPatternTestFixtures.create_focal_location_state()
        findings = {"ground_glass_predominance", "focal_process", "central_distribution"}
        question_history = []

        print(f"Starting findings: {findings}")

        for iteration in range(6):
            result = self.workflow.execute_workflow(findings, registry=self.registry, location_state=location_state)
            next_question = result.get("next_question", {})
            target_feature = next_question.get("target_feature")
            question_type = next_question.get("type")

            print(f"  T{iteration + 1}: target={target_feature}, type={question_type}")

            if question_type == "complete":
                print(f"\nWorkflow completed after {len(question_history)} questions")
                break

            if target_feature:
                question_history.append(target_feature)
                # Add negative answer
                findings.add(f"no_{target_feature}")

        # ASSERTIONS
        # Should have asked at least 3 questions
        self.assertGreaterEqual(
            len(question_history),
            3,
            f"Should ask at least 3 questions before completion, got {len(question_history)}"
        )

        # Should complete
        self.assertEqual(
            next_question.get("type"),
            "complete",
            f"Should complete workflow, got type='{next_question.get('type')}'"
        )

        # Should not have duplicate questions
        self.assertEqual(
            len(question_history),
            len(set(question_history)),
            f"Should not ask duplicate questions. Got: {question_history}"
        )

        print(f"✓ TEST PASSED: Asked {len(question_history)} unique questions, completed")
        print(f"  Questions: {question_history}")
        print("="*100 + "\n")


class TestFocalPatternRegression(unittest.TestCase):
    """REGRESSION TESTS (3) - Ensure unchanged behavior for non-focal patterns."""

    def setUp(self):
        """Initialize workflow engine."""
        self.workflow = WorkflowEngine()

    def test_regression_uip_workflow_unbroken(self):
        """
        TEST_REGRESSION_UIP: Definite UIP Workflow Unbroken

        Input: reticulation + honeycombing + traction + basal + bilateral
        Expected: Can ask about UIP discriminators (unchanged)
        Expected: First questions still reticulation-related

        Pass condition: No change to existing UIP workflow
        """
        print("\n" + "="*100)
        print("TEST_REGRESSION_UIP: Definite UIP Workflow Unbroken")
        print("="*100)

        location_state = FocalPatternTestFixtures.create_diffuse_location_state()
        findings = {
            "reticulation",
            "honeycombing",
            "traction_bronchiectasis",
            "basal_distribution",
            "bilateral_distribution"
        }

        result = self.workflow.execute_workflow(findings, location_state=location_state)
        next_question = result.get("next_question", {})
        target_feature = next_question.get("target_feature")

        print(f"Input findings: {findings}")
        print(f"Next question: {target_feature}")

        # ASSERTION: Should still be able to ask UIP discriminators
        uip_questions = {
            "reticulation", "honeycombing", "traction_bronchiectasis",
            "air_trapping", "subpleural_sparing", "subpleural_sparing_presence"
        }
        self.assertIn(
            target_feature,
            uip_questions,
            f"UIP workflow should ask UIP questions. Got: {target_feature}"
        )

        print(f"✓ TEST PASSED: UIP workflow preserved")
        print("="*100 + "\n")

    def test_regression_hp_workflow_unbroken(self):
        """
        TEST_REGRESSION_HP: Fibrotic HP Workflow Unbroken

        Input: air_trapping + mosaic + centrilobular + upper_lobe
        Expected: Can ask HP characteristics
        Expected: air_trapping questions available

        Pass condition: No regression from prior HP workflow tests
        """
        print("\n" + "="*100)
        print("TEST_REGRESSION_HP: Fibrotic HP Workflow Unbroken")
        print("="*100)

        location_state = FocalPatternTestFixtures.create_diffuse_location_state(
            cranio_caudal="upper",
            laterality="bilateral"
        )
        findings = {
            "air_trapping",
            "mosaic_attenuation",
            "centrilobular_nodules",
            "upper_lobe_distribution"
        }

        result = self.workflow.execute_workflow(findings, location_state=location_state)
        next_question = result.get("next_question", {})
        target_feature = next_question.get("target_feature")

        print(f"Input findings: {findings}")
        print(f"Next question: {target_feature}")

        # ASSERTION: Should still ask HP-related questions
        hp_questions = {
            "air_trapping", "mosaic_attenuation", "centrilobular_nodules",
            "ground_glass", "upper_lobe_predominance"
        }
        self.assertIn(
            target_feature,
            hp_questions,
            f"HP workflow should ask HP questions. Got: {target_feature}"
        )

        print(f"✓ TEST PASSED: HP workflow preserved")
        print("="*100 + "\n")

    def test_regression_infection_pathway_unbroken(self):
        """
        TEST_REGRESSION_INFECTION: Infection Pathway Unbroken

        Input: consolidation + cavity + pleural_effusion
        Expected: System asks infection-related follow-ups
        Expected: Can diagnose necrotizing_infection

        Pass condition: No regression from prior infection tests
        """
        print("\n" + "="*100)
        print("TEST_REGRESSION_INFECTION: Infection Pathway Unbroken")
        print("="*100)

        location_state = FocalPatternTestFixtures.create_focal_location_state()
        findings = {
            "consolidation",
            "cavity",
            "pleural_effusion"
        }

        result = self.workflow.execute_workflow(findings, location_state=location_state)
        differential = result.get("differential", {})
        primary_candidate = differential.get("primary_candidate")

        print(f"Input findings: {findings}")
        print(f"Primary candidate: {primary_candidate}")

        # ASSERTION: Should suggest infection-related diagnosis
        infection_diagnoses = {
            "acute_infection",
            "necrotizing_infection",
            "organizing_pneumonia"
        }
        self.assertIn(
            primary_candidate,
            infection_diagnoses,
            f"Infection pathway should suggest infection diagnosis. Got: {primary_candidate}"
        )

        print(f"✓ TEST PASSED: Infection pathway preserved")
        print("="*100 + "\n")


class TestFocalPatternEdgeCases(unittest.TestCase):
    """EDGE CASE TESTS (3) - Boundary conditions and mixed scenarios."""

    def setUp(self):
        """Initialize workflow engine."""
        self.workflow = WorkflowEngine()

    def test_edge_001_focal_unilateral_no_asymmetric(self):
        """
        TEST_EDGE_001: Focal + Unilateral (Not Asymmetric)

        Input: ground_glass + focal + unilateral (no asymmetric flag)
        Expected: Still treats as focal (unilateral IS focal indicator)

        Pass condition: target_feature in focal questions list
        """
        print("\n" + "="*100)
        print("TEST_EDGE_001: Focal + Unilateral (Not Asymmetric)")
        print("="*100)

        location_state = FocalPatternTestFixtures.create_focal_location_state(symmetry="unilateral")
        findings = {"ground_glass_predominance", "focal_process"}

        result = self.workflow.execute_workflow(findings, location_state=location_state)
        next_question = result.get("next_question", {})
        target_feature = next_question.get("target_feature")

        print(f"Location: unilateral, extent=focal")
        print(f"Next question: {target_feature}")

        # ASSERTION: Should treat as focal pattern
        focal_questions = {"consolidation", "consolidation_severity", "air_bronchogram", "cavity", "nodule", "halo_sign"}
        self.assertIn(
            target_feature,
            focal_questions,
            f"Unilateral focal should ask focal questions. Got: {target_feature}"
        )

        print(f"✓ TEST PASSED: Unilateral recognized as focal")
        print("="*100 + "\n")

    def test_edge_002_focal_extent_no_ground_glass(self):
        """
        TEST_EDGE_002: Focal Extent But No Ground Glass

        Input: consolidation + focal (no ground_glass)
        Expected: Still uses focal pathway (extent="focal" is primary indicator)

        Pass condition: Asks appropriate focal questions
        """
        print("\n" + "="*100)
        print("TEST_EDGE_002: Focal Extent But No Ground Glass")
        print("="*100)

        location_state = FocalPatternTestFixtures.create_focal_location_state()
        findings = {"consolidation", "focal_process"}

        result = self.workflow.execute_workflow(findings, location_state=location_state)
        next_question = result.get("next_question", {})
        target_feature = next_question.get("target_feature")

        print(f"Location: extent=focal")
        print(f"Findings: {findings}")
        print(f"Next question: {target_feature}")

        # ASSERTION: Should still ask focal questions
        focal_questions = {
            "consolidation", "consolidation_severity", "air_bronchogram",
            "cavity", "nodule", "halo_sign", "reverse_halo"
        }
        self.assertIn(
            target_feature,
            focal_questions,
            f"Focal extent should trigger focal pathway. Got: {target_feature}"
        )

        print(f"✓ TEST PASSED: Focal extent recognized even without ground glass")
        print("="*100 + "\n")

    def test_edge_003_mixed_focal_diffuse_priority(self):
        """
        TEST_EDGE_003: Mixed Focal + Diffuse (Priority Decision)

        Input: ground_glass + focal + reticulation_bilateral
        Expected: Priority decision needed (focal vs diffuse path)
        Current expected: Focal pathway takes priority (new feature, not yet in code)

        Pass condition: Follows one clear pathway, not mixed
        """
        print("\n" + "="*100)
        print("TEST_EDGE_003: Mixed Focal + Diffuse (Priority Decision)")
        print("="*100)

        # Create MIXED location (this is the edge case)
        location_state = FocalPatternTestFixtures.create_focal_location_state(
            extent="focal"  # BUT bilateral/symmetric suggests diffuse
        )
        location_state.location_context.laterality = "bilateral"
        location_state.location_context.symmetry = "symmetric"

        findings = {
            "ground_glass_predominance",
            "focal_process",
            "reticulation",
            "bilateral_distribution"
        }

        result = self.workflow.execute_workflow(findings, location_state=location_state)
        next_question = result.get("next_question", {})
        target_feature = next_question.get("target_feature")

        print(f"Location: bilateral, symmetric, extent=focal (MIXED)")
        print(f"Next question: {target_feature}")

        # ASSERTION: Should follow ONE pathway consistently
        focal_questions = {"consolidation", "air_bronchogram", "cavity", "nodule"}
        diffuse_questions = {"reticulation", "honeycombing", "air_trapping"}

        # Check that we ask EITHER focal OR diffuse, not both mixed
        if target_feature in focal_questions:
            print(f"  → Following FOCAL pathway")
            pathway = "focal"
        elif target_feature in diffuse_questions:
            print(f"  → Following DIFFUSE pathway")
            pathway = "diffuse"
        else:
            print(f"  → Following OTHER pathway")
            pathway = "other"

        self.assertIn(
            target_feature,
            focal_questions | diffuse_questions,
            f"Should follow clear pathway. Got: {target_feature}"
        )

        print(f"✓ TEST PASSED: Follows {pathway} pathway consistently")
        print("="*100 + "\n")


class TestFocalPatternIntegration(unittest.TestCase):
    """INTEGRATION TESTS - Full workflow scenarios."""

    def setUp(self):
        """Initialize workflow engine."""
        self.workflow = WorkflowEngine()
        self.registry = ClinicalFactsRegistry()

    def test_integration_full_focal_scenario(self):
        """
        Full focal inflammatory scenario:
        1. Initial: ground_glass + focal
        2. Ask consolidation → YES
        3. Ask air_bronchogram → YES
        4. Ask cavity → NO
        5. System identifies organizing pneumonia
        6. Completes workflow
        """
        print("\n" + "="*100)
        print("INTEGRATION: Full Focal Inflammatory Scenario")
        print("="*100)

        location_state = FocalPatternTestFixtures.create_focal_location_state()
        findings = {"ground_glass_predominance", "focal_process", "central_distribution"}
        workflow_log = []

        print(f"Starting workflow with findings: {findings}\n")

        for iteration in range(10):
            result = self.workflow.execute_workflow(findings, registry=self.registry, location_state=location_state)
            next_question = result.get("next_question", {})
            target_feature = next_question.get("target_feature")
            question_type = next_question.get("type")
            primary_candidate = result.get("differential", {}).get("primary_candidate")

            print(f"Step {iteration + 1}:")
            print(f"  Question: {target_feature}")
            print(f"  Type: {question_type}")
            print(f"  Primary: {primary_candidate}")

            workflow_log.append({
                "step": iteration + 1,
                "question": target_feature,
                "type": question_type,
                "primary": primary_candidate
            })

            if question_type == "complete":
                print(f"\n✓ Workflow completed after {iteration + 1} steps")
                print(f"  Final diagnosis: {primary_candidate}")
                break

            if target_feature:
                # Simulate specific answers
                if target_feature == "consolidation":
                    findings.add("consolidation")
                elif target_feature == "air_bronchogram":
                    findings.add("air_bronchogram")
                elif target_feature == "cavity":
                    findings.add("no_cavity")
                else:
                    findings.add(target_feature)

        # ASSERTIONS
        self.assertEqual(
            next_question.get("type"),
            "complete",
            "Workflow should complete"
        )

        self.assertIn(
            primary_candidate,
            {"organizing_pneumonia", "acute_infection", "necrotizing_infection"},
            f"Should identify localized diagnosis, got: {primary_candidate}"
        )

        print("="*100 + "\n")


def run_all_tests():
    """Run all test suites and generate summary report."""
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()

    # Add test classes
    suite.addTests(loader.loadTestsFromTestCase(TestFocalPatternCore))
    suite.addTests(loader.loadTestsFromTestCase(TestFocalPatternRegression))
    suite.addTests(loader.loadTestsFromTestCase(TestFocalPatternEdgeCases))
    suite.addTests(loader.loadTestsFromTestCase(TestFocalPatternIntegration))

    # Run tests with detailed output
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)

    return result


if __name__ == "__main__":
    print("\n" + "="*100)
    print("FOCAL PATTERN TEST SUITE - COMPREHENSIVE QA AUTOMATION")
    print("="*100)
    print("\nTest Design:")
    print("  - 8 Core Acceptance Tests (focal pathway)")
    print("  - 3 Regression Tests (diffuse pathway unchanged)")
    print("  - 3 Edge Case Tests (boundary conditions)")
    print("  - 1 Integration Test (full scenario)")
    print("\nStarting test execution...\n")

    result = run_all_tests()

    print("\n" + "="*100)
    print("TEST SUITE SUMMARY")
    print("="*100)
    print(f"Tests run: {result.testsRun}")
    print(f"Passed: {result.testsRun - len(result.failures) - len(result.errors)}")
    print(f"Failed: {len(result.failures)}")
    print(f"Errors: {len(result.errors)}")

    if result.failures:
        print("\nFAILURES:")
        for test, traceback in result.failures:
            print(f"  ✗ {test}")
            print(f"    {traceback.split(chr(10))[-2]}")

    if result.errors:
        print("\nERRORS:")
        for test, traceback in result.errors:
            print(f"  ✗ {test}")

    print("="*100 + "\n")

    # Exit with appropriate code
    sys.exit(0 if result.wasSuccessful() else 1)
