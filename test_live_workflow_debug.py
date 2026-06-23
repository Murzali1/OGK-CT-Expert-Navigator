"""
LIVE WORKFLOW DEBUG TEST

Exact scenario from user report:

Pattern: ground_glass
Location answers:
  - laterality = right
  - cranio_caudal = lower
  - axial_distribution = subpleural
  - extent = focal
  - symmetry = symmetric

Debug logging will trace:
1. LocationEvidenceAdapter adjustments (after line 147 in workflow_engine.py)
2. Differential passed to QuestionEngine (before line 155 in workflow_engine.py)
3. QuestionEngine.select_next_question() execution (inside question_engine.py line 137)

Observation: System asks ILD discriminators (subpleural_sparing, air_trapping, etc.)
Expected: Should ask consolidation/reticulation/fibrosis/infection signs

Debug output will show:
- Raw findings
- Location context
- Evidence scores BEFORE location adapter
- Evidence scores AFTER location adapter
- Differential passed to QuestionEngine
- What QuestionEngine receives and decides
"""

import logging
from src.core.workflow_engine import WorkflowEngine
from src.core.location_context import LocationContext, LocationState

# Enable DEBUG level logging to see all debug output
logging.basicConfig(
    level=logging.DEBUG,
    format='%(message)s'
)

print("\n" + "="*80)
print("LIVE WORKFLOW DEBUG TEST - Exact User Scenario")
print("="*80)
print("\nScenario:")
print("  Finding: ground_glass_predominance")
print("  Location: right, lower, subpleural, focal, symmetric")
print("\nExpected: Focal location should suppress diffuse ILD")
print("Actual observation: System asks ILD discriminators\n")
print("Running workflow with DEBUG logging enabled...\n")

# Initialize workflow
workflow = WorkflowEngine()

# Create location state - EXACT SCENARIO
location_state = LocationState()
location_state.location_context = LocationContext(
    laterality="right",
    cranio_caudal="lower",
    axial_distribution="subpleural",
    extent="focal",
    symmetry="symmetric"
)
location_state.answered_fields = {
    "laterality",
    "cranio_caudal",
    "axial_distribution",
    "extent",
    "symmetry"
}

findings = {"ground_glass_predominance"}

# Execute workflow - will trigger all debug logging
result = workflow.execute_workflow(findings, location_state=location_state)

print("\n" + "="*80)
print("WORKFLOW RESULT")
print("="*80)

next_q = result.get("next_question", {})
print(f"\n❓ QUESTION SELECTED: {next_q.get('target_feature')}")
print(f"   Type: {next_q.get('type')}")
print(f"   Question: {next_q.get('question')}")
print(f"   Reason: {next_q.get('reason')}")

print("\n" + "="*80)
print("DEBUG OUTPUT ANALYSIS ABOVE")
print("="*80)
print("""
Look for these debug sections in output above:

1. ========== LOCATION DEBUG ==========
   Shows:
   - Raw findings
   - Location context
   - Evidence scores BEFORE location adapter
   - Evidence scores AFTER location adapter

2. ========== QUESTION ENGINE INPUT ==========
   Shows:
   - Differential passed to QuestionEngine
   - Top diagnosis sent to QuestionEngine

3. ========== QUESTION ENGINE TRACE ==========
   Shows:
   - What QuestionEngine receives
   - Location state it sees
   - Differential it processes

VERIFICATION CHECKLIST:
☐ Did LocationEvidenceAdapter adjust scores?
☐ Are evidence scores different BEFORE vs AFTER?
☐ Is adjusted differential passed to QuestionEngine?
☐ Does QuestionEngine receive correct location_state?
☐ Why does QuestionEngine still launch ILD discriminators?
""")
