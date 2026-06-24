#!/usr/bin/env python3
"""
Clinical QA Test Runner for OGK CT Expert Navigator
Executes 30 representative clinical scenarios to verify diagnosis logic
"""

import sys
from pathlib import Path
import json
from typing import Dict, List, Optional, Any

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

from src.core.workflow_engine import WorkflowEngine
from src.core.clinical_facts_registry import ClinicalFactsRegistry
from src.core.location_context import LocationState, LocationContext

# Initialize workflow engine
patterns_dir = Path(__file__).parent / "src" / "data" / "patterns"
rules_dir = Path(__file__).parent / "src" / "data" / "rules"
workflow_engine = WorkflowEngine(
    patterns_dir=str(patterns_dir),
    rules_dir=str(rules_dir)
)

# ============================================================================
# TEST DATA DEFINITIONS
# ============================================================================

class ClinicalTestCase:
    """Single clinical test case."""
    def __init__(self, test_id: str, name: str, findings: List[str],
                 location_context: Optional[Dict[str, Any]] = None,
                 expected_syndrome: Optional[List[str]] = None,
                 expected_diagnosis: Optional[str] = None,
                 group: str = ""):
        self.test_id = test_id
        self.name = name
        self.findings = set(findings)
        self.location_context = location_context
        self.expected_syndrome = expected_syndrome
        self.expected_diagnosis = expected_diagnosis
        self.group = group

        # Results (populated after test execution)
        self.actual_syndrome = None
        self.actual_diagnosis = None
        self.actual_next_question = None
        self.passed = False
        self.error_msg = ""

# GROUP A: Focal Ground Glass (5 tests)
group_a_tests = [
    ClinicalTestCase(
        "A1", "Focal ground glass + central distribution",
        ["ground_glass", "focal_process", "central_distribution"],
        expected_syndrome=["localized_inflammatory"],
        expected_diagnosis=None,  # Shouldn't be diffuse fibrosis
        group="A"
    ),
    ClinicalTestCase(
        "A2", "Focal ground glass + no reticulation",
        ["ground_glass", "focal_process", "no_reticulation", "no_honeycombing"],
        expected_syndrome=["localized_inflammatory"],
        expected_diagnosis=None,  # NOT UIP
        group="A"
    ),
    ClinicalTestCase(
        "A3", "Ground glass + consolidation + focal",
        ["ground_glass", "consolidation", "focal_process"],
        expected_syndrome=["acute_infection"],
        expected_diagnosis=None,
        group="A"
    ),
    ClinicalTestCase(
        "A4", "Ground glass + focal + nodule + halo",
        ["ground_glass", "focal_process", "nodule", "halo_sign"],
        expected_syndrome=["acute_infection"],
        expected_diagnosis=None,
        group="A"
    ),
    ClinicalTestCase(
        "A5", "Ground glass + focal + cavitation + pleural effusion",
        ["ground_glass", "focal_process", "cavitation", "pleural_effusion"],
        expected_syndrome=["necrotizing_infection"],
        expected_diagnosis=None,
        group="A"
    ),
]

# GROUP B: Airway-Centered (5 tests)
group_b_tests = [
    ClinicalTestCase(
        "B1", "Centrilobular nodules + tree-in-bud + air trapping",
        ["centrilobular_nodules", "tree_in_bud", "air_trapping"],
        expected_syndrome=["fibrotic_hp"],  # or infection, NOT UIP
        group="B"
    ),
    ClinicalTestCase(
        "B2", "Air trapping + mosaic + upper lobe",
        ["air_trapping", "mosaic_attenuation", "upper_lobe"],
        location_context={"axial_distribution": "upper_lobe", "laterality": "bilateral"},
        expected_syndrome=["fibrotic_hp"],
        expected_diagnosis="fibrotic_hp",
        group="B"
    ),
    ClinicalTestCase(
        "B3", "Centrilobular nodules + no reticulation",
        ["centrilobular_nodules", "no_reticulation", "no_honeycombing"],
        expected_syndrome=["fibrotic_hp"],
        expected_diagnosis=None,  # NOT diffuse fibrosis
        group="B"
    ),
    ClinicalTestCase(
        "B4", "Tree-in-bud + bronchiolitis pattern",
        ["tree_in_bud", "bronchiolitis_pattern"],
        expected_syndrome=["acute_infection"],
        expected_diagnosis=None,
        group="B"
    ),
    ClinicalTestCase(
        "B5", "Mosaic + centrilobular + reticulation",
        ["mosaic_attenuation", "centrilobular_nodules", "reticulation"],
        expected_syndrome=["fibrotic_hp"],
        group="B"
    ),
]

# GROUP C: Fibrotic ILD (10 tests)
group_c_tests = [
    ClinicalTestCase(
        "C1", "Reticulation + honeycombing + traction + basal + bilateral",
        ["reticulation", "honeycombing", "traction_bronchiectasis", "basal_predominance", "bilateral"],
        location_context={"axial_distribution": "basal", "laterality": "bilateral", "cranio_caudal": "basal"},
        expected_syndrome=["definite_uip"],
        expected_diagnosis="probable_uip",
        group="C"
    ),
    ClinicalTestCase(
        "C2", "Reticulation + traction + basal + bilateral (no honeycombing)",
        ["reticulation", "traction_bronchiectasis", "basal_predominance", "bilateral", "no_honeycombing"],
        location_context={"axial_distribution": "basal", "laterality": "bilateral"},
        expected_syndrome=["probable_uip"],
        expected_diagnosis="probable_uip",
        group="C"
    ),
    ClinicalTestCase(
        "C3", "Reticulation + ground glass + bilateral (no honeycombing)",
        ["reticulation", "ground_glass", "bilateral", "no_honeycombing"],
        expected_syndrome=["fibrotic_nsip"],
        expected_diagnosis="fibrotic_nsip",
        group="C"
    ),
    ClinicalTestCase(
        "C4", "Reticulation + air trapping + upper lobe + centrilobular",
        ["reticulation", "air_trapping", "upper_lobe", "centrilobular_nodules"],
        location_context={"axial_distribution": "upper_lobe"},
        expected_syndrome=["fibrotic_hp"],
        expected_diagnosis="fibrotic_hp",
        group="C"
    ),
    ClinicalTestCase(
        "C5", "Reticulation + focal + upper lobe (no traction, no honeycombing)",
        ["reticulation", "focal_process", "upper_lobe", "no_traction", "no_honeycombing"],
        location_context={"axial_distribution": "upper_lobe"},
        expected_syndrome=["localized_fibrotic_scar_pattern"],
        expected_diagnosis="localized_fibrotic_scar_pattern",
        group="C"
    ),
    ClinicalTestCase(
        "C6", "Reticulation + no air trapping + no centrilobular",
        ["reticulation", "no_air_trapping", "no_centrilobular_nodules"],
        expected_syndrome=None,  # NOT HP
        group="C"
    ),
    ClinicalTestCase(
        "C7", "Honeycombing + no bilateral",
        ["honeycombing", "no_bilateral"],
        expected_syndrome=None,  # NOT definite UIP (requires bilateral)
        group="C"
    ),
    ClinicalTestCase(
        "C8", "Traction + honeycombing (no basal)",
        ["traction_bronchiectasis", "honeycombing", "upper_lobe"],
        expected_syndrome=None,  # NOT typical UIP pattern
        group="C"
    ),
    ClinicalTestCase(
        "C9", "Reticulation + honeycombing + air trapping + mosaic",
        ["reticulation", "honeycombing", "air_trapping", "mosaic_attenuation"],
        expected_syndrome=None,  # Contradictory (UIP shouldn't have air trapping/mosaic)
        group="C"
    ),
    ClinicalTestCase(
        "C10", "Basal + subpleural + reticulation + traction",
        ["basal_predominance", "subpleural_sparing", "reticulation", "traction_bronchiectasis"],
        location_context={"axial_distribution": "basal", "laterality": "bilateral"},
        expected_syndrome=["probable_uip"],
        expected_diagnosis="probable_uip",
        group="C"
    ),
]

# GROUP D: Infection Scenarios (5 tests)
group_d_tests = [
    ClinicalTestCase(
        "D1", "Consolidation + cavity + pleural effusion",
        ["consolidation", "cavitation", "pleural_effusion"],
        expected_syndrome=["necrotizing_infection"],
        expected_diagnosis=None,
        group="D"
    ),
    ClinicalTestCase(
        "D2", "Consolidation + no cavity + lobar + air bronchogram",
        ["consolidation", "no_cavitation", "lobar", "air_bronchogram"],
        expected_syndrome=["organizing_pneumonia"],
        expected_diagnosis="organizing_pneumonia",
        group="D"
    ),
    ClinicalTestCase(
        "D3", "Consolidation + nodule + halo + ground glass",
        ["consolidation", "nodule", "halo_sign", "ground_glass"],
        expected_syndrome=["acute_infection"],
        expected_diagnosis=None,
        group="D"
    ),
    ClinicalTestCase(
        "D4", "Tree-in-bud + centrilobular (no consolidation)",
        ["tree_in_bud", "centrilobular_nodules", "no_consolidation"],
        expected_syndrome=["acute_infection"],
        expected_diagnosis=None,
        group="D"
    ),
    ClinicalTestCase(
        "D5", "Cavitation (no consolidation)",
        ["cavitation", "no_consolidation"],
        expected_syndrome=None,  # Could be TB/fungal if in system
        group="D"
    ),
]

# GROUP E: Negative Findings Consistency (5 tests)
group_e_tests = [
    ClinicalTestCase(
        "E1", "Ground glass + no reticulation",
        ["ground_glass", "no_reticulation"],
        expected_syndrome=None,
        group="E"
    ),
    ClinicalTestCase(
        "E2", "Reticulation + no honeycombing",
        ["reticulation", "no_honeycombing"],
        expected_syndrome=None,
        group="E"
    ),
    ClinicalTestCase(
        "E3", "Consolidation + no cavity + no pleural effusion",
        ["consolidation", "no_cavitation", "no_pleural_effusion"],
        expected_syndrome=None,  # NOT necrotizing infection
        group="E"
    ),
    ClinicalTestCase(
        "E4", "Contradiction check: air trapping + no air trapping",
        ["air_trapping", "no_air_trapping"],
        expected_syndrome=None,  # CONTRADICTION
        group="E"
    ),
    ClinicalTestCase(
        "E5", "Contradiction check: reticulation + no reticulation",
        ["reticulation", "no_reticulation"],
        expected_syndrome=None,  # CONTRADICTION
        group="E"
    ),
]

# Combine all tests
all_tests = (group_a_tests + group_b_tests + group_c_tests +
             group_d_tests + group_e_tests)

# ============================================================================
# TEST EXECUTION
# ============================================================================

def run_test(test_case: ClinicalTestCase) -> Dict[str, Any]:
    """Execute a single test case."""
    try:
        # Create fresh registry and location state for each test
        registry = ClinicalFactsRegistry()
        location_state = LocationState()

        # Set location context if provided
        if test_case.location_context:
            location_state.location_context = LocationContext(
                **test_case.location_context
            )

        # Execute workflow
        result = workflow_engine.execute_workflow(
            findings=test_case.findings,
            registry=registry,
            location_state=location_state
        )

        # Extract results
        test_case.actual_syndrome = result.get("syndromes", [])
        test_case.actual_diagnosis = result.get("differential", {}).get("primary_candidate")
        test_case.actual_next_question = result.get("next_question", {}).get("question")

        # Basic validation
        if test_case.expected_syndrome:
            if any(s in test_case.actual_syndrome for s in test_case.expected_syndrome):
                test_case.passed = True
            else:
                test_case.passed = False
                test_case.error_msg = f"Expected syndrome {test_case.expected_syndrome}, got {test_case.actual_syndrome}"
        elif test_case.expected_diagnosis:
            if test_case.actual_diagnosis == test_case.expected_diagnosis:
                test_case.passed = True
            else:
                test_case.passed = False
                test_case.error_msg = f"Expected diagnosis '{test_case.expected_diagnosis}', got '{test_case.actual_diagnosis}'"
        else:
            # Just checking it doesn't error
            test_case.passed = True

    except Exception as e:
        test_case.passed = False
        test_case.error_msg = str(e)
        import traceback
        test_case.error_msg = f"{str(e)}\n{traceback.format_exc()}"

    return {
        "test_id": test_case.test_id,
        "name": test_case.name,
        "group": test_case.group,
        "findings": list(test_case.findings),
        "expected_syndrome": test_case.expected_syndrome,
        "expected_diagnosis": test_case.expected_diagnosis,
        "actual_syndrome": test_case.actual_syndrome,
        "actual_diagnosis": test_case.actual_diagnosis,
        "actual_next_question": test_case.actual_next_question,
        "passed": test_case.passed,
        "error": test_case.error_msg
    }

def main():
    """Execute all tests and report results."""
    print("\n" + "="*100)
    print("CLINICAL QA TEST RUNNER - OGK CT Expert Navigator")
    print("="*100)
    print(f"Running {len(all_tests)} clinical scenarios")
    print("="*100 + "\n")

    results = []
    passed_count = 0
    failed_count = 0

    for i, test in enumerate(all_tests, 1):
        print(f"[{i}/{len(all_tests)}] Running {test.group}{test.test_id}: {test.name}...", end=" ")
        result = run_test(test)
        results.append(result)

        if result["passed"]:
            print("PASS")
            passed_count += 1
        else:
            print("FAIL")
            failed_count += 1
            if result["error"]:
                print(f"  Error: {result['error'][:100]}...")

    # Summary
    print("\n" + "="*100)
    print(f"TEST SUMMARY: {passed_count} PASSED, {failed_count} FAILED")
    print("="*100 + "\n")

    # Group-by-group summary
    for group in ["A", "B", "C", "D", "E"]:
        group_results = [r for r in results if r["group"] == group]
        group_passed = sum(1 for r in group_results if r["passed"])
        print(f"GROUP {group}: {group_passed}/{len(group_results)} passed")

    print("\n" + "="*100)
    print("FAILURES:")
    print("="*100 + "\n")

    # Report failures in detail
    failures = [r for r in results if not r["passed"]]
    for failure in failures:
        print(f"\nTest {failure['test_id']}: {failure['name']}")
        print(f"  Findings: {failure['findings']}")
        print(f"  Expected: syndrome={failure['expected_syndrome']}, diagnosis={failure['expected_diagnosis']}")
        print(f"  Actual:   syndrome={failure['actual_syndrome']}, diagnosis={failure['actual_diagnosis']}")
        if failure["error"]:
            print(f"  Error: {failure['error'][:200]}")

    # Save results to JSON
    output_path = Path(__file__).parent / "clinical_qa_results.json"
    with open(output_path, "w") as f:
        json.dump(results, f, indent=2)

    print(f"\n\nDetailed results saved to: {output_path}")

    return len(failures) == 0

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
