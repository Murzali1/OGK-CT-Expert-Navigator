"""Workflow Engine - Orchestrates complete diagnostic workflow.

Core responsibility: Integrate all diagnostic engines (Question, Syndrome, Differential, Report)
into a unified workflow that transforms findings into complete clinical assessment.
"""

from typing import Dict, List, Optional, Set
import logging

from .question_engine import QuestionEngine
from .syndrome_engine import SyndromeEngine
from .differential_engine import DifferentialEngine
from .report_engine import ReportEngine
from .clinical_facts_registry import ClinicalFactsRegistry
from .location_context import LocationState
from .diagnostic_evidence_engine import DiagnosticEvidenceEngine
from .diagnostic_sufficiency_engine import DiagnosticSufficiencyEngine
from .diagnostic_lock_engine import DiagnosticLockEngine
from .location_evidence_adapter import LocationEvidenceAdapter

logger = logging.getLogger(__name__)


class WorkflowEngine:
    """Orchestrates complete diagnostic workflow."""

    def __init__(self,
                 patterns_dir: Optional[str] = None,
                 rules_dir: Optional[str] = None):
        """Initialize Workflow Engine with all diagnostic engines.

        Args:
            patterns_dir: Path to pattern JSON files directory
            rules_dir: Path to rule JSON files directory
        """
        self.question_engine = QuestionEngine(patterns_dir=patterns_dir)
        self.syndrome_engine = SyndromeEngine(rules_dir=rules_dir)
        self.differential_engine = DifferentialEngine()
        self.report_engine = ReportEngine(patterns_dir=patterns_dir)
        self.evidence_engine = DiagnosticEvidenceEngine()
        self.sufficiency_engine = DiagnosticSufficiencyEngine()
        self.diagnostic_lock_engine = DiagnosticLockEngine()
        self.location_evidence_adapter = LocationEvidenceAdapter()

    def execute_workflow(self, findings: Set[str], registry: Optional[ClinicalFactsRegistry] = None, location_state: Optional[LocationState] = None) -> Dict[str, any]:
        """Execute complete diagnostic workflow.

        Pipeline:
        1. Analyze findings and select next diagnostic question
        2. Detect clinical syndromes based on findings
        3. Generate differential diagnoses
        4. Produce comprehensive radiological report

        Args:
            findings: Set of confirmed finding IDs
            registry: Optional Clinical Facts Registry (initialized if not provided)
            location_state: Optional LocationState (initialized if not provided)

        Returns:
            Dictionary with workflow results:
            - next_question: Recommended next diagnostic question
            - syndromes: Detected clinical syndromes
            - differential: Differential diagnosis analysis
            - report: Complete radiological report
            - workflow_status: Execution status
            - registry: Updated Clinical Facts Registry
            - location_state: Updated LocationState
        """
        findings = set(findings) if findings else set()

        # Initialize registry if not provided
        if registry is None:
            registry = ClinicalFactsRegistry()

        # Initialize location_state if not provided
        if location_state is None:
            location_state = LocationState()

        # Register initial findings in registry
        registry.register_findings(findings, source="user_input")

        # Step 1: Initialize pattern characterization state
        pattern_state = self.question_engine._initialize_pattern_state(findings)

        # Step 1b: Evidence-Based Differential - Recalculate after each finding
        # This is the NEW mechanism - differential is live, not static

        # TRACE: Log entry point
        logger.info("\n" + "="*80)
        logger.info("TRACE: WorkflowEngine.execute_workflow() Step 1b - Evidence Calculation")
        logger.info("="*80)
        logger.info(f"Line 85: Calling evidence_engine.recalculate(findings)")
        logger.info(f"  Raw findings: {findings}")

        # Calculate base evidence from clinical findings
        evidence_scores = self.evidence_engine.recalculate(findings)

        # TRACE: Log base evidence scores
        logger.info(f"\nLine 85 RESULT: Base evidence scores (BEFORE location adapter):")
        if evidence_scores:
            for hyp in sorted(evidence_scores, key=lambda x: x.score, reverse=True):
                logger.info(f"  {hyp.diagnosis}: {hyp.score:.1f}")
        else:
            logger.info("  (empty)")

        # NEW: Apply location-based evidence adjustments to scores
        # Location context can suppress or boost diagnoses based on spatial distribution
        logger.info(f"\nLine 103: Checking location_state: {location_state is not None}")

        if location_state and location_state.location_context:
            logger.info(f"Line 105: Location state exists, calling adapter")
            location_context_dict = location_state.location_context.__dict__

            logger.info(f"\nLine 108: Location context:")
            for key, val in location_context_dict.items():
                logger.info(f"  {key}: {val}")

            # Get location-derived findings
            logger.info(f"\nLine 112: Calling convert_to_evidence_findings()")
            derived_findings = self.location_evidence_adapter.convert_to_evidence_findings(
                location_context_dict
            )
            logger.info(f"Line 115 RESULT: Derived findings: {derived_findings}")

            # Convert scores to dict, apply location adjustments, update evidence_scores
            if evidence_scores:
                logger.info(f"\nLine 119: Evidence scores exist, applying location adjustments")
                scores_dict = {hyp.diagnosis: hyp.score for hyp in evidence_scores}

                logger.info(f"Line 122: Calling apply_location_evidence()")
                adjusted_scores = self.location_evidence_adapter.apply_location_evidence(
                    scores_dict,
                    location_context_dict
                )

                logger.info(f"\nLine 127 RESULT: Adjusted evidence scores (AFTER location adapter):")
                for diagnosis in sorted(adjusted_scores.keys()):
                    original = scores_dict.get(diagnosis, 0)
                    adjusted = adjusted_scores[diagnosis]
                    delta = adjusted - original
                    delta_sign = "+" if delta >= 0 else ""
                    logger.info(f"  {diagnosis}: {original:.1f} → {adjusted:.1f} ({delta_sign}{delta:.1f})")

                # Update scores in evidence_scores objects
                logger.info(f"\nLine 140: Updating evidence_scores objects with adjusted values")
                for hyp in evidence_scores:
                    hyp.score = adjusted_scores.get(hyp.diagnosis, hyp.score)

                logger.info(f"Line 142 UPDATED: Evidence scores after object update:")
                for hyp in sorted(evidence_scores, key=lambda x: x.score, reverse=True):
                    logger.info(f"  {hyp.diagnosis}: {hyp.score:.1f}")
        else:
            logger.info(f"Line 145: No location state, skipping location adapter")

        # TRACE: Convert evidence to differential
        logger.info(f"\nLine 147: Calling _convert_evidence_to_differential()")
        differential_early = self._convert_evidence_to_differential(evidence_scores)

        logger.info(f"Line 148 RESULT: Differential passed to QuestionEngine:")
        if isinstance(differential_early, dict):
            logger.info(f"  primary_candidate: {differential_early.get('primary_candidate')}")
            logger.info(f"  alternative_candidates: {differential_early.get('alternative_candidates')}")
        else:
            logger.info(f"  Type: {type(differential_early)}")

        # Step 1c: Question Engine - Determine next question (differential-driven + location-first)
        logger.info(f"\nLine 152: Calling question_engine.select_next_question()")
        logger.info(f"  findings: {findings}")
        logger.info(f"  differential: {differential_early}")
        logger.info(f"  location_state: {location_state is not None}")
        logger.info(f"  evidence_scores: {len(evidence_scores) if evidence_scores else 0} items")

        next_question = self.question_engine.select_next_question(
            findings,
            pattern_state,
            clinical_facts_registry=registry,
            differential=differential_early,
            location_state=location_state,
            evidence_scores=evidence_scores
        )

        logger.info(f"\nLine 160 RESULT: Question selected:")
        logger.info(f"  type: {next_question.get('type')}")
        logger.info(f"  target_feature: {next_question.get('target_feature')}")
        logger.info(f"  question: {next_question.get('question')}")
        logger.info(f"  reason: {next_question.get('reason')}")
        logger.info("="*80 + "\n")

        # DEBUG: Log question selection when location is complete
        if location_state and location_state.is_location_complete() and len(location_state.answered_fields) == 5:
            logger.info("\n❓ NEXT QUESTION SELECTED:")
            logger.info(f"  Type: {next_question.get('type', 'unknown')}")
            logger.info(f"  Target: {next_question.get('target_feature', 'N/A')}")
            logger.info(f"  Question: {next_question.get('question', 'N/A')}")
            if next_question.get('reason'):
                logger.info(f"  Reason: {next_question.get('reason')}")
            logger.info("="*70 + "\n")

        # Step 2: Syndrome Engine - Detect clinical syndromes
        syndrome_result = self.syndrome_engine.detect_syndromes(findings)
        detected_syndromes = syndrome_result.get('detected_syndromes', [])

        # Step 3: Differential Engine - Generate final differential diagnoses (with syndromes)
        # Note: Still using old differential_engine for report compatibility
        # In future, we'll replace this completely with evidence_engine
        differential_result = self.differential_engine.generate_differential(
            findings, detected_syndromes
        )

        # TEMPORARY: Merge evidence scores into differential result for transparency
        differential_result['evidence_scores'] = self.evidence_engine.format_for_api()

        # Step 4: Report Engine - Generate comprehensive report
        report_result = self.report_engine.generate_report(
            findings, detected_syndromes, differential_result, location_context=location_state.location_context.__dict__ if location_state else {}
        )

        # Step 5: Validate report
        report_valid = self.report_engine.validate_report(report_result)

        # Step 6: NEW Phase 4 - Evaluate diagnostic sufficiency
        leading_diagnosis = differential_early.get("primary_candidate") if isinstance(differential_early, dict) else differential_early[0].diagnosis if differential_early else None
        alternative_diagnoses = differential_early.get("alternative_candidates", []) if isinstance(differential_early, dict) else [s.diagnosis for s in differential_early[1:]] if differential_early else []

        diagnostic_sufficiency = {}
        if leading_diagnosis:
            diagnostic_sufficiency = self.sufficiency_engine.evaluate_sufficiency(
                findings,
                leading_diagnosis,
                alternative_diagnoses
            )

        # Step 7: NEW Phase 5 - Evaluate diagnostic lock (early termination)
        diagnostic_lock = {}
        if evidence_scores:
            scores = {hyp.diagnosis: hyp.score for hyp in evidence_scores}
            lock_status = self.diagnostic_lock_engine.get_lock_status(
                scores,
                findings,
                findings
            )
            diagnostic_lock = {
                "locked": lock_status.get("locked", False),
                "leader": lock_status.get("leader"),
                "gap_to_leader": lock_status.get("gap_to_leader"),
                "reason": lock_status.get("reason", ""),
                "closest_competitor": lock_status.get("closest_competitor"),
            }

        # Count completed patterns
        patterns_complete = sum(
            1 for state in pattern_state.values()
            if state.get("is_complete", False)
        )

        return {
            "next_question": next_question,
            "syndromes": detected_syndromes,
            "differential": differential_result,
            "report": report_result,
            "registry": registry,  # Pass registry for session persistence
            "location_state": location_state,  # Pass location_state for session persistence
            "diagnostic_sufficiency": diagnostic_sufficiency,  # Phase 4: Sufficiency evaluation
            "diagnostic_lock": diagnostic_lock,  # Phase 5: Early termination lock
            "workflow_status": {
                "total_findings": len(findings),
                "syndromes_detected": len(detected_syndromes),
                "report_valid": report_valid,
                "execution_status": "completed",
                "pattern_state": pattern_state,
                "patterns_complete": patterns_complete,
                "total_patterns": len(pattern_state),
                "known_facts": len(registry.get_known_facts()),
                "unknown_facts_tracked": len([f for f in registry.facts if f]),
                "location_complete": location_state.is_location_complete(),
                "location_missing": location_state.location_context.get_missing_fields(),
                "diagnostic_sufficiency": diagnostic_sufficiency.get("sufficient", False)
            }
        }

    def execute_workflow_step_by_step(self, findings: Set[str]) -> Dict[str, any]:
        """Execute workflow with detailed step information.

        Returns intermediate results from each engine for debugging/analysis.
        """
        findings = set(findings) if findings else set()

        # Collect intermediate results
        results = {
            "input": {
                "findings": sorted(list(findings)),
                "count": len(findings)
            },
            "pipeline": {
                "question_engine": None,
                "syndrome_engine": None,
                "differential_engine": None,
                "report_engine": None
            },
            "summary": {}
        }

        # Step 1: Question Engine
        try:
            question_result = self.question_engine.select_next_question(findings)
            results["pipeline"]["question_engine"] = {
                "status": "success",
                "next_question": question_result.get('question'),
                "target_feature": question_result.get('target_feature'),
                "priority": question_result.get('priority')
            }
        except Exception as e:
            results["pipeline"]["question_engine"] = {
                "status": "error",
                "error": str(e)
            }

        # Step 2: Syndrome Engine
        try:
            syndrome_result = self.syndrome_engine.detect_syndromes(findings)
            results["pipeline"]["syndrome_engine"] = {
                "status": "success",
                "detected_syndromes": syndrome_result.get('detected_syndromes', []),
                "supporting_findings": syndrome_result.get('supporting_findings', {}),
                "missing_findings": syndrome_result.get('missing_findings', []),
                "conflicting_findings": syndrome_result.get('conflicting_findings', [])
            }
            detected_syndromes = syndrome_result.get('detected_syndromes', [])
        except Exception as e:
            results["pipeline"]["syndrome_engine"] = {
                "status": "error",
                "error": str(e)
            }
            detected_syndromes = []

        # Step 3: Differential Engine
        try:
            differential_result = self.differential_engine.generate_differential(
                findings, detected_syndromes
            )
            results["pipeline"]["differential_engine"] = {
                "status": "success",
                "primary_candidate": differential_result.get('primary_candidate'),
                "alternative_candidates": differential_result.get('alternative_candidates', []),
                "supporting_findings": differential_result.get('supporting_findings', {}),
                "conflicting_findings": differential_result.get('conflicting_findings', {}),
                "recommended_checks": differential_result.get('recommended_checks', [])
            }
        except Exception as e:
            results["pipeline"]["differential_engine"] = {
                "status": "error",
                "error": str(e)
            }
            differential_result = {
                "primary_candidate": None,
                "alternative_candidates": [],
                "supporting_findings": {},
                "conflicting_findings": {},
                "recommended_checks": []
            }

        # Step 4: Report Engine
        try:
            report_result = self.report_engine.generate_report(
                findings, detected_syndromes, differential_result, location_context={}
            )
            is_valid = self.report_engine.validate_report(report_result)
            results["pipeline"]["report_engine"] = {
                "status": "success",
                "report_sections": list(report_result.keys()),
                "report_valid": is_valid,
                "description_length": len(report_result.get('description', '')),
                "impression": report_result.get('impression', '')[:100] + "..."
            }
        except Exception as e:
            results["pipeline"]["report_engine"] = {
                "status": "error",
                "error": str(e)
            }

        # Summary
        results["summary"] = {
            "all_steps_successful": all(
                v.get("status") == "success" for v in results["pipeline"].values()
            ),
            "syndromes_count": len(detected_syndromes),
            "primary_diagnosis": differential_result.get('primary_candidate')
        }

        return results

    def _convert_evidence_to_differential(self, evidence_scores) -> Dict:
        """
        Convert DiagnosticScore objects to differential format.

        Returns format compatible with question_engine.select_next_question()
        Uses old differential_engine format for backward compatibility.
        """
        if not evidence_scores:
            return {
                "primary_candidate": None,
                "alternative_candidates": [],
                "supporting_findings": {},
                "conflicting_findings": {},
                "recommended_checks": [],
            }

        # Get primary and alternatives
        primary = evidence_scores[0] if evidence_scores else None
        alternatives = evidence_scores[1:] if len(evidence_scores) > 1 else []

        return {
            "primary_candidate": primary.diagnosis if primary else None,
            "alternative_candidates": [alt.diagnosis for alt in alternatives],
            "supporting_findings": {
                primary.diagnosis: primary.supporting_features
            } if primary else {},
            "conflicting_findings": {
                primary.diagnosis: primary.opposing_features
            } if primary else {},
            "recommended_checks": [alt.diagnosis for alt in alternatives],
            # NEW: Include full evidence scores for transparency
            "evidence_scores_list": evidence_scores,
        }

    def get_workflow_status(self) -> Dict[str, str]:
        """Get status of all integrated engines."""
        return {
            "question_engine": "ready",
            "syndrome_engine": "ready",
            "differential_engine": "ready",
            "report_engine": "ready",
            "workflow_engine": "initialized"
        }

    def validate_workflow_output(self, workflow_result: Dict) -> bool:
        """Validate that workflow output has all required components.

        Checks:
        - All 4 result sections present
        - Report is valid
        - No errors in execution
        """
        required_keys = [
            "next_question",
            "syndromes",
            "differential",
            "report",
            "workflow_status"
        ]

        # Check all keys present
        for key in required_keys:
            if key not in workflow_result:
                return False

        # Check report validity
        report = workflow_result.get("report", {})
        if not self.report_engine.validate_report(report):
            return False

        # Check workflow status
        status = workflow_result.get("workflow_status", {})
        if status.get("execution_status") != "completed":
            return False

        return True
