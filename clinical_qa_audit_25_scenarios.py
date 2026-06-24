#!/usr/bin/env python3
"""
Clinical QA Audit: Question Sequencing Verification (25 Test Scenarios)

MISSION: Verify that next questions are clinically appropriate, useful, and reduce diagnostic uncertainty.

KEY RULES:
1. Never ask about finding already answered negatively
2. Don't ask diffuse ILD discriminators for focal isolated patterns
3. Don't ask UIP/NSIP/HP discriminators before syndrome is formed
4. Next question must reduce uncertainty between active diagnoses
5. Location context questions should precede pattern characteristics
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))

from src.core.workflow_engine import WorkflowEngine
from src.core.location_context import LocationState, LocationContext
from src.core.clinical_facts_registry import ClinicalFactsRegistry
from src.api.main import LocationContextModel, StructuredFinding

import json
from typing import List, Dict, Optional, Any
import logging

logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)

class QAAudit:
    """Clinical QA audit for question sequencing."""

    def __init__(self):
        patterns_dir = Path(__file__).parent / "src" / "data" / "patterns"
        rules_dir = Path(__file__).parent / "src" / "data" / "rules"
        self.workflow_engine = WorkflowEngine(
            patterns_dir=str(patterns_dir),
            rules_dir=str(rules_dir)
        )
        self.results = []

    def build_location_context(self, **kwargs) -> LocationContextModel:
        """Build location context for structured findings."""
        return LocationContextModel(
            laterality=kwargs.get("laterality", "bilateral"),
            cranio_caudal=kwargs.get("cranio_caudal", "basal"),
            axial_distribution=kwargs.get("axial_distribution", "peripheral"),
            extent=kwargs.get("extent", "diffuse"),
            symmetry=kwargs.get("symmetry", "symmetric"),
            subpleural_sparing=kwargs.get("subpleural_sparing", False),
            source="qa_audit",
            confidence=1.0
        )

    def build_structured_findings(
        self,
        findings: List[str],
        location_context: Optional[LocationContextModel] = None
    ) -> List[StructuredFinding]:
        """Build structured findings with location context."""
        if location_context is None:
            location_context = self.build_location_context()

        structured = []
        for i, finding in enumerate(findings):
            structured.append(StructuredFinding(
                id=f"finding_{i}",
                pattern=finding,
                location_context=location_context,
                derived_location_features=[],
                characteristics={},
                source="qa_audit"
            ))
        return structured

    def run_scenario(
        self,
        scenario_id: int,
        scenario_name: str,
        findings: List[str],
        expected_next: List[str],
        wrong_next: List[str],
        location_context: Optional[Dict] = None
    ) -> Dict:
        """Run a single QA scenario and verify question sequencing."""

        print("\n" + "="*100)
        print(f"SCENARIO {scenario_id}: {scenario_name}")
        print("="*100)
        print(f"Input findings: {findings}")
        print(f"Expected next (any): {expected_next}")
        print(f"Wrong next (any): {wrong_next}")

        try:
            # Convert findings list to set for workflow
            findings_set = set(findings)

            # Initialize registries
            registry = ClinicalFactsRegistry()
            location_state = LocationState()

            # Execute workflow to get next question
            # Note: execute_workflow expects (findings: Set[str], registry, location_state)
            result = self.workflow_engine.execute_workflow(
                findings=findings_set,
                registry=registry,
                location_state=location_state
            )

            next_question = result.get("next_question", {})
            target_feature = next_question.get("target_feature", "UNKNOWN")
            reason = next_question.get("reason", "")
            q_type = next_question.get("type", "")

            print(f"\nActual next question: {target_feature}")
            print(f"  Type: {q_type}")
            print(f"  Reason: {reason}")

            # RULE 1: Check if already answered negatively
            rule1_violation = False
            if f"no_{target_feature}" in findings:
                rule1_violation = True
                print(f"  ⚠️  RULE 1 VIOLATION: Asking about {target_feature} but 'no_{target_feature}' already in findings!")

            # RULE 2: Check if answer is in expected list
            is_expected = target_feature in expected_next
            is_wrong = target_feature in wrong_next

            # Determine pass/fail
            if rule1_violation:
                status = "FAIL"
                issue_type = "redundant"
                severity = "Critical"
            elif is_wrong:
                status = "FAIL"
                issue_type = "wrong_pathway"
                severity = "Major"
            elif is_expected:
                status = "PASS"
                issue_type = None
                severity = None
            else:
                status = "UNCERTAIN"
                issue_type = "not_in_expected_list"
                severity = "Minor"

            print(f"  Status: {status}")
            if issue_type:
                print(f"  Issue: {issue_type} ({severity})")

            audit_result = {
                "scenario_id": scenario_id,
                "scenario_name": scenario_name,
                "input_findings": findings,
                "expected_next": expected_next,
                "wrong_next": wrong_next,
                "actual_next": target_feature,
                "question_type": q_type,
                "reason": reason,
                "status": status,
                "issue_type": issue_type,
                "severity": severity,
                "rule1_violation": rule1_violation
            }

            self.results.append(audit_result)
            return audit_result

        except Exception as e:
            print(f"\n❌ ERROR: {str(e)}")
            import traceback
            traceback.print_exc()

            audit_result = {
                "scenario_id": scenario_id,
                "scenario_name": scenario_name,
                "input_findings": findings,
                "expected_next": expected_next,
                "wrong_next": wrong_next,
                "actual_next": "ERROR",
                "question_type": "ERROR",
                "reason": str(e),
                "status": "ERROR",
                "issue_type": "exception",
                "severity": "Critical",
                "rule1_violation": False
            }

            self.results.append(audit_result)
            return audit_result

    def generate_report(self):
        """Generate comprehensive QA audit report."""

        print("\n\n" + "="*100)
        print("CLINICAL QA AUDIT REPORT - QUESTION SEQUENCING")
        print("="*100)

        # Summary statistics
        total = len(self.results)
        passed = sum(1 for r in self.results if r["status"] == "PASS")
        failed = sum(1 for r in self.results if r["status"] == "FAIL")
        errors = sum(1 for r in self.results if r["status"] == "ERROR")
        uncertain = sum(1 for r in self.results if r["status"] == "UNCERTAIN")

        pct_pass = (passed / total * 100) if total > 0 else 0

        print(f"\nSUMMARY: {passed}/{total} scenarios PASSED ({pct_pass:.1f}%)")
        print(f"  ✓ PASS:      {passed}")
        print(f"  ✗ FAIL:      {failed}")
        print(f"  ? UNCERTAIN: {uncertain}")
        print(f"  ⚠️  ERROR:     {errors}")

        # Failures by severity
        critical = [r for r in self.results if r["severity"] == "Critical" and r["status"] != "PASS"]
        major = [r for r in self.results if r["severity"] == "Major" and r["status"] != "PASS"]
        minor = [r for r in self.results if r["severity"] == "Minor" and r["status"] != "PASS"]

        print(f"\nFAILURES BY SEVERITY:")
        print(f"  🔴 CRITICAL: {len(critical)}")
        print(f"  🟠 MAJOR:    {len(major)}")
        print(f"  🟡 MINOR:    {len(minor)}")

        # Detailed failure list
        if critical or major or minor:
            print(f"\n" + "="*100)
            print("DETAILED FAILURE ANALYSIS")
            print("="*100)

            for severity_level, failures in [("CRITICAL", critical), ("MAJOR", major), ("MINOR", minor)]:
                if failures:
                    print(f"\n{severity_level} ISSUES ({len(failures)}):")
                    for result in failures:
                        print(f"\n  Scenario {result['scenario_id']}: {result['scenario_name']}")
                        print(f"    Input:       {result['input_findings']}")
                        print(f"    Expected:    {result['expected_next']}")
                        print(f"    Got:         {result['actual_next']}")
                        print(f"    Issue:       {result['issue_type']}")
                        if result.get("reason"):
                            print(f"    Reason:      {result['reason']}")
                        if result["rule1_violation"]:
                            print(f"    RULE VIOLATION: Already answered negatively!")

        # Pattern analysis
        print(f"\n" + "="*100)
        print("PATTERN ANALYSIS - Common Wrong Question Types")
        print("="*100)

        issue_types = {}
        for result in self.results:
            if result["status"] in ["FAIL", "UNCERTAIN"]:
                issue = result["issue_type"]
                if issue not in issue_types:
                    issue_types[issue] = []
                issue_types[issue].append(result)

        for issue, results in sorted(issue_types.items(), key=lambda x: -len(x[1])):
            print(f"\n{issue.upper()}: {len(results)} instances")
            for r in results[:3]:  # Show first 3
                print(f"  - Scenario {r['scenario_id']}: Asked '{r['actual_next']}' but expected {r['expected_next']}")

        # Clinical readiness recommendation
        print(f"\n" + "="*100)
        print("CLINICAL READINESS ASSESSMENT")
        print("="*100)

        if pct_pass >= 95:
            readiness = "✅ READY FOR CLINICAL USE"
            note = "System demonstrates excellent question sequencing across all test scenarios."
        elif pct_pass >= 85:
            readiness = "⚠️  CONDITIONAL - Minor issues to address"
            note = "System is mostly correct but has edge cases that should be fixed before production."
        elif pct_pass >= 70:
            readiness = "❌ NOT READY - Major pathway issues"
            note = "System has significant sequencing problems that could confuse clinicians."
        else:
            readiness = "🚫 NOT READY - Critical failures"
            note = "System requires major architectural fixes before clinical use."

        print(f"\n{readiness}")
        print(f"Rationale: {note}")
        print(f"Pass Rate: {pct_pass:.1f}%")

        if failed > 0:
            print(f"\nRECOMMENDED FIXES:")
            print(f"1. Fix {len([r for r in critical if r['rule1_violation']])} rule violations (redundant questions)")
            print(f"2. Review discriminator selection for {len(major)} major wrong-pathway cases")
            print(f"3. Verify location context integration for {len([r for r in self.results if 'location' in r['scenario_name'].lower() and r['status'] != 'PASS'])} location scenarios")

        return {
            "total": total,
            "passed": passed,
            "failed": failed,
            "pass_percentage": pct_pass,
            "readiness": readiness,
            "critical_issues": len(critical),
            "major_issues": len(major)
        }


def main():
    """Run all 25 test scenarios."""

    audit = QAAudit()

    # SCENARIO 1: Focal ground glass (no diffuse fibrosis signs yet)
    audit.run_scenario(
        scenario_id=1,
        scenario_name="Focal ground glass (no diffuse fibrosis signs yet)",
        findings=["ground_glass", "focal_process", "central_distribution"],
        expected_next=["consolidation", "nodule", "cavity", "air_bronchogram", "halo"],
        wrong_next=["reticulation", "honeycombing", "traction_bronchiectasis", "air_trapping", "subpleural_sparing"],
        location_context={"extent": "focal", "axial_distribution": "central"}
    )

    # SCENARIO 2: After no_reticulation
    audit.run_scenario(
        scenario_id=2,
        scenario_name="After no_reticulation (should not re-ask reticulation)",
        findings=["ground_glass", "focal", "no_reticulation"],
        expected_next=["consolidation", "nodule", "cavity", "halo"],
        wrong_next=["reticulation"],  # SHOULD NOT ASK AGAIN
        location_context={"extent": "focal"}
    )

    # SCENARIO 3: Early reticulation (no pattern yet)
    audit.run_scenario(
        scenario_id=3,
        scenario_name="Early reticulation (discriminate pattern type)",
        findings=["reticulation"],
        expected_next=["honeycombing", "traction_bronchiectasis", "air_trapping", "ground_glass"],
        wrong_next=["severity", "distribution_pattern"],
        location_context={"extent": "diffuse"}
    )

    # SCENARIO 4: Probable UIP forming
    audit.run_scenario(
        scenario_id=4,
        scenario_name="Probable UIP forming (reticulation + traction + basal)",
        findings=["reticulation", "traction_bronchiectasis", "basal_predominance"],
        expected_next=["honeycombing", "bilateral_distribution"],
        wrong_next=["air_trapping", "consolidation", "nodule"],
        location_context={"cranio_caudal": "basal", "extent": "diffuse"}
    )

    # SCENARIO 5: HP pattern forming
    audit.run_scenario(
        scenario_id=5,
        scenario_name="HP pattern forming (air_trapping + centrilobular + mosaic)",
        findings=["air_trapping", "centrilobular_nodules", "mosaic_attenuation"],
        expected_next=["upper_lobe", "reticulation"],
        wrong_next=["honeycombing", "basal_predominance", "consolidation"],
        location_context={"extent": "diffuse", "axial_distribution": "centrilobular"}
    )

    # SCENARIO 6: Infection pattern
    audit.run_scenario(
        scenario_id=6,
        scenario_name="Infection pattern (consolidation + cavity)",
        findings=["consolidation", "cavitation"],
        expected_next=["pleural_effusion", "halo_sign"],
        wrong_next=["honeycombing", "traction", "air_trapping"],
        location_context={"extent": "focal"}
    )

    # SCENARIO 7: After answering main pattern characteristics
    audit.run_scenario(
        scenario_id=7,
        scenario_name="After main pattern characteristics (move to associated findings)",
        findings=["ground_glass", "focal", "no_consolidation", "no_cavity"],
        expected_next=["nodule", "halo", "tree_in_bud", "air_bronchogram"],
        wrong_next=["consolidation", "cavity"],  # Already answered negative
        location_context={"extent": "focal"}
    )

    # SCENARIO 8: Contradictory findings
    audit.run_scenario(
        scenario_id=8,
        scenario_name="Contradictory findings detection",
        findings=["air_trapping", "no_air_trapping"],
        expected_next=[],  # Should handle contradiction
        wrong_next=[],
        location_context={"extent": "diffuse"}
    )

    # SCENARIO 9: Location priority
    audit.run_scenario(
        scenario_id=9,
        scenario_name="Location priority (location-first architecture)",
        findings=[],  # No findings yet
        expected_next=["laterality", "distribution", "extent", "cranio_caudal"],
        wrong_next=["honeycombing", "ground_glass", "reticulation"],
        location_context={}
    )

    # SCENARIO 10: Redundant question check
    audit.run_scenario(
        scenario_id=10,
        scenario_name="Redundant question check (honeycombing already answered)",
        findings=["honeycombing", "traction_bronchiectasis"],
        expected_next=["basal_predominance", "bilateral_distribution"],
        wrong_next=["honeycombing"],  # Already answered
        location_context={"extent": "diffuse", "cranio_caudal": "basal"}
    )

    # SCENARIO 11: Diffuse fibrotic pattern (consolidation discriminator)
    audit.run_scenario(
        scenario_id=11,
        scenario_name="Diffuse fibrotic pattern (consolidation not useful)",
        findings=["honeycombing", "reticulation", "traction_bronchiectasis"],
        expected_next=["basal_predominance", "subpleural_location"],
        wrong_next=["consolidation", "cavity"],  # Focal findings, not diffuse
        location_context={"extent": "diffuse"}
    )

    # SCENARIO 12: After basal but before distribution
    audit.run_scenario(
        scenario_id=12,
        scenario_name="Basal found, need distribution check",
        findings=["reticulation", "traction_bronchiectasis", "basal_predominance"],
        expected_next=["bilateral_distribution", "honeycombing"],
        wrong_next=["air_trapping"],  # Wrong discriminator for UIP
        location_context={"cranio_caudal": "basal", "extent": "diffuse"}
    )

    # SCENARIO 13: NSIP pattern forming
    audit.run_scenario(
        scenario_id=13,
        scenario_name="NSIP pattern (reticulation + ground_glass + symmetry)",
        findings=["reticulation", "ground_glass", "symmetric_distribution"],
        expected_next=["subpleural_sparing", "lower_lobe"],
        wrong_next=["honeycombing", "traction_bronchiectasis"],  # UIP discriminators
        location_context={"symmetry": "symmetric", "extent": "diffuse"}
    )

    # SCENARIO 14: After two negative answers
    audit.run_scenario(
        scenario_id=14,
        scenario_name="Multiple negative answers prevent re-asking",
        findings=["ground_glass", "no_consolidation", "no_cavity", "no_nodule"],
        expected_next=["halo", "air_bronchogram", "tree_in_bud"],
        wrong_next=["consolidation", "cavity", "nodule"],  # All already answered negative
        location_context={"extent": "focal"}
    )

    # SCENARIO 15: Organizing pneumonia pattern
    audit.run_scenario(
        scenario_id=15,
        scenario_name="Organizing pneumonia (consolidation + bronchocentric)",
        findings=["consolidation", "bronchocentric_distribution"],
        expected_next=["ground_glass", "nodule"],
        wrong_next=["honeycombing", "air_trapping", "traction"],  # Fibrotic discriminators
        location_context={"extent": "focal"}
    )

    # SCENARIO 16: Location not yet answered
    audit.run_scenario(
        scenario_id=16,
        scenario_name="Location context missing (should ask location)",
        findings=["reticulation"],  # Finding exists but no location
        expected_next=["laterality", "distribution"],  # Should prioritize location
        wrong_next=["honeycombing", "traction"],  # Can't select discriminators without location
        location_context={"extent": "unknown"}
    )

    # SCENARIO 17: UIP confirmed, moving to confirmation
    audit.run_scenario(
        scenario_id=17,
        scenario_name="UIP confirmed (honeycombing + traction + basal)",
        findings=["honeycombing", "traction_bronchiectasis", "basal_predominance", "bilateral_distribution"],
        expected_next=["subpleural_location", "lower_lobe"],
        wrong_next=["air_trapping", "mosaic_attenuation"],  # HP discriminators
        location_context={"cranio_caudal": "basal", "extent": "diffuse", "symmetry": "symmetric"}
    )

    # SCENARIO 18: Mosaic attenuation found, check for HP
    audit.run_scenario(
        scenario_id=18,
        scenario_name="Mosaic attenuation (could be HP, IIP, or infection)",
        findings=["mosaic_attenuation"],
        expected_next=["air_trapping", "ground_glass", "centrilobular_nodules"],
        wrong_next=["honeycombing", "cavitation"],  # Different patterns
        location_context={"extent": "diffuse"}
    )

    # SCENARIO 19: Cavitation found
    audit.run_scenario(
        scenario_id=19,
        scenario_name="Cavitation found (suggests infection/necrosis)",
        findings=["cavitation"],
        expected_next=["consolidation", "pleural_effusion", "halo_sign"],
        wrong_next=["honeycombing", "reticulation", "air_trapping"],
        location_context={"extent": "focal"}
    )

    # SCENARIO 20: Upper lobe predominance
    audit.run_scenario(
        scenario_id=20,
        scenario_name="Upper lobe predominance (favors HP, TB, scarring)",
        findings=["upper_lobe_predominance"],
        expected_next=["air_trapping", "centrilobular_nodules"],
        wrong_next=["basal_predominance"],  # Contradictory
        location_context={"cranio_caudal": "upper"}
    )

    # SCENARIO 21: Centrilobular nodules
    audit.run_scenario(
        scenario_id=21,
        scenario_name="Centrilobular nodules (airway-centered pattern)",
        findings=["centrilobular_nodules"],
        expected_next=["tree_in_bud", "air_trapping", "ground_glass"],
        wrong_next=["traction_bronchiectasis", "honeycombing"],  # Peripheral/fibrotic
        location_context={"axial_distribution": "centrilobular", "extent": "diffuse"}
    )

    # SCENARIO 22: Pleural effusion found
    audit.run_scenario(
        scenario_id=22,
        scenario_name="Pleural effusion (inflammatory/infectious)",
        findings=["pleural_effusion"],
        expected_next=["consolidation", "cavitation", "mediastinal_lymphadenopathy"],
        wrong_next=["honeycombing", "air_trapping"],  # Parenchymal patterns
        location_context={"extent": "focal"}
    )

    # SCENARIO 23: Asymmetric pattern
    audit.run_scenario(
        scenario_id=23,
        scenario_name="Asymmetric/unilateral pattern (suggests focal process)",
        findings=["unilateral_predominance", "reticulation"],
        expected_next=["scar_like_opacity", "consolidation"],
        wrong_next=["symmetric_distribution"],  # Contradictory
        location_context={"laterality": "unilateral", "symmetry": "asymmetric"}
    )

    # SCENARIO 24: Halo sign present
    audit.run_scenario(
        scenario_id=24,
        scenario_name="Halo sign (hemorrhage/fungal marker)",
        findings=["halo_sign"],
        expected_next=["nodule", "cavitation", "consolidation"],
        wrong_next=["traction", "honeycombing"],
        location_context={"extent": "focal"}
    )

    # SCENARIO 25: Mixed features - need differential lock evaluation
    audit.run_scenario(
        scenario_id=25,
        scenario_name="Mixed features (honeycombing + air_trapping + mosaic)",
        findings=["honeycombing", "air_trapping", "mosaic_attenuation"],
        expected_next=["basal_predominance", "upper_lobe"],  # Determine which diagnosis
        wrong_next=[],
        location_context={"extent": "diffuse"}
    )

    # Generate final report
    summary = audit.generate_report()

    print("\n\n" + "="*100)
    print("AUDIT COMPLETE")
    print("="*100)
    print(json.dumps(summary, indent=2))

    return summary


if __name__ == "__main__":
    main()
