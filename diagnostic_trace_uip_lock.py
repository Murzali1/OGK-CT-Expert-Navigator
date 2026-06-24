"""
CRITICAL REGRESSION INVESTIGATION - UIP Lock Failure Analysis

Clinical scenario:
  honeycombing, traction_bronchiectasis_mild, basal_predominance,
  advanced_honeycombing, fine_reticulation, no_ground_glass_predominance,
  no_subpleural_sparing, no_symmetric_distribution

Expected: Lock activated after 5-7 questions
Actual: System continues asking checklist questions (ground_glass, air_trapping, etc)

Task: Trace complete execution path with all diagnostic info at each step.
"""

from src.core.workflow_engine import WorkflowEngine
from src.core.location_context import LocationState, LocationContext
import json


def print_section(title):
    """Print formatted section header."""
    print("\n" + "="*90)
    print(f"  {title}")
    print("="*90)


def print_evidence_scores(evidence_scores_list):
    """Print evidence scores in descending order."""
    if not evidence_scores_list:
        print("    [No evidence scores]")
        return

    sorted_scores = sorted(evidence_scores_list, key=lambda x: x.score, reverse=True)
    for score in sorted_scores:
        print(f"    {score.diagnosis:35s}: {score.score:7.1f}  (confidence: {score.confidence:.2f})")


def print_differential(differential):
    """Print differential diagnosis info."""
    if not differential:
        print("    [No differential]")
        return

    print(f"    Primary:      {differential.get('primary_candidate')}")
    print(f"    Alternatives: {differential.get('alternative_candidates', [])}")


def print_sufficiency(diagnostic_sufficiency):
    """Print sufficiency evaluation."""
    if not diagnostic_sufficiency:
        print("    [No sufficiency evaluation]")
        return

    print(f"    Sufficient:      {diagnostic_sufficiency.get('sufficient', False)}")
    print(f"    Confidence:      {diagnostic_sufficiency.get('confidence', 0.0):.2f}")
    print(f"    Required found:  {diagnostic_sufficiency.get('required_found', False)}")
    print(f"    Required:        {diagnostic_sufficiency.get('required_findings', [])}")
    print(f"    Supporting:      {diagnostic_sufficiency.get('supporting_found', [])}")
    print(f"    Excluded:        {diagnostic_sufficiency.get('excluded_found', [])}")


def print_diagnostic_lock(diagnostic_lock):
    """Print diagnostic lock status."""
    if not diagnostic_lock:
        print("    [No lock status]")
        return

    print(f"    Locked:          {diagnostic_lock.get('locked', False)}")
    print(f"    Leader:          {diagnostic_lock.get('leader')}")
    print(f"    Gap to leader:   {diagnostic_lock.get('gap_to_leader', 0.0):.1f}")
    print(f"    Closest competitor: {diagnostic_lock.get('closest_competitor')}")
    print(f"    Reason:          {diagnostic_lock.get('reason', 'N/A')}")


def analyze_lock_calculation(evidence_scores_list, findings):
    """
    Manually analyze lock calculation to understand why it's not activating.

    Lock should activate when: for ALL competitors,
    max_possible_score < leader_current_score
    """
    if not evidence_scores_list or len(evidence_scores_list) < 2:
        print("    [Insufficient scores to analyze lock]")
        return

    sorted_scores = sorted(evidence_scores_list, key=lambda x: x.score, reverse=True)
    leader = sorted_scores[0]
    leader_current_score = leader.score
    leader_diagnosis = leader.diagnosis

    print(f"\n    Lock Analysis:")
    print(f"    Leader: {leader_diagnosis} (current score: {leader_current_score:.1f})")
    print(f"\n    Competitors:")

    can_lock = True
    for competitor in sorted_scores[1:]:
        comp_diagnosis = competitor.diagnosis
        comp_current_score = competitor.score

        # Get all remaining unanswered features that could support this competitor
        from src.core.diagnostic_evidence_map import get_evidence_for_diagnosis
        evidence = get_evidence_for_diagnosis(comp_diagnosis)

        # Calculate remaining possible gains
        all_supporting = evidence.get('supporting', {})
        unanswered_gains = sum(
            weight for feature, weight in all_supporting.items()
            if feature not in findings
        )

        max_possible_score = comp_current_score + unanswered_gains

        can_beat_leader = max_possible_score > leader_current_score
        gap = leader_current_score - max_possible_score

        print(f"      {comp_diagnosis:35s}:")
        print(f"        Current score:          {comp_current_score:7.1f}")
        print(f"        Possible remaining gains: {unanswered_gains:7.1f}")
        print(f"        Max possible score:     {max_possible_score:7.1f}")
        print(f"        Leader score:           {leader_current_score:7.1f}")
        print(f"        Gap to leader:          {gap:7.1f}")
        print(f"        Can beat leader?        {can_beat_leader}")

        if can_beat_leader:
            can_lock = False
            print(f"        ❌ LOCK PREVENTED: {comp_diagnosis} can still reach {max_possible_score:.1f}")

    print(f"\n    Lock should activate? {can_lock}")
    return can_lock


def analyze_sufficiency(leading_diagnosis, findings, diagnostic_sufficiency):
    """Analyze why sufficiency is/isn't satisfied."""
    from src.core.diagnostic_evidence_map import get_evidence_for_diagnosis

    if not leading_diagnosis:
        print("    [No leading diagnosis to analyze]")
        return

    evidence = get_evidence_for_diagnosis(leading_diagnosis)

    print(f"\n    Sufficiency Analysis for {leading_diagnosis}:")
    print(f"    Current sufficiency: {diagnostic_sufficiency.get('sufficient', False)}")

    # Check required findings
    required = evidence.get('supporting', {})
    if not required:
        print("    [No required findings defined]")
        return

    required_found = [f for f in required if f in findings]
    required_missing = [f for f in required if f not in findings]

    print(f"    Required findings: {required_found} (found) + {required_missing} (missing)")

    # Show confidence breakdown
    confidence = diagnostic_sufficiency.get('confidence', 0.0)
    print(f"    Confidence score: {confidence:.2f} (threshold: 0.65)")
    print(f"    Sufficient? {confidence >= 0.65}")


# ============================================================================
# MAIN EXECUTION TRACE
# ============================================================================

print("\n")
print("█" * 90)
print("█  CRITICAL REGRESSION INVESTIGATION - UIP DIAGNOSTIC LOCK FAILURE")
print("█" * 90)

# Step 0: Define the clinical scenario
initial_findings = {
    "honeycombing",
    "traction_bronchiectasis",
    "basal_predominance",
    "advanced_honeycombing",
    "fine_reticulation",
}

excluded_features = {
    "ground_glass_predominance",
    "subpleural_sparing",
    "symmetric_distribution",
}

print("\nClinical Scenario:")
print(f"  Present findings:    {initial_findings}")
print(f"  Excluded findings:   {excluded_features}")

# Initialize workflow
workflow = WorkflowEngine()

# Initialize location state with no specific location (let system infer)
location_state = LocationState()

# ============================================================================
# STEP 1: Initial Finding Set
# ============================================================================

print_section("STEP 1: Initial Finding Set")
print(f"Findings: {initial_findings}")

result = workflow.execute_workflow(initial_findings, location_state=location_state)

# Extract diagnostic info
evidence_scores = result.get("differential", {}).get("evidence_scores_list", [])
differential = result.get("differential", {})
diagnostic_sufficiency = result.get("diagnostic_sufficiency", {})
diagnostic_lock = result.get("diagnostic_lock", {})
next_question = result.get("next_question", {})

print("\nEvidence Scores:")
print_evidence_scores(evidence_scores)

print("\nDifferential Ranking:")
print_differential(differential)

print("\nDiagnostic Sufficiency:")
print_sufficiency(diagnostic_sufficiency)

print("\nDiagnostic Lock Status:")
print_diagnostic_lock(diagnostic_lock)

print("\nNext Question:")
print(f"  Type: {next_question.get('type')}")
print(f"  Target: {next_question.get('target_feature')}")
print(f"  Question: {next_question.get('question')}")

# Analyze why lock didn't activate
analyze_lock_calculation(evidence_scores, initial_findings)

# Analyze sufficiency
leading_diagnosis = differential.get('primary_candidate')
analyze_sufficiency(leading_diagnosis, initial_findings, diagnostic_sufficiency)

# ============================================================================
# STEP 2: Add all positive UIP findings
# ============================================================================

step2_findings = initial_findings | {"bilateral_symmetric"}

print_section("STEP 2: Add bilateral_symmetric")
print(f"New finding: bilateral_symmetric")
print(f"Total findings: {step2_findings}")

result = workflow.execute_workflow(step2_findings, location_state=location_state)

evidence_scores = result.get("differential", {}).get("evidence_scores_list", [])
differential = result.get("differential", {})
diagnostic_sufficiency = result.get("diagnostic_sufficiency", {})
diagnostic_lock = result.get("diagnostic_lock", {})
next_question = result.get("next_question", {})

print("\nEvidence Scores:")
print_evidence_scores(evidence_scores)

print("\nDifferential Ranking:")
print_differential(differential)

print("\nDiagnostic Sufficiency:")
print_sufficiency(diagnostic_sufficiency)

print("\nDiagnostic Lock Status:")
print_diagnostic_lock(diagnostic_lock)

print("\nNext Question:")
print(f"  Type: {next_question.get('type')}")
print(f"  Target: {next_question.get('target_feature')}")

analyze_lock_calculation(evidence_scores, step2_findings)
leading_diagnosis = differential.get('primary_candidate')
analyze_sufficiency(leading_diagnosis, step2_findings, diagnostic_sufficiency)

# ============================================================================
# STEP 3: Add architectural_distortion
# ============================================================================

step3_findings = step2_findings | {"architectural_distortion"}

print_section("STEP 3: Add architectural_distortion")
print(f"New finding: architectural_distortion")
print(f"Total findings: {step3_findings}")

result = workflow.execute_workflow(step3_findings, location_state=location_state)

evidence_scores = result.get("differential", {}).get("evidence_scores_list", [])
differential = result.get("differential", {})
diagnostic_sufficiency = result.get("diagnostic_sufficiency", {})
diagnostic_lock = result.get("diagnostic_lock", {})
next_question = result.get("next_question", {})

print("\nEvidence Scores:")
print_evidence_scores(evidence_scores)

print("\nDifferential Ranking:")
print_differential(differential)

print("\nDiagnostic Sufficiency:")
print_sufficiency(diagnostic_sufficiency)

print("\nDiagnostic Lock Status:")
print_diagnostic_lock(diagnostic_lock)

print("\nNext Question:")
print(f"  Type: {next_question.get('type')}")
print(f"  Target: {next_question.get('target_feature')}")

analyze_lock_calculation(evidence_scores, step3_findings)
leading_diagnosis = differential.get('primary_candidate')
analyze_sufficiency(leading_diagnosis, step3_findings, diagnostic_sufficiency)

# ============================================================================
# STEP 4: Add subpleural_distribution
# ============================================================================

step4_findings = step3_findings | {"subpleural_distribution"}

print_section("STEP 4: Add subpleural_distribution")
print(f"New finding: subpleural_distribution")
print(f"Total findings: {step4_findings}")

result = workflow.execute_workflow(step4_findings, location_state=location_state)

evidence_scores = result.get("differential", {}).get("evidence_scores_list", [])
differential = result.get("differential", {})
diagnostic_sufficiency = result.get("diagnostic_sufficiency", {})
diagnostic_lock = result.get("diagnostic_lock", {})
next_question = result.get("next_question", {})

print("\nEvidence Scores:")
print_evidence_scores(evidence_scores)

print("\nDifferential Ranking:")
print_differential(differential)

print("\nDiagnostic Sufficiency:")
print_sufficiency(diagnostic_sufficiency)

print("\nDiagnostic Lock Status:")
print_diagnostic_lock(diagnostic_lock)

print("\nNext Question:")
print(f"  Type: {next_question.get('type')}")
print(f"  Target: {next_question.get('target_feature')}")

analyze_lock_calculation(evidence_scores, step4_findings)
leading_diagnosis = differential.get('primary_candidate')
analyze_sufficiency(leading_diagnosis, step4_findings, diagnostic_sufficiency)

# ============================================================================
# STEP 5: What if we explicitly exclude competing diagnoses?
# ============================================================================

step5_findings = step4_findings | {"no_air_trapping", "no_mosaic_attenuation", "no_centrilobular_nodules"}

print_section("STEP 5: Explicitly exclude HP discriminators")
print(f"New findings: no_air_trapping, no_mosaic_attenuation, no_centrilobular_nodules")
print(f"Total findings: {step5_findings}")

result = workflow.execute_workflow(step5_findings, location_state=location_state)

evidence_scores = result.get("differential", {}).get("evidence_scores_list", [])
differential = result.get("differential", {})
diagnostic_sufficiency = result.get("diagnostic_sufficiency", {})
diagnostic_lock = result.get("diagnostic_lock", {})
next_question = result.get("next_question", {})

print("\nEvidence Scores:")
print_evidence_scores(evidence_scores)

print("\nDifferential Ranking:")
print_differential(differential)

print("\nDiagnostic Sufficiency:")
print_sufficiency(diagnostic_sufficiency)

print("\nDiagnostic Lock Status:")
print_diagnostic_lock(diagnostic_lock)

print("\nNext Question:")
print(f"  Type: {next_question.get('type')}")
print(f"  Target: {next_question.get('target_feature')}")

analyze_lock_calculation(evidence_scores, step5_findings)
leading_diagnosis = differential.get('primary_candidate')
analyze_sufficiency(leading_diagnosis, step5_findings, diagnostic_sufficiency)

# ============================================================================
# FINAL ANALYSIS
# ============================================================================

print_section("SUMMARY OF FINDINGS")

print("""
KEY OBSERVATIONS:

1. EVIDENCE SCORING: Is UIP receiving maximum points for available findings?

2. LOCK MECHANISM: Why aren't competitors mathematically eliminated?
   - Check: What remaining gains could HP/NSIP achieve?
   - Check: What unanswered features support competitors?

3. SUFFICIENCY MECHANISM: Why doesn't UIP reach 0.65 confidence?
   - Check: What required findings are missing for UIP?
   - Check: How is confidence calculated?

4. QUESTION SELECTION: Why is system asking checklist questions?
   - Check: Is syndrome filtering active?
   - Check: Is diagnostic value ranking working?
   - Check: Are ground_glass/air_trapping truly allowed?

ROOT CAUSE HYPOTHESIS:

The system is likely continuing to ask questions because:

A) LOCK FAILURE: Competitors still have significant remaining gain potential
   - HP: Could gain from air_trapping, mosaic, centrilobular (not yet answered)
   - NSIP: Could gain from subpleural_sparing, ground_glass (not yet answered)

B) SUFFICIENCY FAILURE: UIP missing required findings
   - Need to check UIP sufficiency profile
   - Gap between required/supporting findings

C) QUESTION SELECTION: Not respecting "rule out competitors" logic
   - System asking about findings that DON'T discriminate
   - Should ask: "Is air_trapping absent?" (proves NOT HP)
   - Instead asking: "Is ground_glass present?" (not relevant to UIP)

ARCHITECTURAL ISSUE:

The diagnostic reasoning should follow:

Current scores established (UIP leading)
→ Calculate max_possible for each competitor
→ If all competitors < leader → LOCK
→ If not locked → Ask discriminators for closest competitor
→ NOT: Ask generic checklist findings
""")

print_section("END OF DIAGNOSTIC TRACE")
