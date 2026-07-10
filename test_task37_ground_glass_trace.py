#!/usr/bin/env python3
"""
TASK 37: Complete Question Engine Trace for Ground Glass Pattern

Test the ground_glass pattern selection mechanism:
1. Trace active findings from NLP
2. Trace active/alternative diagnoses from Differential Engine
3. Trace candidate features and evidence weights
4. Trace support filter
5. Verify target_feature and allowed_answers

Input: "В обеих нижних долях определяются участки матового стекла."
        (Ground glass opacities in both lower lobes)

Expected behavior:
- next_question must be present
- allowed_answers must contain 3+ variants
- target_feature must support at least one active diagnosis
- Must not select irrelevant features (e.g., from fibrous/tumor pathways)
"""

import json
import sys
from pathlib import Path

# Add project to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from src.core.question_engine import QuestionEngine
from src.core.differential_engine import DifferentialEngine
from src.core.syndrome_engine import SyndromeEngine
from src.core.clinical_facts_registry import ClinicalFactsRegistry
from src.core.location_context import LocationState, LocationContext
from src.core.diagnostic_evidence_map import get_evidence_weight, DIAGNOSTIC_EVIDENCE_MAP


def trace_ground_glass_question_selection():
    """Full trace of Question Engine for ground_glass pattern."""

    print("\n" + "="*100)
    print("TASK 37: GROUND GLASS QUESTION ENGINE TRACE")
    print("="*100)

    # ==== STEP 1: Simulate NLP findings for ground glass in lower lobes ====
    print("\n[STEP 1] Simulating NLP findings...")
    print("Input: 'В обеих нижних долях определяются участки матового стекла.'")
    print("        (Ground glass opacities in both lower lobes)")

    current_findings = {"ground_glass"}

    # Add location context from NLP (bilateral, lower lobes)
    location_context = LocationContext(
        laterality="bilateral",
        cranio_caudal="lower",
        axial_distribution="diffuse",
        extent="multifocal",  # Bilateral indicates multifocal/diffuse
        symmetry="symmetric",
        source="nLP"  # From radiologist description, not map click
    )
    location_state = LocationState()
    location_state.location_context = location_context
    location_state.location_data = {
        'laterality': 'bilateral',
        'cranio_caudal': 'lower',
        'extent': 'multifocal'
    }

    print(f"\n  Findings: {current_findings}")
    print(f"  Location context:")
    print(f"    - Laterality: {location_context.laterality}")
    print(f"    - Location: {location_context.cranio_caudal}")
    print(f"    - Extent: {location_context.extent}")
    print(f"    - Symmetry: {location_context.symmetry}")

    # ==== STEP 2: Get differential diagnosis ====
    print("\n[STEP 2] Getting differential diagnosis...")
    diff_engine = DifferentialEngine()
    # Convert location_context to dict for the engine
    location_dict = {
        'laterality': location_context.laterality,
        'cranio_caudal': location_context.cranio_caudal,
        'axial_distribution': location_context.axial_distribution,
        'extent': location_context.extent,
        'symmetry': location_context.symmetry
    }
    # generate_differential requires detected_syndromes parameter
    # For ground_glass, we'll pass an empty list initially
    differential = diff_engine.generate_differential(
        current_findings=current_findings,
        detected_syndromes=[],
        location_context=location_dict
    )

    print(f"\n  Primary candidate: {differential.get('primary_candidate')}")
    print(f"  Alternative candidates: {differential.get('alternative_candidates', [])}")

    all_candidates = [differential.get('primary_candidate')]
    all_candidates.extend(differential.get('alternative_candidates', []))
    all_candidates = [c for c in all_candidates if c]

    print(f"\n  All active diagnoses: {all_candidates}")

    # ==== STEP 3: Get syndrome result ====
    print("\n[STEP 3] Getting syndrome detection...")
    syndrome_engine = SyndromeEngine()
    syndrome_result = syndrome_engine.detect_syndromes(current_findings, location_dict)

    print(f"\n  Detected syndromes: {syndrome_result.get('detected_syndromes', [])}")
    print(f"  Pattern identified: {syndrome_result.get('pattern_identified', 'None')}")
    print(f"  Supporting findings: {syndrome_result.get('supporting_findings', {})}")
    print(f"  Conflicting findings: {syndrome_result.get('conflicting_findings', {})}")

    # ==== STEP 4: Initialize Question Engine ====
    print("\n[STEP 4] Initializing Question Engine...")
    qe = QuestionEngine()

    # Build evidence weights for all candidates
    print("\n[STEP 5] Evidence weights for active candidates:")
    print("  (Feature is supported if weight > 0)")

    candidate_support_map = {}
    for diagnosis in all_candidates:
        candidate_support_map[diagnosis] = {}
        evidence = DIAGNOSTIC_EVIDENCE_MAP.get(diagnosis, {})
        supporting = evidence.get('supporting', {})
        opposing = evidence.get('opposing', {})

        print(f"\n  {diagnosis}:")
        print(f"    Supporting: {supporting}")
        print(f"    Opposing: {opposing}")

    # ==== STEP 6: Simulate Question Engine selection ====
    print("\n[STEP 6] Running Question Engine.select_next_question()...")
    print("  (Full trace with intermediate candidates)")

    clinical_facts_registry = ClinicalFactsRegistry()
    clinical_facts_registry.register_findings(current_findings)

    # Convert syndrome_result dict to a simple object for the question engine
    class SyndromeResultWrapper:
        def __init__(self, syndrome_dict):
            self.primary_syndrome = syndrome_dict.get('pattern_identified')
            self.suppressed_features = set()
            self.allowed_question_domains = None

    syndrome_obj = SyndromeResultWrapper(syndrome_result) if syndrome_result else None

    question_result = qe.select_next_question(
        current_findings=current_findings,
        pattern_state=None,  # Let engine initialize
        clinical_facts_registry=clinical_facts_registry,
        differential=differential,
        location_state=location_state,
        evidence_scores=None,
        syndrome_result=syndrome_obj,
        findings_set=current_findings
    )

    print("\n" + "-"*100)
    print("QUESTION ENGINE OUTPUT")
    print("-"*100)

    target_feature = question_result.get('target_feature')
    allowed_answers = question_result.get('allowed_answers', [])
    question_text = question_result.get('question', '')
    reason = question_result.get('reason', '')
    question_type = question_result.get('type', '')

    print(f"\nTarget Feature:     {target_feature}")
    print(f"Question Type:      {question_type}")
    print(f"Question Text:      {question_text}")
    print(f"Reason:             {reason}")
    print(f"Priority:           {question_result.get('priority', 'N/A')}")

    # ==== STEP 7: Validate allowed_answers ====
    print("\n[STEP 7] Validating allowed_answers...")
    print(f"  Count: {len(allowed_answers)}")
    if allowed_answers:
        for i, ans in enumerate(allowed_answers, 1):
            print(f"    [{i}] {ans.get('label')} → {ans.get('value')} ({ans.get('type')})")

    # ==== STEP 8: Support filter check ====
    print("\n[STEP 8] Support Filter Validation (TASK 36 minimal fix)...")

    if target_feature and target_feature not in ['complete', None]:
        print(f"\n  Checking if '{target_feature}' has support for active diagnoses:")
        feature_has_support = False

        for diagnosis in all_candidates:
            weight = get_evidence_weight(diagnosis, target_feature)
            support_status = "✓ SUPPORTS" if weight > 0 else "✗ EXCLUDES" if weight < 0 else "○ NEUTRAL"
            print(f"    {diagnosis}: {support_status} (weight={weight})")
            if weight > 0:
                feature_has_support = True

        if feature_has_support:
            print(f"\n  ✅ PASS: Feature '{target_feature}' is supported by at least one active diagnosis")
        else:
            print(f"\n  ❌ FAIL: Feature '{target_feature}' is excluded for ALL active diagnoses")
    else:
        print(f"\n  N/A: No target_feature (workflow complete or unknown state)")

    # ==== STEP 9: Candidate analysis ====
    print("\n[STEP 9] Candidate Features Analysis...")
    print("  Features from ground_glass.related_findings:")

    ggo_pattern = qe.patterns.get('ground_glass', {})
    related_findings = ggo_pattern.get('related_findings', [])

    print(f"\n  All related findings: {related_findings}")

    # Check which are already answered
    answered = set()
    for finding in current_findings:
        if finding.startswith('no_'):
            answered.add(finding[3:])
        else:
            answered.add(finding)

    unknown = set(related_findings) - answered
    print(f"\n  Unknown candidates: {unknown}")

    # Score each candidate and check support
    print("\n  Candidate scoring and support check:")
    for candidate in sorted(unknown):
        dv_score = qe._calculate_discriminating_value(candidate, current_findings)

        # Check support
        has_support = False
        for diagnosis in all_candidates:
            weight = get_evidence_weight(diagnosis, candidate)
            if weight > 0:
                has_support = True
                break

        support_marker = "✓" if has_support else "✗"
        print(f"    {support_marker} {candidate:40s} DV={dv_score:.1f}")

    # ==== FINAL VALIDATION ====
    print("\n" + "="*100)
    print("FINAL VALIDATION")
    print("="*100)

    validation_results = {
        "input": "В обеих нижних долях определяются участки матового стекла.",
        "findings": list(current_findings),
        "location_context": {
            "laterality": location_context.laterality,
            "cranio_caudal": location_context.cranio_caudal,
            "extent": location_context.extent,
            "symmetry": location_context.symmetry
        },
        "active_diagnoses": all_candidates,
        "target_feature": target_feature,
        "question_type": question_type,
        "reason": reason,
        "allowed_answers_count": len(allowed_answers),
        "allowed_answers": [
            {"label": a.get('label'), "value": a.get('value'), "type": a.get('type')}
            for a in allowed_answers
        ],
        "has_next_question": target_feature is not None and question_type != 'complete',
    }

    # Validation checks
    checks = {
        "next_question_not_null": target_feature is not None,
        "allowed_answers_has_3_plus": len(allowed_answers) >= 3,
        "target_feature_supported": target_feature is None or feature_has_support if target_feature else False,
        "no_irrelevant_features": True,  # Will check below
    }

    # Check for irrelevant features (from acceptable list)
    acceptable_features = {
        "consolidation", "interlobular_septal_thickening", "crazy_paving",
        "air_trapping", "mosaic_attenuation", "centrilobular_nodules",
        "subpleural_sparing", "pleural_effusion", "cardiomegaly", "peripheral_distribution",
        "reticulation", "traction_bronchiectasis", "honeycombing",
        "architectural_distortion", "air_bronchogram", "nodule"
    }

    if target_feature and target_feature not in acceptable_features and not target_feature.startswith('no_'):
        if target_feature not in ['complete', None]:
            checks["no_irrelevant_features"] = False
            print(f"⚠️  WARNING: target_feature '{target_feature}' not in acceptable list")

    print("\nValidation Results:")
    for check, passed in checks.items():
        status = "✅ PASS" if passed else "❌ FAIL"
        print(f"  {status}: {check}")

    # Save trace to JSON
    trace_file = project_root / "test_task37_ground_glass_trace.json"
    with open(trace_file, 'w', encoding='utf-8') as f:
        json.dump(validation_results, f, ensure_ascii=False, indent=2)
    print(f"\n✅ Trace saved to: {trace_file}")

    return validation_results, checks


if __name__ == "__main__":
    results, checks = trace_ground_glass_question_selection()

    # Exit with appropriate code
    all_passed = all(checks.values())
    sys.exit(0 if all_passed else 1)
