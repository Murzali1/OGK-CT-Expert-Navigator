"""
CRITICAL BUG INVESTIGATION TEST

Scenario: ground_glass + right + lower + subpleural + focal + symmetric

Observed: System asks subpleural_sparing, air_trapping, mosaic_attenuation
          (diffuse ILD discriminators)

Expected: Should suppress diffuse ILD and ask:
          consolidation, reticulation, fibrosis_signs, infection_signs

Task: Complete execution trace to identify failure point.
"""

import logging
from src.core.workflow_engine import WorkflowEngine
from src.core.location_context import LocationContext, LocationState

# Configure logging to see ALL trace output
logging.basicConfig(
    level=logging.INFO,
    format='%(message)s'
)

print("\n" + "="*80)
print("CRITICAL BUG INVESTIGATION - EXECUTION TRACE")
print("="*80)
print("\n🔍 SCENARIO: Focal unilateral ground glass in right lower lobe")
print("\nInputs:")
print("  - Finding: ground_glass_predominance")
print("  - Laterality: right (unilateral)")
print("  - Location: lower, subpleural, focal, symmetric")
print("\nExpected behavior:")
print("  1. Location evidence suppresses diffuse ILD (UIP, NSIP, HP)")
print("  2. Location evidence boosts localized diagnosis (scar pattern)")
print("  3. Next question should be about consolidation/reticulation")
print("  4. NOT about air_trapping/mosaic_attenuation (ILD discriminators)")
print("\n" + "="*80 + "\n")

# Initialize workflow
workflow = WorkflowEngine()

# Create location state - CRITICAL SCENARIO
location_state = LocationState()
location_state.location_context = LocationContext(
    laterality="right",           # unilateral
    cranio_caudal="lower",        # basal (should support UIP/NSIP slightly)
    axial_distribution="subpleural",
    extent="focal",               # KEY: focal suppresses diffuse ILD
    symmetry="symmetric"          # compatible with ILD, but focal dominates
)
location_state.answered_fields = {
    "laterality",
    "cranio_caudal",
    "axial_distribution",
    "extent",
    "symmetry"
}

print(f"✓ Location state prepared (5 fields)")
print(f"✓ Location complete: {location_state.is_location_complete()}\n")

# Execute workflow
findings = {"ground_glass_predominance"}

print("EXECUTING WORKFLOW...\n")
result = workflow.execute_workflow(findings, location_state=location_state)

print("\n" + "="*80)
print("ANALYSIS OF RESULTS")
print("="*80)

next_q = result.get("next_question", {})
print(f"\n❌ ACTUAL QUESTION SELECTED: {next_q.get('target_feature')}")
print(f"   Type: {next_q.get('type')}")
print(f"   Question: {next_q.get('question')}")

print(f"\n✓ EXPECTED QUESTION: Should be about consolidation or reticulation")
print(f"  NOT: air_trapping, mosaic_attenuation, centrilobular_nodules")

differential = result.get("differential", {})
print(f"\n📊 DIFFERENTIAL STATE:")
print(f"   Primary: {differential.get('primary_candidate')}")
print(f"   Alternatives: {differential.get('alternative_candidates')}")

evidence_response = differential.get("evidence_scores", {})
scores = evidence_response.get("scores", {})
if scores:
    print(f"\n📈 FINAL EVIDENCE SCORES:")
    for diagnosis, score in sorted(scores.items(), key=lambda x: x[1], reverse=True)[:3]:
        print(f"   {diagnosis}: {score:.1f}")

print("\n" + "="*80)
print("CHECK: Did location evidence properly suppress diffuse ILD?")
print("="*80)

# The trace should have printed above showing:
# - BEFORE adapter: probable_uip ?, fibrotic_nsip +8, fibrotic_hp 0
# - AFTER adapter: probable_uip ?, fibrotic_nsip ?, fibrotic_hp ? (should all be negative)
# - DIFFERENTIAL: Should show scar_pattern or consolidation as primary

print("\n⚠️  If system still asked ILD discriminators after focal location,")
print("   look for trace output above showing:")
print("   1. Evidence scores BEFORE location adapter")
print("   2. Evidence scores AFTER location adapter")
print("   3. Differential passed to QuestionEngine")
print("   4. Question selection reason\n")
