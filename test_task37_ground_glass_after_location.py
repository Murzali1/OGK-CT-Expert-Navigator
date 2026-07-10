#!/usr/bin/env python3
"""
TASK 37: Question Engine for Ground Glass - AFTER Location Questions

Simulate: Radiologist described bilateral lower lobe ground glass, location confirmed.
Now trace what discriminating question gets selected.

Scenario:
- Current finding: ground_glass
- Location known: bilateral, lower, multifocal, symmetric
- Active diagnoses: organizing_pneumonia, acute_infection

Expected next question: One of the discriminators
- air_bronchogram (supports OP)
- consolidation (supports OP)
- pleural_effusion (supports OP/infection)
- reticulation (ILD marker)
- traction_bronchiectasis (fibrosis marker)
- etc.

NOT expected: Location questions (already answered)
NOT expected: Irrelevant features unrelated to current diagnoses
"""

import json
import sys
from pathlib import Path

project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from src.core.question_engine import QuestionEngine
from src.core.differential_engine import DifferentialEngine
from src.core.clinical_facts_registry import ClinicalFactsRegistry
from src.core.location_context import LocationState, LocationContext
from src.core.diagnostic_evidence_map import get_evidence_weight, DIAGNOSTIC_EVIDENCE_MAP


def test_ground_glass_after_location():
    """Test Question Engine after location context is established."""

    print("\n" + "="*100)
    print("TASK 37: Ground Glass Question Engine - AFTER Location Questions")
    print("="*100)

    # Step 1: Setup findings and location (location already answered)
    print("\n[SETUP] Current clinical state:")
    current_findings = {"ground_glass"}

    # Location already confirmed (answered)
    location_context = LocationContext(
        laterality="bilateral",
        cranio_caudal="lower",
        axial_distribution="diffuse",
        extent="multifocal",
        symmetry="symmetric",
        source="NLP"
    )

    # Mark location as complete so Question Engine skips TIER 1
    location_state = LocationState()
    location_state.location_context = location_context
    location_state._is_complete_override = True  # Force location complete

    print(f"  Findings: {current_findings}")
    print(f"  Location: bilateral {location_context.cranio_caudal} lobe(s), {location_context.extent}")
    print(f"  Location state marked COMPLETE")

    # Step 2: Get differential
    print("\n[DIFFERENTIAL]")
    diff_engine = DifferentialEngine()
    location_dict = {
        'laterality': location_context.laterality,
        'cranio_caudal': location_context.cranio_caudal,
        'axial_distribution': location_context.axial_distribution,
        'extent': location_context.extent,
        'symmetry': location_context.symmetry
    }

    differential = diff_engine.generate_differential(
        current_findings=current_findings,
        detected_syndromes=[],
        location_context=location_dict
    )

    primary = differential.get('primary_candidate')
    alternatives = differential.get('alternative_candidates', [])
    all_candidates = [primary] + alternatives if primary else alternatives
    all_candidates = [c for c in all_candidates if c]

    print(f"  Primary: {primary}")
    print(f"  Alternatives: {alternatives}")

    # Step 3: Initialize Question Engine
    print("\n[QUESTION ENGINE]")
    qe = QuestionEngine()

    # Create mock syndrome result (no syndrome for GGO)
    class SyndromeResultWrapper:
        def __init__(self):
            self.primary_syndrome = None
            self.suppressed_features = set()
            self.allowed_question_domains = None

    syndrome_result = SyndromeResultWrapper()

    # Step 4: Get next question
    print("  Calling select_next_question()...")

    clinical_facts_registry = ClinicalFactsRegistry()
    clinical_facts_registry.register_findings(current_findings)

    question_result = qe.select_next_question(
        current_findings=current_findings,
        pattern_state=None,
        clinical_facts_registry=clinical_facts_registry,
        differential=differential,
        location_state=location_state,
        evidence_scores=None,
        syndrome_result=syndrome_result,
        findings_set=current_findings
    )

    # Step 5: Analyze result
    print("\n" + "-"*100)
    print("QUESTION SELECTED")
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

    # Step 6: Validate allowed_answers
    print(f"\nAllowed Answers ({len(allowed_answers)} options):")
    for i, ans in enumerate(allowed_answers, 1):
        print(f"  [{i}] {ans.get('label'):20s} → {ans.get('value'):35s} ({ans.get('type')})")

    # Step 7: Support filter check
    print("\n" + "-"*100)
    print("SUPPORT FILTER VALIDATION (TASK 36 Minimal Fix)")
    print("-"*100)

    if target_feature and target_feature not in ['complete', None, 'location_laterality', 'location_cranio_caudal']:
        print(f"\nChecking if '{target_feature}' supports active diagnoses:")
        feature_has_support = False
        support_details = []

        for diagnosis in all_candidates:
            weight = get_evidence_weight(diagnosis, target_feature)
            support_status = "✓ SUPPORTS" if weight > 0 else "✗ EXCLUDES" if weight < 0 else "○ NEUTRAL"
            support_details.append((diagnosis, weight, support_status))
            print(f"  {diagnosis:30s}: {support_status:15s} (weight={weight:2d})")
            if weight > 0:
                feature_has_support = True

        if feature_has_support:
            print(f"\n✅ PASS: Feature '{target_feature}' is supported by at least one active diagnosis")
        else:
            print(f"\n❌ FAIL: Feature '{target_feature}' is excluded for ALL active diagnoses")
    else:
        print(f"\nN/A: target_feature = '{target_feature}' (not a clinical finding or workflow complete)")

    # Step 8: Candidate analysis
    print("\n" + "-"*100)
    print("CANDIDATE FEATURES ANALYSIS")
    print("-"*100)

    ggo_pattern = qe.patterns.get('ground_glass', {})
    related_findings = ggo_pattern.get('related_findings', [])

    print(f"\nGround Glass related_findings ({len(related_findings)}):")
    for rf in sorted(related_findings):
        print(f"  - {rf}")

    # Score each candidate
    print(f"\nCandidate scoring and support analysis:")
    candidates_with_support = []
    candidates_excluded = []

    for candidate in sorted(related_findings):
        if candidate in current_findings or f"no_{candidate}" in current_findings:
            continue  # Skip answered

        dv_score = qe._calculate_discriminating_value(candidate, current_findings)

        # Check support
        has_support = False
        support_weights = []
        for diagnosis in all_candidates:
            weight = get_evidence_weight(diagnosis, candidate)
            support_weights.append(weight)
            if weight > 0:
                has_support = True

        support_marker = "✓" if has_support else "✗"
        weight_str = f"weights={support_weights}"
        line = f"  {support_marker} {candidate:40s} DV={dv_score:.1f} {weight_str}"
        print(line)

        if has_support:
            candidates_with_support.append((candidate, dv_score))
        else:
            candidates_excluded.append((candidate, dv_score))

    # Step 9: Summary
    print("\n" + "="*100)
    print("SUMMARY & VALIDATION")
    print("="*100)

    print(f"\n✅ Supported candidates (can be selected): {len(candidates_with_support)}")
    if candidates_with_support:
        candidates_with_support.sort(key=lambda x: x[1], reverse=True)
        print(f"  Top 3:")
        for candidate, score in candidates_with_support[:3]:
            print(f"    - {candidate} (DV={score:.1f})")

    print(f"\n❌ Excluded candidates (filtered out): {len(candidates_excluded)}")
    if candidates_excluded:
        print(f"  {len(candidates_excluded)} features excluded because they oppose all active diagnoses")

    print(f"\n{'='*100}")
    print("CLINICAL VALIDATION")
    print("="*100)

    acceptable_features = {
        "consolidation", "interlobular_septal_thickening", "crazy_paving",
        "air_trapping", "mosaic_attenuation", "centrilobular_nodules",
        "subpleural_sparing", "pleural_effusion", "cardiomegaly", "peripheral_distribution",
        "reticulation", "traction_bronchiectasis", "honeycombing",
        "architectural_distortion", "air_bronchogram", "nodule"
    }

    checks = {
        "next_question_not_null": target_feature is not None,
        "allowed_answers_has_3_plus": len(allowed_answers) >= 3,
        "target_feature_is_acceptable": target_feature in acceptable_features or target_feature in ['complete'],
        "target_feature_supported": target_feature is None or feature_has_support if target_feature and target_feature not in ['complete'] else True,
    }

    print("\nValidation checks:")
    for check, passed in checks.items():
        status = "✅ PASS" if passed else "❌ FAIL"
        print(f"  {status}: {check}")

    all_passed = all(checks.values())

    print(f"\n{'OVERALL:':<20s} {'✅ ALL CHECKS PASS' if all_passed else '❌ SOME CHECKS FAILED'}")

    # Save results
    results = {
        "input": "Ground glass in bilateral lower lobes (location known)",
        "findings": list(current_findings),
        "active_diagnoses": all_candidates,
        "target_feature": target_feature,
        "question_type": question_type,
        "reason": reason,
        "allowed_answers_count": len(allowed_answers),
        "candidates_with_support": len(candidates_with_support),
        "candidates_excluded": len(candidates_excluded),
        "validation": checks
    }

    trace_file = project_root / "test_task37_after_location.json"
    with open(trace_file, 'w', encoding='utf-8') as f:
        json.dump(results, f, ensure_ascii=False, indent=2)

    print(f"\n✅ Results saved to: {trace_file}")

    return results, checks


if __name__ == "__main__":
    results, checks = test_ground_glass_after_location()
    all_passed = all(checks.values())
    sys.exit(0 if all_passed else 1)
