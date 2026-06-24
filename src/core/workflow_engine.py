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
from .syndrome_formation_engine import SyndromeFormationEngine
from .premature_completion_guard import PrematureCompletionGuard
from .question_budget_tracker import QuestionBudgetTracker
from .active_finding_manager import ActiveFindingManager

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
        self.syndrome_formation_engine = SyndromeFormationEngine()
        self.premature_completion_guard = PrematureCompletionGuard()
        self.question_budget_tracker = QuestionBudgetTracker()  # MULTI-TRACK: Per-finding question budgets
        self.active_finding_manager = ActiveFindingManager()  # SPRINT 4: Multi-finding navigation

    def _extract_active_finding_findings(self, structured_findings: Optional[List] = None, active_finding_id: Optional[str] = None) -> Set[str]:
        """SPRINT 5: Extract findings from ONLY the active finding (not all findings).

        This prevents cross-track question contamination by isolating question selection
        to only the features/answers from the currently active finding.

        Args:
            structured_findings: List of StructuredFinding objects from frontend
            active_finding_id: ID of currently active finding

        Returns:
            Set of findings for ONLY the active finding
        """
        if not structured_findings or not active_finding_id:
            return set()

        # Find the active finding
        active_finding = None
        for sf in structured_findings:
            if hasattr(sf, 'id') and sf.id == active_finding_id:
                active_finding = sf
                break

        if not active_finding:
            logger.warning(f'[SPRINT 5] Active finding not found: {active_finding_id}')
            return set()

        local_findings = set()

        # Add primary pattern
        if hasattr(active_finding, 'pattern') and active_finding.pattern:
            local_findings.add(active_finding.pattern)
            logger.info(f'[SPRINT 5] Added pattern: {active_finding.pattern}')

        # Add characteristics (features answered for this finding)
        if hasattr(active_finding, 'characteristics') and active_finding.characteristics:
            for feature, char_data in active_finding.characteristics.items():
                if isinstance(char_data, dict):
                    status = char_data.get('status')
                else:
                    status = char_data

                if status == 'present':
                    local_findings.add(feature)
                    logger.info(f'[SPRINT 5] Added characteristic (present): {feature}')
                elif status == 'absent':
                    local_findings.add(f'no_{feature}')
                    logger.info(f'[SPRINT 5] Added characteristic (absent): no_{feature}')
                elif status == 'uncertain':
                    local_findings.add(f'uncertain_{feature}')

        logger.info(f'[SPRINT 5] Active finding {active_finding_id}: {len(local_findings)} local findings')
        logger.debug(f'[SPRINT 5] Local findings: {local_findings}')

        return local_findings

    def execute_workflow(self, findings: Set[str], registry: Optional[ClinicalFactsRegistry] = None, location_state: Optional[LocationState] = None,
                        structured_findings: Optional[List] = None, active_finding_id: Optional[str] = None) -> Dict[str, any]:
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

        # Calculate base evidence from clinical findings
        evidence_scores = self.evidence_engine.recalculate(findings)

        # NEW: Apply location-based evidence adjustments to scores
        # Location context can suppress or boost diagnoses based on spatial distribution
        if location_state and location_state.location_context:
            location_context_dict = location_state.location_context.__dict__

            # Get location-derived findings
            derived_findings = self.location_evidence_adapter.convert_to_evidence_findings(
                location_context_dict
            )

            # [NEW] Register derived findings in registry so they're tracked as "known facts"
            # This prevents QuestionEngine from asking about features derived from location
            if derived_findings:
                registry.register_findings(derived_findings, source="location_context")

            # Convert scores to dict, apply location adjustments, update evidence_scores
            if evidence_scores:
                scores_dict = {hyp.diagnosis: hyp.score for hyp in evidence_scores}

                adjusted_scores = self.location_evidence_adapter.apply_location_evidence(
                    scores_dict,
                    location_context_dict
                )

                # Update scores in evidence_scores objects
                for hyp in evidence_scores:
                    hyp.score = adjusted_scores.get(hyp.diagnosis, hyp.score)

                # TEMPORARY DEBUG LOGGING - After LocationEvidenceAdapter
                print("\n========== LOCATION DEBUG ==========")
                print(f"Raw findings: {findings}")
                print(f"Location context: {location_state}")
                print(f"Evidence scores BEFORE adapter: {scores_dict}")
                print(f"Evidence scores AFTER adapter: {adjusted_scores}")
                print("====================================\n")

        # NEW: Phase 5.6 - Determine active clinical syndrome(s)
        # Syndrome constrains both differential and allowed questions
        syndrome_formation_result = self.syndrome_formation_engine.determine_syndrome(
            findings, location_state
        )

        print("\n========== SYNDROME FORMATION ==========")
        print(f"Primary syndrome: {syndrome_formation_result.primary_syndrome}")
        print(f"Confidence: {syndrome_formation_result.confidence:.2f}")
        print(f"Allowed question domains: {syndrome_formation_result.allowed_question_domains}")
        print(f"Suppressed features: {syndrome_formation_result.suppressed_features}")
        print(f"Reasoning: {syndrome_formation_result.reasoning}")
        print("========================================\n")

        # Convert evidence to differential
        differential_early = self._convert_evidence_to_differential(evidence_scores)

        # TEMPORARY DEBUG LOGGING - Before QuestionEngine
        print("\n========== QUESTION ENGINE INPUT ==========")
        if isinstance(differential_early, dict):
            print(f"Differential passed: {differential_early}")
            print(f"Top diagnosis: {differential_early.get('primary_candidate')}")
        else:
            print(f"Differential passed: {differential_early}")
            print(f"Top diagnosis: {differential_early[0] if differential_early else None}")
        print("===========================================\n")

        # NEW: Check diagnostic sufficiency EARLY
        leading_diagnosis_early = differential_early.get("primary_candidate") if isinstance(differential_early, dict) else differential_early[0].diagnosis if differential_early else None
        alternative_diagnoses_early = differential_early.get("alternative_candidates", []) if isinstance(differential_early, dict) else [s.diagnosis for s in differential_early[1:]] if differential_early else []

        diagnostic_sufficiency_early = {}
        if leading_diagnosis_early:
            diagnostic_sufficiency_early = self.sufficiency_engine.evaluate_sufficiency(
                findings,
                leading_diagnosis_early,
                alternative_diagnoses_early,
                registry=registry  # Pass registry so UIP early sufficiency can check derived features
            )

        # Step 1c: Question Engine - Determine next question (differential-driven + location-first + syndrome-constrained)
        # Only skip questioning for UIP early sufficiency (not other diagnoses)
        if leading_diagnosis_early == "probable_uip" and diagnostic_sufficiency_early.get("sufficient"):
            # CRITICAL: Before marking complete, check if all critical questions are answered
            # This prevents premature completion when focal honeycombing or other incomplete scenarios exist
            can_complete, blocking_question = self.premature_completion_guard.should_complete(
                findings_set=findings,
                location_state=location_state,
                syndrome_result=syndrome_formation_result.__dict__ if syndrome_formation_result else None,
                differential=differential_early,
                diagnostic_sufficiency=diagnostic_sufficiency_early
            )

            if can_complete:
                next_question = {
                    "type": "complete",
                    "question": "Analysis Complete",
                    "target_feature": None,
                    "reason": "UIP pattern mathematically secured"
                }
            else:
                # Cannot complete yet - guard identified missing critical questions
                next_question = self.question_engine.select_next_question(
                    findings,
                    pattern_state,
                    clinical_facts_registry=registry,
                    differential=differential_early,
                    location_state=location_state,
                    evidence_scores=evidence_scores,
                    syndrome_result=syndrome_formation_result
                )
        else:
            # Standard workflow: ask next diagnostic question
            next_question = self.question_engine.select_next_question(
                findings,
                pattern_state,
                clinical_facts_registry=registry,
                differential=differential_early,
                location_state=location_state,
                evidence_scores=evidence_scores,
                syndrome_result=syndrome_formation_result
            )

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
        # Note: We already computed this early to determine if we should ask questions
        # Reuse the early computation for efficiency
        diagnostic_sufficiency = diagnostic_sufficiency_early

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
            "findings_registered": registry.get_registered_findings(),  # GAP #4: All registered findings in registry
            "evidence_findings": findings,  # GAP #4: All findings used for evidence calculation
            "syndrome_formation": {  # Phase 5.6: Syndrome Formation Layer
                "primary_syndrome": syndrome_formation_result.primary_syndrome,
                "secondary_syndromes": syndrome_formation_result.secondary_syndromes,
                "confidence": syndrome_formation_result.confidence,
                "allowed_question_domains": list(syndrome_formation_result.allowed_question_domains),
                "suppressed_features": list(syndrome_formation_result.suppressed_features),
            },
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
                "diagnostic_sufficiency": diagnostic_sufficiency.get("sufficient", False),
                "active_syndrome": syndrome_formation_result.primary_syndrome,
                # SPRINT 4: Multi-finding navigation state
                "active_finding_id": self.active_finding_manager.get_active(),
                "all_findings_status": self.active_finding_manager.get_all_status(),
                "has_incomplete_findings": self.active_finding_manager.has_incomplete_findings(),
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

        # FIXED: Sort by score (highest first) to get actual leader diagnosis
        # LocationEvidenceAdapter may have adjusted scores, so list order != score order
        sorted_scores = sorted(evidence_scores, key=lambda x: x.score, reverse=True)

        primary = sorted_scores[0] if sorted_scores else None
        alternatives = sorted_scores[1:] if len(sorted_scores) > 1 else []

        # Debug: Show which diagnosis is actually leading
        print("FINAL LEADER:", primary.diagnosis if primary else None)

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
