"""
REALITY CHECK: Complete execution trace of live workflow

Goal: Identify exactly where Phase 5 (Diagnostic Lock) fails to stop questioning

Test scenario:
- ground_glass
- subpleural_sparing
- air_trapping
- mosaic_attenuation

Expected: Lock should activate (HP diagnosis secured)
Actual: Workflow continues asking 14-20 more questions

Task: Full trace of execution order with evidence at each step
"""

import json
from src.core.workflow_engine import WorkflowEngine
from src.core.diagnostic_lock_engine import DiagnosticLockEngine

# Initial findings that should trigger early lock for HP
initial_findings = {
    "ground_glass_predominance",
    "subpleural_sparing",
    "air_trapping",
    "mosaic_attenuation",
}

print("=" * 80)
print("EXECUTION TRACE: Live Workflow Early Lock Verification")
print("=" * 80)
print()
print(f"INITIAL FINDINGS: {initial_findings}")
print()

# Initialize workflow
workflow = WorkflowEngine()

# Execute workflow with tracing
print("STEP 1: Evidence Scoring")
print("-" * 80)

evidence_scores = workflow.evidence_engine.recalculate(initial_findings)
print(f"Evidence scores returned: {type(evidence_scores)} with {len(evidence_scores)} items")

for i, score in enumerate(evidence_scores):
    print(f"  [{i}] {score.diagnosis}: {score.score} (confidence: {score.confidence})")

print()
print("STEP 2: Convert to Differential")
print("-" * 80)

differential_early = workflow._convert_evidence_to_differential(evidence_scores)
print(f"Differential type: {type(differential_early)}")
print(f"Primary: {differential_early.get('primary_candidate')}")
print(f"Alternatives: {differential_early.get('alternative_candidates')}")

print()
print("STEP 3: Pass to Question Engine for Selection")
print("-" * 80)

# Manually call select_next_question WITH evidence_scores to trace what happens
print(f"Calling select_next_question with:")
print(f"  - current_findings: {initial_findings}")
print(f"  - evidence_scores: {len(evidence_scores)} scores")
print(f"  - evidence_scores type: {type(evidence_scores)}")
print(f"  - evidence_scores[0]: {evidence_scores[0] if evidence_scores else 'EMPTY'}")

next_question = workflow.question_engine.select_next_question(
    current_findings=initial_findings,
    pattern_state={},
    clinical_facts_registry=None,
    differential=differential_early,
    location_state=None,
    evidence_scores=evidence_scores  # THIS IS THE KEY - is it being used?
)

print(f"Returned question type: {next_question.get('type')}")
print(f"Returned question target: {next_question.get('target_feature')}")

print()
print("STEP 4: Diagnostic Lock Check (called AFTER question selection)")
print("-" * 80)

# This happens AFTER question is selected - not before!
# Create scores dict from evidence_scores
scores_dict = {hyp.diagnosis: hyp.score for hyp in evidence_scores}
print(f"Scores dict: {scores_dict}")

lock_engine = DiagnosticLockEngine()
can_change, reason = lock_engine.can_any_remaining_question_change_leader(
    scores_dict,
    initial_findings,
    initial_findings
)

print(f"Can any remaining question change leader? {can_change}")
print(f"Reason: {reason}")
print()

# Get detailed lock status
lock_status = lock_engine.get_lock_status(
    scores_dict,
    initial_findings,
    initial_findings
)

print("Lock Status Details:")
for key, value in lock_status.items():
    print(f"  {key}: {value}")

print()
print("=" * 80)
print("ANALYSIS")
print("=" * 80)
print()

print("ARCHITECTURAL EXPECTATION:")
print("  request")
print("  → evidence_engine.recalculate()")
print("  → differential calculation")
print("  → diagnostic_lock_engine.can_any_remaining_question_change_leader()")
print("  → IF lock → return type='complete'")
print("  → ELSE → select_next_question()")
print()

print("ACTUAL EXECUTION ORDER (from code):")
print("  workflow_engine.execute_workflow() at line 85:")
print("    1. Line 85: evidence_scores = evidence_engine.recalculate(findings)")
print("    2. Line 86: differential_early = _convert_evidence_to_differential()")
print("    3. Line 89: next_question = question_engine.select_next_question(..., evidence_scores=evidence_scores)")
print("    4. Line 113: report_result = report_engine.generate_report()")
print("    5. Line 132-158: diagnostic_lock = diagnostic_lock_engine.get_lock_status()")
print("    6. Line 166: return with next_question (already selected)")
print()

print("PROBLEM:")
print(f"  ✗ Lock check happens at line 132-158")
print(f"  ✗ Question selection happens at line 89")
print(f"  ✗ Lock status is calculated but NOT used to override selected question")
print(f"  ✗ Even if lock activates, next_question already selected and returned")
print()

print("QUESTION ENGINE LOCK CHECK (lines 133-154):")
print("  IF evidence_scores AND len(evidence_scores) > 1:")
print("    scores_dict = {hyp.diagnosis: hyp.score for hyp in evidence_scores}")
print("    can_change, reason = lock_engine.can_any_remaining_question_change_leader(...)")
print("    IF NOT can_change:")
print("      RETURN type='complete'")
print()

print(f"Question engine received evidence_scores? {evidence_scores is not None and len(evidence_scores) > 0}")
print(f"Evidence scores count: {len(evidence_scores)}")
print(f"Condition 'len(evidence_scores) > 1'? {len(evidence_scores) > 1}")

if evidence_scores and len(evidence_scores) > 1:
    print("✓ Lock check in question_engine SHOULD have executed")
else:
    print("✗ Lock check in question_engine DID NOT execute (condition failed)")

print()
print("VERIFICATION: Did question_engine early-exit check work?")

# Manually test question engine's own lock check logic
print()
print("Testing question engine's internal lock check logic:")

if evidence_scores and len(evidence_scores) > 1:
    qe_scores = {hyp.diagnosis: hyp.score for hyp in evidence_scores}
    qe_can_change, qe_reason = workflow.question_engine.diagnostic_lock_engine.can_any_remaining_question_change_leader(
        qe_scores, initial_findings, initial_findings
    )
    print(f"  Question Engine sees: can_change={qe_can_change}")
    print(f"  Reason: {qe_reason}")

    if not qe_can_change:
        print("  ✓ Lock SHOULD have activated in question_engine")
        print("  But returned next_question.type =", next_question.get('type'))
        if next_question.get('type') != 'complete':
            print("  ✗ MISMATCH: Lock should have returned type='complete'")
else:
    print("  ✗ Question engine lock check condition failed")

print()
print("=" * 80)
print("HYPOTHESIS TEST")
print("=" * 80)
print()

print("A. Lock called AFTER question selection?")
print(f"   ✓ YES - Line 89 selects question, Line 132-158 calculates lock")
print()

print("B. Question Engine receives evidence_scores?")
print(f"   {'✓ YES' if evidence_scores else '✗ NO'} - passed at line 95")
print()

print("C. Question Engine ignores lock status?")
if next_question.get('type') == 'complete':
    print("   ✗ NO - Returns complete correctly")
else:
    print(f"   ✓ YES - Returns type='{next_question.get('type')}' instead of 'complete'")
print()

print("D. Differential empty?")
print(f"   {'✗ YES' if not differential_early.get('primary_candidate') else '✓ NO'}")
print()

print("E. Lock threshold impossible?")
lock_possible = can_change is False
print(f"   {'✗ YES (lock never activates)' if lock_possible else '✓ NO (lock can activate)'}")
print(f"   Current state: can_change={can_change}")

print()
print("=" * 80)
print("CONCLUSION")
print("=" * 80)
print()

if next_question.get('type') != 'complete':
    print("CRITICAL: Lock check in question_engine did NOT return complete")
    print()
    print("LIKELY ROOT CAUSE:")

    if not (evidence_scores and len(evidence_scores) > 1):
        print("  • Evidence scores not passed or empty")
        print("    → Lock check condition FAILED")
    else:
        # Check if question_engine actually does the lock check
        print("  • Evidence scores passed correctly")
        print("  • But question_engine returned non-complete type")
        print("  • Possible causes:")
        print("    1. Lock check happens but result is ignored")
        print("    2. Early exit condition not reached")
        print("    3. Lock check buggy/returns wrong result")
else:
    print("SUCCESS: Lock check activated and returned complete")
