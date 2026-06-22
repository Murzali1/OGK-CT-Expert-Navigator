#!/usr/bin/env python
"""
Phase 4 Demonstration - Diagnostic Sufficiency Engine

Shows that workflow completion is based on diagnostic sufficiency,
not just running out of questions.
"""

import sys
from src.core.diagnostic_sufficiency_engine import DiagnosticSufficiencyEngine
from src.core.workflow_engine import WorkflowEngine


def print_header(title):
    print(f"\n{'='*70}")
    print(f"{title}")
    print(f"{'='*70}")


def demo_case(case_num, name, findings, expected_diagnosis):
    """Demo a single test case."""
    print(f"\nCase {case_num}: {name}")
    print("-" * 70)
    print(f"Findings: {', '.join(sorted(findings))}")

    engine = DiagnosticSufficiencyEngine()
    result = engine.evaluate_sufficiency(findings, expected_diagnosis, [])

    print(f"\nResult:")
    print(f"  Sufficient: {'✓ YES' if result['sufficient'] else '✗ NO'}")
    print(f"  Diagnosis: {result['leading_diagnosis']}")
    print(f"  Confidence: {result['confidence_level']} ({result['confidence_score']:.2f})")

    if result["required_features_met"]:
        print(f"  Required met: {', '.join(result['required_features_met'][:2])}")
    if result["required_features_missing"]:
        print(f"  Missing required: {', '.join(result['required_features_missing'][:2])}")
    if result["strong_support_count"] > 0:
        print(f"  Strong support: {result['strong_support_count']} features")
    if result["critical_exclusions_violated"]:
        print(f"  Critical exclusions violated: {', '.join(result['critical_exclusions_violated'][:1])}")

    print(f"  Reason: {result['reason']}")

    return result["sufficient"]


def main():
    """Run Phase 4 demonstrations."""
    print("╔════════════════════════════════════════════════════════════════════╗")
    print("║         Phase 4: Diagnostic Sufficiency Engine                     ║")
    print("║    Workflow Completion Based on Data Sufficiency, Not Questions    ║")
    print("╚════════════════════════════════════════════════════════════════════╝")

    print_header("Sufficiency Engine: Core Test Cases")

    # Case 1: Sufficient UIP
    sufficient_1 = demo_case(
        1,
        "Sufficient UIP (all required features)",
        {
            "honeycombing",
            "traction_bronchiectasis",
            "basal_predominance",
            "subpleural_distribution",
        },
        "probable_uip",
    )

    # Case 2: Insufficient NSIP
    sufficient_2 = demo_case(
        2,
        "Insufficient NSIP (missing symmetric_distribution)",
        {
            "reticulation",
            "ground_glass_predominance",
        },
        "fibrotic_nsip",
    )

    # Case 3: Insufficient HP (minimal)
    sufficient_3 = demo_case(
        3,
        "Insufficient HP (missing mosaic_attenuation)",
        {
            "air_trapping",
        },
        "fibrotic_hp",
    )

    # Case 4: Sufficient HP
    sufficient_4 = demo_case(
        4,
        "Sufficient HP (all required + strong support)",
        {
            "air_trapping",
            "mosaic_attenuation",
            "upper_mid_predominance",
            "centrilobular_nodules",
        },
        "fibrotic_hp",
    )

    # Workflow integration demo
    print_header("Integration: Sufficiency in Workflow")

    workflow = WorkflowEngine()
    findings = {
        "honeycombing",
        "traction_bronchiectasis",
        "basal_predominance",
        "subpleural_distribution",
        "location_laterality_bilateral",
        "location_distribution_lower",
        "location_symmetry_yes",
    }

    print(f"\nFindings: {', '.join(sorted(findings)[:4])}... (7 total)")
    result = workflow.execute_workflow(findings)

    sufficiency = result.get("diagnostic_sufficiency", {})
    print(f"\nWorkflow Result:")
    print(f"  Diagnostic Sufficiency:")
    print(f"    Sufficient: {'✓ YES' if sufficiency.get('sufficient') else '✗ NO'}")
    print(f"    Leading diagnosis: {sufficiency.get('leading_diagnosis')}")
    print(f"    Confidence: {sufficiency.get('confidence_level')}")
    print(f"\n  Next Question: {result.get('next_question', {}).get('question', 'None')}")

    # Summary
    print("\n" + "=" * 70)
    print("PHASE 4 SUMMARY")
    print("=" * 70)
    print(f"""
✅ DiagnosticSufficiencyEngine
   - Evaluates: required features, strong support, critical exclusions
   - Calculates confidence score based on evidence
   - Determines when sufficient data is collected

✅ Sufficiency Profiles
   - 5 ILD diagnoses with specific requirements
   - Required features: MUST be present
   - Strong support: boost confidence
   - Critical exclusions: MUST be absent

✅ Test Results
   Case 1 (UIP sufficient): {'✓ PASS' if sufficient_1 else '✗ FAIL'}
   Case 2 (NSIP insufficient): {'✓ PASS' if not sufficient_2 else '✗ FAIL'}
   Case 3 (HP insufficient): {'✓ PASS' if not sufficient_3 else '✗ FAIL'}
   Case 4 (HP sufficient): {'✓ PASS' if sufficient_4 else '✗ FAIL'}

✅ Integration
   - diagnostic_sufficiency included in workflow result
   - Workflow completion based on sufficiency, not question count
   - API returns: sufficient, confidence_level, leading_diagnosis, reason

🎯 Critical Principle Realized:
   "Expert concludes reasoning when sufficient diagnostic data collected,
    not when questions run out"

📊 Confidence Calculation:
   - All required met + no violations: ~0.70 (sufficient)
   - Partial requirements + strong support: ~0.65-0.75
   - Missing critical features: <0.65 (insufficient)
""")

    return 0


if __name__ == "__main__":
    sys.exit(main())
