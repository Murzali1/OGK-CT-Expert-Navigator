"""
Test showing derived features in registry across API calls.

Simulates multi-step API workflow with registry persistence.
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))

from src.core.workflow_engine import WorkflowEngine
from src.core.location_context import LocationState, LocationContext
from src.core.clinical_facts_registry import ClinicalFactsRegistry

print("\n" + "="*100)
print("  REGISTRY PERSISTENCE TEST: Derived Features Tracking Across Calls")
print("="*100)

workflow = WorkflowEngine()

# ============================================================================
# CALL 1: Start with honeycombing, answer location questions
# ============================================================================

print("\n" + "-"*100)
print("CALL 1: Initial analysis with location context")
print("-"*100)

registry = ClinicalFactsRegistry()
location_state = LocationState()

location_state.location_context = LocationContext(
    laterality="bilateral",
    cranio_caudal="lower",
    axial_distribution="subpleural",
    extent="diffuse",
    symmetry="symmetric"
)
location_state.answered_fields = {
    "laterality", "cranio_caudal", "axial_distribution", "extent", "symmetry"
}

findings = {"honeycombing"}

print(f"\nInput:")
print(f"  Findings: {findings}")
print(f"  Location: bilateral, lower, subpleural, diffuse, symmetric")

result1 = workflow.execute_workflow(findings, registry=registry, location_state=location_state)

registry = result1.get("registry")
next_q1 = result1.get("next_question", {})

print(f"\nOutput:")
print(f"  Next question: {next_q1.get('target_feature')}")

if registry and hasattr(registry, 'facts'):
    print(f"  Registry after Call 1 ({len(registry.facts)} facts):")
    for concept in sorted(list(registry.facts.keys()))[:10]:
        print(f"    - {concept}")
    if len(registry.facts) > 10:
        print(f"    ... and {len(registry.facts) - 10} more")

# ============================================================================
# CALL 2: Add a finding, reuse registry and location_state
# ============================================================================

print("\n" + "-"*100)
print("CALL 2: Add finding, reuse registry and location_state")
print("-"*100)

findings = {"honeycombing", "reticulation"}
location_state.answered_fields = {
    "laterality", "cranio_caudal", "axial_distribution", "extent", "symmetry"
}

print(f"\nInput:")
print(f"  Findings: {findings}")
print(f"  Registry from Call 1 ({len(registry.facts)} facts)")

result2 = workflow.execute_workflow(findings, registry=registry, location_state=location_state)

registry = result2.get("registry")
next_q2 = result2.get("next_question", {})

print(f"\nOutput:")
print(f"  Next question: {next_q2.get('target_feature')}")

if registry and hasattr(registry, 'facts'):
    print(f"  Registry after Call 2 ({len(registry.facts)} facts):")
    for concept in sorted(list(registry.facts.keys()))[:15]:
        print(f"    - {concept}")
    if len(registry.facts) > 15:
        print(f"    ... and {len(registry.facts) - 15} more")

# ============================================================================
# VERIFICATION
# ============================================================================

print("\n" + "="*100)
print("VERIFICATION")
print("="*100)

expected_derived = {
    "bilateral_process",
    "basal_predominance",
    "subpleural_distribution",
    "diffuse_process",
    "symmetric_distribution"
}

if registry and hasattr(registry, 'facts'):
    found_derived = set(registry.facts.keys()) & expected_derived
    print(f"\n✓ Derived features registered: {len(found_derived)}/{len(expected_derived)}")
    for feature in sorted(found_derived):
        print(f"  ✓ {feature}")

    missing = expected_derived - found_derived
    if missing:
        print(f"\n✗ Missing derived features:")
        for feature in sorted(missing):
            print(f"  ✗ {feature}")

    print(f"\n✓ Total facts in registry: {len(registry.facts)}")

print("\n" + "="*100 + "\n")
