"""
Test script for debug_state API response.

Scenario:
- Start: honeycombing
- Location: bilateral, lower, subpleural, diffuse, symmetric

Expected:
- derived_location_features should include:
  - bilateral_distribution
  - basal_predominance
  - subpleural_distribution
  - symmetric_distribution

- known_facts should contain these features
- Next question should NOT ask about these features
"""

import sys
from pathlib import Path

# Add project to path
sys.path.insert(0, str(Path(__file__).parent))

from src.core.workflow_engine import WorkflowEngine
from src.core.location_context import LocationState, LocationContext

print("\n" + "="*90)
print("  TEST: Location-Derived Features in debug_state")
print("="*90)

workflow = WorkflowEngine()

# ============================================================================
# STEP 1: Initial findings (honeycombing only)
# ============================================================================

print("\n--- STEP 1: Start with honeycombing ---")

initial_findings = {"honeycombing"}
location_state = LocationState()

result = workflow.execute_workflow(initial_findings, location_state=location_state)

print(f"\nFindings: {initial_findings}")
print(f"Next question type: {result.get('next_question', {}).get('type')}")
print(f"Next question target: {result.get('next_question', {}).get('target_feature')}")

# ============================================================================
# STEP 2: Answer location questions
# ============================================================================

print("\n--- STEP 2: Answer location questions ---")

location_state = LocationState()
location_state.location_context = LocationContext(
    laterality="bilateral",
    cranio_caudal="lower",
    axial_distribution="subpleural",
    extent="diffuse",
    symmetry="symmetric"
)
location_state.answered_fields = {
    "laterality",
    "cranio_caudal",
    "axial_distribution",
    "extent",
    "symmetry"
}

findings = {"honeycombing"}

result = workflow.execute_workflow(findings, location_state=location_state)

print(f"\nLocation context:")
print(f"  laterality: bilateral")
print(f"  cranio_caudal: lower")
print(f"  axial_distribution: subpleural")
print(f"  extent: diffuse")
print(f"  symmetry: symmetric")

print(f"\nClinical findings: {findings}")

# ============================================================================
# EXTRACT DEBUG STATE
# ============================================================================

print("\n" + "="*90)
print("  DEBUG_STATE ANALYSIS")
print("="*90)

# For now, we'll trace through the system manually since we can't call the API
# directly from here, but the API will have this debug_state in the response

print("\nExpected derived features from location context:")
print("  - bilateral_distribution (from laterality='bilateral')")
print("  - basal_predominance (from cranio_caudal='lower')")
print("  - subpleural_distribution (from axial_distribution='subpleural')")
print("  - symmetric_distribution (from symmetry='symmetric')")

print("\nRegistry state (known_facts):")
registry = result.get("registry", {})
if registry:
    known_facts = registry.get_known_facts() if hasattr(registry, 'get_known_facts') else []
    print(f"  Known concepts: {list(known_facts)}")
    if hasattr(registry, 'facts'):
        for concept, fact in registry.facts.items():
            status = fact.status.value if hasattr(fact.status, "value") else str(fact.status)
            print(f"    - {concept}: {status}")

print("\nEvidence scores:")
evidence_list = result.get("differential", {}).get("evidence_scores_list", [])
if evidence_list:
    for score_obj in sorted(evidence_list, key=lambda x: x.score, reverse=True)[:3]:
        print(f"  - {score_obj.diagnosis}: {score_obj.score:.1f}")

print("\nPrimary candidate:")
differential = result.get("differential", {})
print(f"  {differential.get('primary_candidate')}")

print("\nNext question:")
next_q = result.get("next_question", {})
print(f"  Type: {next_q.get('type')}")
print(f"  Target: {next_q.get('target_feature')}")
print(f"  Question: {next_q.get('question', '')[:80]}")

# ============================================================================
# VERIFICATION
# ============================================================================

print("\n" + "="*90)
print("  VERIFICATION CHECKLIST")
print("="*90)

print("\n✓ Check 1: Are location features registered?")
if registry and hasattr(registry, 'facts'):
    location_features = {
        'bilateral_distribution',
        'basal_predominance',
        'subpleural_distribution',
        'symmetric_distribution'
    }
    found_features = set(registry.facts.keys()) & location_features
    if found_features:
        print(f"  ✓ Found {len(found_features)}/4 expected location features")
        for feat in found_features:
            print(f"    - {feat}")
    else:
        print(f"  ✗ No location features found in registry")
        print(f"  Found instead: {list(registry.facts.keys())[:5]}")

print("\n✓ Check 2: Does next question avoid asking about location features?")
next_target = next_q.get('target_feature')
forbidden_targets = {
    'bilateral_distribution',
    'basal_predominance',
    'subpleural_distribution',
    'symmetric_distribution'
}
if next_target and next_target not in forbidden_targets:
    print(f"  ✓ Next question is appropriate: {next_target}")
    print(f"    (Not asking about: {forbidden_targets})")
else:
    print(f"  ⚠ Next question might be redundant: {next_target}")

print("\n✓ Check 3: Is primary diagnosis reasonable?")
primary = differential.get('primary_candidate')
if primary:
    print(f"  ✓ Primary candidate: {primary}")
    # With honeycombing + basal + subpleural + bilateral + symmetric, should favor UIP
    if 'uip' in primary.lower():
        print(f"    ✓ Correct: UIP diagnosis with strong UIP findings")
    else:
        print(f"    ⚠ Consider: Is this diagnosis appropriate for UIP pattern?")

print("\n" + "="*90)
print("  When API is called, debug_state will contain:")
print("  - raw_findings: {honeycombing}")
print("  - location_context: {laterality: bilateral, cranio_caudal: lower, ...}")
print("  - derived_location_features: [bilateral_distribution, basal_predominance, ...]")
print("  - known_facts: {concept_name: status} showing registered features")
print("  - evidence_scores: {diagnosis: score} current evidence")
print("  - primary_candidate: leading diagnosis")
print("  - next_question_target: what question will be asked next")
print("="*90 + "\n")
