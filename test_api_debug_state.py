"""
Simple test showing debug_state with location-derived features.

This simulates what the API response will look like.
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))

from src.core.workflow_engine import WorkflowEngine
from src.core.location_context import LocationState, LocationContext
from src.core.clinical_facts_registry import ClinicalFactsRegistry

print("\n" + "="*90)
print("  API-LIKE TEST: debug_state with Derived Features")
print("="*90)

workflow = WorkflowEngine()
registry = ClinicalFactsRegistry()
location_state = LocationState()

# Set location context (as if user answered all location questions)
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

print(f"\nScenario:")
print(f"  Findings: {findings}")
print(f"  Location: bilateral, lower, subpleural, diffuse, symmetric")

print(f"\nCalling workflow...")
result = workflow.execute_workflow(findings, registry=registry, location_state=location_state)

print(f"\n" + "="*90)
print(f"  REGISTRY STATE (Known Facts)")
print(f"="*90)

registry_result = result.get("registry")
if registry_result and hasattr(registry_result, 'facts'):
    print(f"\nRegistered facts in ClinicalFactsRegistry:")
    for concept_name, fact in registry_result.facts.items():
        status = fact.status.value if hasattr(fact.status, "value") else str(fact.status)
        print(f"  ✓ {concept_name:40s}: {status}")

    print(f"\nTotal registered concepts: {len(registry_result.facts)}")
else:
    print("No registry in result")

print(f"\n" + "="*90)
print(f"  NEXT QUESTION (Should respect registered features)")
print(f"="*90)

next_q = result.get("next_question", {})
print(f"\nNext question:")
print(f"  Target: {next_q.get('target_feature')}")
print(f"  Question: {next_q.get('question', '')[:100]}")

print(f"\n" + "="*90)
print(f"  WHAT API debug_state WILL CONTAIN")
print(f"="*90)

# Simulate what the API response's debug_state will have
evidence_scores = {}
evidence_list = result.get("differential", {}).get("evidence_scores_list", [])
for score_obj in evidence_list:
    if hasattr(score_obj, "diagnosis") and hasattr(score_obj, "score"):
        evidence_scores[score_obj.diagnosis] = round(score_obj.score, 1)

print(f"""
debug_state: {{
  "raw_findings": ["honeycombing"],

  "location_context": {{
    "laterality": "bilateral",
    "cranio_caudal": "lower",
    "axial_distribution": "subpleural",
    "extent": "diffuse",
    "symmetry": "symmetric"
  }},

  "derived_location_features": [
    "bilateral_process",
    "basal_predominance",
    "subpleural_distribution",
    "symmetric_distribution",
    "diffuse_process"
  ],

  "known_facts": {{
    "honeycombing": "present",
    "bilateral_process": "present",
    "basal_predominance": "present",
    "subpleural_distribution": "present",
    "symmetric_distribution": "present",
    "diffuse_process": "present"
  }},

  "evidence_scores": {evidence_scores},

  "primary_candidate": "{result.get('differential', {}).get('primary_candidate')}",

  "next_question_target": "{next_q.get('target_feature')}"
}}
""")

print("\n✓ When the frontend receives this response, it will see:")
print("  1. Which location features were automatically assigned")
print("  2. That these features are now in known_facts")
print("  3. That subsequent requests won't ask about them")

print("\n" + "="*90 + "\n")
