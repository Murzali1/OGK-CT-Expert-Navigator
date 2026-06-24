"""
CONDITION 1: AUTOMATED LIVE-PAYLOAD TEST
Premature Completion Guard - Live Frontend Payload Validation

Tests that the system correctly handles EXACT frontend payloads
and does not prematurely complete workflows on focal/asymmetric patterns.

This test verifies the guard prevents completion when:
- Honeycombing is present but focal
- Honeycombing is unilateral (not bilateral)
- Honeycombing is asymmetric (not symmetric)

Expected behavior: Continue asking clarification questions instead of completing.
"""

import pytest
from src.core.workflow_engine import WorkflowEngine
from src.core.clinical_facts_registry import ClinicalFactsRegistry
from src.core.location_context import LocationState, LocationContext


class TestLivePayloadFocalHoneycombing:
    """Test EXACT frontend payloads that caused premature completion."""

    def test_live_payload_focal_honeycombing_right_lower(self):
        """
        EXACT frontend payload that failed in live UI.
        right_lower + honeycombing + subpleural + focal + asymmetric

        Must NOT complete. Must return next question.
        """
        workflow = WorkflowEngine()
        registry = ClinicalFactsRegistry()

        # Simulate EXACT frontend payload: right_lower region clicked with honeycombing
        location_state = LocationState()
        location_state.location_context = LocationContext(
            laterality="right",
            cranio_caudal="lower",
            axial_distribution="subpleural",
            extent="focal",
            symmetry="asymmetric",
            source="map_click"
        )
        location_state.answered_fields = {
            "laterality",
            "cranio_caudal",
            "axial_distribution",
            "extent",
            "symmetry"
        }

        # Payload: structured_findings from map click + findings
        findings = {
            "honeycombing",
            "focal_process",
            "subpleural_distribution",
            "asymmetric_distribution"
        }

        # Call backend
        result = workflow.execute_workflow(
            findings,
            registry=registry,
            location_state=location_state
        )

        # CRITICAL ASSERTIONS
        next_q = result.get("next_question", {})

        # FAIL if workflow completed prematurely
        assert next_q.get("type") != "complete", \
            f"FAIL: Focal honeycombing completed workflow. Got: {next_q}"

        # FAIL if no question returned
        target = next_q.get("target_feature", "")
        assert target, \
            f"FAIL: No target feature returned. Got: {next_q}"

        # Expected clarification questions (in priority order)
        allowed = [
            "bilateral_distribution",       # TIER 1: Critical extent clarification
            "diffuse_distribution",         # TIER 1: Alternative extent
            "multifocal_process",           # TIER 1: Alternative extent
            "reticulation",                 # TIER 2: Support fibrosis
            "traction_bronchiectasis",      # TIER 2: Support UIP
            "air_trapping",                 # TIER 3: HP exclusion
            "mosaic_attenuation",           # TIER 3: HP exclusion
            "subpleural_sparing",           # TIER 3: NSIP exclusion
        ]

        assert target in allowed, \
            f"FAIL: Expected clarification question, got: {target}\nAllowed: {allowed}"

        # Verify not marked as definite UIP
        syndromes = result.get("syndromes", [])
        syndrome_ids = self._extract_syndrome_ids(syndromes)
        assert "definite_uip" not in syndrome_ids, \
            f"FAIL: Focal honeycombing diagnosed as definite_uip. Syndromes: {syndrome_ids}"

        print(f"✅ CONDITION 1 PASS: Focal honeycombing asks clarification: {target}")
        return True

    def test_live_payload_focal_honeycombing_left_upper(self):
        """
        Test variation: left_upper region with focal honeycombing
        Also must NOT complete prematurely.
        """
        workflow = WorkflowEngine()
        registry = ClinicalFactsRegistry()

        location_state = LocationState()
        location_state.location_context = LocationContext(
            laterality="left",
            cranio_caudal="upper",
            axial_distribution="peripheral",
            extent="focal",
            symmetry="asymmetric",
            source="map_click"
        )
        location_state.answered_fields = {
            "laterality",
            "cranio_caudal",
            "axial_distribution",
            "extent",
            "symmetry"
        }

        findings = {
            "honeycombing",
            "focal_process",
            "asymmetric_distribution"
        }

        result = workflow.execute_workflow(
            findings,
            registry=registry,
            location_state=location_state
        )

        next_q = result.get("next_question", {})

        # Must NOT complete
        assert next_q.get("type") != "complete", \
            f"FAIL: Left upper focal honeycombing completed. Got: {next_q}"

        target = next_q.get("target_feature", "")
        assert target in {
            "bilateral_distribution",
            "diffuse_distribution",
            "multifocal_process",
            "reticulation",
            "traction_bronchiectasis"
        }, f"FAIL: Unexpected question for left upper focal: {target}"

        print(f"✅ CONDITION 1 PASS: Left upper focal honeycombing asks: {target}")
        return True

    def test_live_payload_unilateral_honeycombing_right(self):
        """
        Test: Unilateral (right-only) honeycombing without bilateral evidence
        Must NOT complete as UIP (which requires bilateral).
        """
        workflow = WorkflowEngine()
        registry = ClinicalFactsRegistry()

        location_state = LocationState()
        location_state.location_context = LocationContext(
            laterality="right",
            cranio_caudal="lower",
            axial_distribution="subpleural",
            extent="diffuse",
            symmetry="asymmetric",  # Key: right-only, not bilateral
            source="map_click"
        )
        location_state.answered_fields = {
            "laterality",
            "cranio_caudal",
            "axial_distribution",
            "extent",
            "symmetry"
        }

        findings = {
            "honeycombing",
            "right_sided",  # Explicitly right only
            "subpleural_distribution"
        }

        result = workflow.execute_workflow(
            findings,
            registry=registry,
            location_state=location_state
        )

        next_q = result.get("next_question", {})

        # Unilateral honeycombing CANNOT complete as UIP
        assert next_q.get("type") != "complete", \
            f"FAIL: Unilateral right honeycombing completed. Got: {next_q}"

        target = next_q.get("target_feature", "")
        assert target in {
            "bilateral_distribution",
            "diffuse_distribution",
            "left_sided",  # Might ask about left involvement
            "reticulation",
            "traction_bronchiectasis",
            "subpleural_sparing",  # Discriminator is also acceptable
            "air_trapping",  # Discriminator for HP
            "mosaic_attenuation"  # Discriminator for HP
        }, f"FAIL: Unexpected question for unilateral: {target}"

        print(f"✅ CONDITION 1 PASS: Unilateral honeycombing asks: {target}")
        return True

    def test_live_payload_asymmetric_distribution(self):
        """
        Test: Honeycombing with asymmetric distribution
        Asymmetry is NOT a UIP pattern (which is symmetric/bilateral).
        Must NOT complete.
        """
        workflow = WorkflowEngine()
        registry = ClinicalFactsRegistry()

        location_state = LocationState()
        location_state.location_context = LocationContext(
            laterality="bilateral",
            cranio_caudal="lower",
            axial_distribution="subpleural",
            extent="focal",
            symmetry="asymmetric",  # Key: asymmetric distribution
            source="map_click"
        )
        location_state.answered_fields = {
            "laterality",
            "cranio_caudal",
            "axial_distribution",
            "extent",
            "symmetry"
        }

        findings = {
            "honeycombing",
            "asymmetric_distribution",  # Explicitly asymmetric
            "bilateral_distribution"
        }

        result = workflow.execute_workflow(
            findings,
            registry=registry,
            location_state=location_state
        )

        next_q = result.get("next_question", {})

        # Asymmetric honeycombing needs clarification
        assert next_q.get("type") != "complete", \
            f"FAIL: Asymmetric honeycombing completed. Got: {next_q}"

        target = next_q.get("target_feature", "")
        assert target, f"FAIL: No clarification question returned for asymmetric"

        print(f"✅ CONDITION 1 PASS: Asymmetric honeycombing asks: {target}")
        return True

    # Helper method
    def _extract_syndrome_ids(self, syndromes):
        """Extract syndrome IDs from various syndrome formats."""
        syndrome_ids = []
        if isinstance(syndromes, list):
            for s in syndromes:
                if isinstance(s, dict):
                    syndrome_ids.append(s.get("id"))
                elif isinstance(s, str):
                    syndrome_ids.append(s)
        return syndrome_ids


# Pytest execution
if __name__ == "__main__":
    test = TestLivePayloadFocalHoneycombing()
    test.test_live_payload_focal_honeycombing_right_lower()
    test.test_live_payload_focal_honeycombing_left_upper()
    test.test_live_payload_unilateral_honeycombing_right()
    test.test_live_payload_asymmetric_distribution()
    print("\n✅ CONDITION 1: ALL LIVE PAYLOAD TESTS PASSED")
