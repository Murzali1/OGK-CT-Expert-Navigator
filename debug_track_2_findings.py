#!/usr/bin/env python3
"""Debug script to trace Track 2 findings flow."""

import sys
import json
from src.core.workflow_engine import WorkflowEngine
from src.core.clinical_facts_registry import ClinicalFactsRegistry
from src.core.location_context import LocationState, LocationContext

# Create a Track 2 scenario with ground_glass + consolidation + air_bronchogram
def test_track_2_ground_glass():
    """Test Track 2 with ground_glass findings."""

    print("\n" + "="*100)
    print("[DEBUG] Starting Track 2 Ground Glass Flow Trace")
    print("="*100 + "\n")

    # Initialize engines
    workflow_engine = WorkflowEngine()
    registry = ClinicalFactsRegistry()

    # Create structured findings for Track 2
    class StructuredFinding:
        def __init__(self, finding_id, pattern, characteristics, location_context):
            self.id = finding_id
            self.pattern = pattern
            self.characteristics = characteristics
            self.location_context = location_context

    # Track 2: Ground Glass with consolidation and air_bronchogram
    location_ctx = LocationContext(
        laterality="bilateral",
        cranio_caudal="lower",
        axial_distribution="subpleural",
        extent="diffuse",
        symmetry="symmetric"
    )
    location_context = LocationState(location_context=location_ctx)

    # Key question: what exact characteristics are we providing?
    track2_characteristics = {
        "ground_glass": {"status": "present"},
        "consolidation": {"status": "present"},
        "air_bronchogram": {"status": "present"},
        "reticulation": {"status": "absent"}
    }

    track2_finding = StructuredFinding(
        finding_id="Track_2_GGO",
        pattern="ground_glass",
        characteristics=track2_characteristics,
        location_context=location_context
    )

    structured_findings = [track2_finding]

    print(f"[DEBUG] Input structured finding:")
    print(f"  - ID: {track2_finding.id}")
    print(f"  - Pattern: {track2_finding.pattern}")
    print(f"  - Characteristics: {list(track2_finding.characteristics.keys())}")
    print(f"  - Location: {location_context.location_context.__dict__}")
    print()

    # Run the workflow
    result = workflow_engine._run_per_finding_diagnostics(
        structured_findings=structured_findings,
        registry=registry,
        location_state=None
    )

    print(f"\n[DEBUG] Workflow result keys: {list(result.keys())}")

    # Extract Track 2 specific results
    if "Track_2_GGO" in result:
        track2_result = result["Track_2_GGO"]
        print(f"\n[DEBUG] Track 2 Results:")
        print(f"  - Local findings: {track2_result.get('local_findings')}")
        print(f"  - Local syndromes: {track2_result.get('local_syndromes')}")
        print(f"  - Local differential: {track2_result.get('local_differential', {}).get('primary_candidate')}")

        description = track2_result.get('local_description', '')
        print(f"\n[DEBUG] Generated Description:")
        print(f"  {description}")
        print(f"\n[DEBUG] Checking for key terms in description:")
        print(f"  - Contains 'матовое стекло' (ground glass): {'матовое стекло' in description}")
        print(f"  - Contains 'консолидац' (consolidation): {'консолидац' in description}")
        print(f"  - Contains 'воздушная бронхограмма' (air bronchogram): {'воздушная бронхограмма' in description}")
        print(f"  - Contains 'бронхограмма' (bronchogram): {'бронхограмма' in description}")
    else:
        print("[ERROR] Track_2_GGO not in result!")
        print(f"Available keys: {list(result.keys())}")

if __name__ == "__main__":
    test_track_2_ground_glass()
