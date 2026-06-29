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
from .finding_completion_detector import FindingCompletionDetector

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
        self.completion_detector = FindingCompletionDetector()  # SPRINT 7: Finding completion detection

    def _run_per_finding_diagnostics(self, structured_findings: Optional[List] = None, registry: Optional[ClinicalFactsRegistry] = None, location_state: Optional[LocationState] = None) -> Dict[str, Dict]:
        """SPRINT 6: Run diagnostic pipeline per finding (not globally merged).

        For each structured finding, generate independent syndrome/differential/report.
        This prevents characteristics from one finding from contaminating another's diagnosis.

        Args:
            structured_findings: List of StructuredFinding objects
            registry: Clinical Facts Registry
            location_state: Location State

        Returns:
            Dict mapping finding_id to per-track diagnostic results
        """
        if not structured_findings:
            return {}

        print(f'\n{"="*100}')
        print(f'[SAFETY AUDIT] _run_per_finding_diagnostics called with {len(structured_findings)} findings')
        print(f'[SAFETY AUDIT] WARNING: Registry state at entry (PERSISTENT across findings):')
        if registry and hasattr(registry, 'facts'):
            print(f'  Registry facts count: {len(registry.facts)}')
            print(f'  Registry facts keys: {list(registry.facts.keys())[:5]}...')
        print(f'{"="*100}\n')

        per_track_results = {}

        for finding in structured_findings:
            finding_id = getattr(finding, 'id', None)
            if not finding_id:
                continue

            # Extract local findings for this finding ONLY
            local_findings = set()
            if hasattr(finding, 'pattern') and finding.pattern:
                local_findings.add(finding.pattern)

            # Add characteristics from this finding
            if hasattr(finding, 'characteristics') and finding.characteristics:
                for feature, char_data in finding.characteristics.items():
                    if isinstance(char_data, dict):
                        status = char_data.get('status')
                    else:
                        status = char_data

                    if status == 'present':
                        local_findings.add(feature)
                    elif status == 'absent':
                        local_findings.add(f'no_{feature}')

            # ===== CRITICAL INSTRUMENTATION =====
            print(f'\n{"="*100}')
            print(f'[SAFETY AUDIT] PROCESSING TRACK: {finding_id}')
            print(f'{"="*100}')
            print(f'[SAFETY AUDIT] Pattern: {getattr(finding, "pattern", None)}')
            print(f'[SAFETY AUDIT] Location Context: {getattr(finding, "location_context", None)}')
            print(f'[SAFETY AUDIT] Characteristics keys: {list(getattr(finding, "characteristics", {}).keys())}')
            print(f'[SAFETY AUDIT] LOCAL FINDINGS (for Description Builder): {sorted(local_findings)}')
            print(f'[SAFETY AUDIT] ↓ These findings will be passed to Syndrome Engine\n')

            logger.info(f'[SPRINT 6] Per-track diagnostics for {finding_id}:')
            logger.info(f'  Local findings: {local_findings}')

            # ===== CRITICAL FIX: Ensure findings are ISOLATED per track =====
            # MUST NOT use registry-accumulated findings
            # MUST use ONLY the local_findings extracted from this specific finding
            isolated_findings = set(local_findings)  # Create explicit isolated copy

            print(f'[SAFETY AUDIT] ✓ ISOLATED findings for Track {finding_id}: {sorted(isolated_findings)}')
            print(f'[SAFETY AUDIT] (NOT using registry - registry has {len(registry.facts) if registry else 0} accumulated facts)\n')

            # Run diagnostic pipeline per finding
            try:
                # Syndrome detection for this finding
                local_syndrome_result = self.syndrome_engine.detect_syndromes(isolated_findings)
                local_syndromes = local_syndrome_result.get('detected_syndromes', [])

                print(f'[SAFETY AUDIT] Syndrome Engine input: {sorted(isolated_findings)}')
                print(f'[SAFETY AUDIT] Syndrome Engine output: {local_syndromes}')
                print(f'[SAFETY AUDIT] ↓ These syndromes will be passed to Differential Engine\n')

                # Differential diagnosis for this finding
                local_location_context = getattr(finding, 'location_context', None)
                local_location_dict = local_location_context.__dict__ if local_location_context and hasattr(local_location_context, '__dict__') else None

                print(f'[SAFETY AUDIT] Differential Engine input (findings): {sorted(isolated_findings)}')
                print(f'[SAFETY AUDIT] Differential Engine input (syndromes): {local_syndromes}')

                local_differential = self.differential_engine.generate_differential(isolated_findings, local_syndromes, location_context=local_location_dict, structured_finding=finding)

                print(f'[SAFETY AUDIT] Differential Engine output (primary): {local_differential.get("primary_candidate")}')
                print(f'[SAFETY AUDIT] ↓ These findings will be passed to Report/Description Builder\n')

                # Report generation for this finding
                # CRITICAL FIX: Pass location_context to report_engine so Description Builder receives it
                # Previously: location_context was extracted but never passed, causing empty descriptions
                print(f'[SAFETY AUDIT] Description Builder input (findings): {sorted(isolated_findings)}')
                print(f'[SAFETY AUDIT] Description Builder input (location_context): {local_location_dict}')
                local_report = self.report_engine.generate_report(
                    isolated_findings,
                    local_syndromes,
                    local_differential,
                    location_context=local_location_dict  # ← CRITICAL: Pass location context
                )
                print(f'[SAFETY AUDIT] Description Builder output: {local_report.get("description", "")[:100]}...\n')

                # Store per-track result
                per_track_results[finding_id] = {
                    'finding_id': finding_id,
                    'pattern': getattr(finding, 'pattern', None),
                    'location_context': getattr(finding, 'location_context', None),
                    'local_findings': local_findings,
                    'local_syndromes': local_syndromes,
                    'local_differential': local_differential,
                    'local_report': local_report,
                    'local_description': local_report.get('description', ''),
                    'local_impression': local_report.get('impression', '')
                }

                logger.info(f'[SPRINT 6] {finding_id}: diagnosis={local_differential.get("primary_candidate")}')

            except Exception as e:
                logger.error(f'[SPRINT 6] Error processing {finding_id}: {e}')
                per_track_results[finding_id] = {
                    'finding_id': finding_id,
                    'error': str(e),
                    'local_findings': local_findings
                }

        return per_track_results

    def _aggregate_multi_track_report(self, per_track_results: Dict[str, Dict], structured_findings: Optional[List] = None) -> Dict:
        """SPRINT 6: Aggregate per-track results into hierarchical multi-track report.

        Combines individual track diagnoses into a single report with:
        - Separate impressions per track
        - Hierarchical conclusion
        - Clinical aggregation

        Args:
            per_track_results: Dict from _run_per_finding_diagnostics()
            structured_findings: Original structured findings for location/pattern context

        Returns:
            Aggregated multi-track report dict
        """
        if not per_track_results:
            return {
                'description': 'No findings analyzed',
                'impression': 'Insufficient data',
                'tracks': {}
            }

        # Build per-track impressions with location context
        track_impressions = []
        track_summaries = []

        for finding_id, track_result in per_track_results.items():
            if 'error' in track_result:
                continue

            # Format location context for impression
            location_ctx = track_result.get('location_context', {})
            location_str = self._format_location_impression(location_ctx)

            pattern = track_result.get('pattern', 'unknown')
            local_impression = track_result.get('local_impression', '')
            local_differential = track_result.get('local_differential', {})
            primary_dx = local_differential.get('primary_candidate', 'unknown')

            # Build impression for this track
            track_impression = f"{location_str}: {local_impression or primary_dx}"
            track_impressions.append(track_impression)
            track_summaries.append({
                'finding_id': finding_id,
                'pattern': pattern,
                'location': location_str,
                'diagnosis': primary_dx,
                'impression': local_impression
            })

        # Aggregate description with separate numbered paragraphs per track
        descriptions = []

        for idx, (track_id, track_result) in enumerate(per_track_results.items(), 1):
            if 'error' not in track_result:
                # Get location context for this track
                location_context = track_result.get('location_context', {})

                # Helper to handle both dict and Pydantic objects
                def get_attr(obj, key, default=None):
                    if obj is None:
                        return default
                    if isinstance(obj, dict):
                        return obj.get(key, default)
                    else:
                        return getattr(obj, key, default)

                # Format location string from location_context
                location_parts = []
                if location_context and location_context != {}:
                    # Safely extract location attributes using helper
                    laterality = get_attr(location_context, 'laterality')
                    if laterality == 'bilateral':
                        location_parts.append('в обоих лёгких')
                    elif laterality == 'left':
                        location_parts.append('в левом лёгком')
                    elif laterality == 'right':
                        location_parts.append('в правом лёгком')

                    cranio = get_attr(location_context, 'cranio_caudal')
                    if cranio == 'upper':
                        location_parts.append('верхняя доля')
                    elif cranio == 'lower':
                        location_parts.append('нижняя доля')
                    elif cranio == 'middle':
                        location_parts.append('средняя доля')

                location_str = ', '.join(location_parts) if location_parts else 'в лёгких'

                # Get description and clean it
                desc = track_result.get('local_description', '')
                if desc:
                    # Strip "КТ-данные легких:" prefix if present
                    if desc.startswith('КТ-данные легких:'):
                        desc = desc.replace('КТ-данные легких:', '', 1).strip()

                    # Add numbered paragraph with location
                    descriptions.append(f"{idx}. {location_str}:\n{desc}")

        # Join with proper line breaks to create separate paragraphs
        if descriptions:
            aggregated_description = 'КТ-данные легких:\n\n' + '\n\n'.join(descriptions)
        else:
            aggregated_description = 'Multiple findings analyzed'

        # Build hierarchical conclusion
        if len(track_impressions) > 1:
            conclusion = 'Выявлены два независимых патологических процесса:\n'
            for idx, impression in enumerate(track_impressions, 1):
                conclusion += f"{idx}. {impression}\n"
            conclusion += '\nДанные изменения расположены в разных анатомических зонах и имеют различный морфологический паттерн, поэтому их следует рассматривать как независимые патологические процессы, если клинические данные не указывают на единый процесс.'
        else:
            conclusion = track_impressions[0] if track_impressions else 'No diagnosis'

        aggregated_report = {
            'description': aggregated_description,
            'impression': conclusion,
            'multi_track': True,
            'track_count': len(per_track_results),
            'tracks': track_summaries
        }

        logger.info(f'[SPRINT 6] Aggregated report: {len(track_summaries)} tracks')

        return aggregated_report

    def _format_location_impression(self, location_ctx) -> str:
        """Format location context as clinical impression string in Russian.

        Args:
            location_ctx: Location context dict or LocationContextModel Pydantic object

        Returns:
            Formatted location string for impression
        """
        if not location_ctx:
            return 'В лёгких'

        parts = []

        # Handle both dict and Pydantic model
        def get_attr(obj, key, default=None):
            if isinstance(obj, dict):
                return obj.get(key, default)
            else:
                return getattr(obj, key, default)

        # Laterality
        laterality = get_attr(location_ctx, 'laterality')
        if laterality == 'right':
            parts.append('В правом лёгком')
        elif laterality == 'left':
            parts.append('В левом лёгком')
        elif laterality == 'bilateral':
            parts.append('Билатерально')

        # Cranio-caudal
        cranio = get_attr(location_ctx, 'cranio_caudal')
        if cranio == 'upper':
            parts.append('верхняя доля')
        elif cranio == 'middle':
            parts.append('средняя доля')
        elif cranio == 'lower':
            parts.append('нижняя доля')

        # Distribution
        dist = get_attr(location_ctx, 'axial_distribution')
        if dist == 'central':
            parts.append('центральные отделы')
        elif dist == 'peripheral':
            parts.append('периферические отделы')
        elif dist == 'subpleural':
            parts.append('субплевральные отделы')
        elif dist == 'peribronchovascular':
            parts.append('перибронховаскулярные отделы')

        return ', '.join(parts) if parts else 'В лёгких'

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

        # ARCHITECTURAL SYNC: Merge location_context-derived findings into current_findings
        # MULTITRACK ISOLATION: Process ONLY the active finding, not all findings
        if structured_findings and active_finding_id:
            for structured_finding in structured_findings:
                # Only process the active finding (multitrack isolation)
                if getattr(structured_finding, "id", None) != active_finding_id:
                    continue

                # structured_finding is a Pydantic model, use attribute access not .get()
                location_context = getattr(structured_finding, "location_context", None)
                pattern = getattr(structured_finding, "pattern", None)

                if location_context:
                    # Convert location_context to dict (it's a Pydantic model)
                    location_context_dict = location_context.dict() if hasattr(location_context, 'dict') else location_context

                    # Convert location_context dict to derived location findings
                    derived_findings = self.location_evidence_adapter.convert_to_evidence_findings(
                        location_context_dict
                    )

                    if derived_findings:
                        # SEMANTIC BRIDGE: Transform generic location findings to question-engine-expected findings
                        transformed_findings = set(derived_findings)

                        # Map generic process findings to expected question IDs (all patterns)
                        if "bilateral_process" in derived_findings:
                            transformed_findings.add("bilateral_distribution")
                        if "diffuse_process" in derived_findings:
                            transformed_findings.add("diffuse_distribution")

                        # Map reticulation-specific localization findings
                        if pattern == "reticulation" and "subpleural_distribution" in derived_findings:
                            transformed_findings.add("reticulation_subpleural")

                        findings.update(transformed_findings)
                        registry.register_findings(transformed_findings, source="location_context")

        # SESSION ANSWER EXTRACTION: Convert characteristics to findings
        # MULTITRACK ISOLATION: Process ONLY the active finding, not all findings
        # Frontend stores answers in structured_finding.characteristics
        # Must extract them back into findings so question_engine recognizes answered questions
        if structured_findings and active_finding_id:
            for structured_finding in structured_findings:
                # Only process the active finding (multitrack isolation)
                if getattr(structured_finding, "id", None) != active_finding_id:
                    continue

                characteristics = getattr(structured_finding, "characteristics", None)
                if characteristics:
                    for feature, char_data in characteristics.items():
                        # Extract value from characteristic data
                        # char_data is either dict or direct value
                        value = None
                        if isinstance(char_data, dict):
                            value = char_data.get("value")
                        else:
                            value = char_data

                        # Add non-empty values to findings
                        if value:
                            findings.add(value)
                            registry.register_findings({value}, source="characteristics")

        # Step 1: Initialize pattern characterization state
        pattern_state = self.question_engine._initialize_pattern_state(findings)

        # Step 1b: Evidence-Based Differential - Recalculate after each finding
        # This is the NEW mechanism - differential is live, not static

        # Calculate base evidence from clinical findings
        evidence_scores = self.evidence_engine.recalculate(findings)

        # NOTE: Location-derived findings are now extracted and registered above
        # via the semantic bridge. No additional evidence adjustment needed here.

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

        # Step 2: Syndrome Engine - Detect clinical syndromes (with location context for distribution safety)
        location_context_dict = location_state.location_context.__dict__ if location_state and location_state.location_context else None
        syndrome_result = self.syndrome_engine.detect_syndromes(
            findings,
            location_context=location_context_dict,
            structured_finding=structured_findings[0] if structured_findings else None,
        )
        detected_syndromes = syndrome_result.get('detected_syndromes', [])

        # Step 3: Differential Engine - Generate final differential diagnoses (with syndromes)
        # Note: Still using old differential_engine for report compatibility
        # In future, we'll replace this completely with evidence_engine
        differential_result = self.differential_engine.generate_differential(
            findings, detected_syndromes, location_context=location_context_dict,
            structured_finding=structured_findings[0] if structured_findings else None
        )

        # TEMPORARY: Merge evidence scores into differential result for transparency
        differential_result['evidence_scores'] = self.evidence_engine.format_for_api()

        # Step 4: Report Engine - Generate comprehensive report (with multi-track info)
        report_result = self.report_engine.generate_report(
            findings,
            detected_syndromes,
            differential_result,
            location_context=location_state.location_context.__dict__ if location_state else {},
            structured_findings=structured_findings,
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

        # SPRINT 7: Check if current finding is complete (clinically sufficient)
        completion_offered = False
        completion_data = None

        if structured_findings and active_finding_id:
            # Find active finding (structured_findings contains Pydantic models, not dicts)
            active_finding = next(
                (f for f in structured_findings if f.id == active_finding_id),
                None
            )

            if active_finding:
                pattern = active_finding.pattern
                # Convert Pydantic characteristics to dict if needed
                characteristics = (
                    active_finding.characteristics
                    if isinstance(active_finding.characteristics, dict)
                    else (active_finding.characteristics.__dict__ if active_finding.characteristics else {})
                )
                location_context = active_finding.location_context

                # Check completion using FindingCompletionDetector
                completion_status = self.completion_detector.get_completion_status(pattern, characteristics)

                # Get budget status
                budget = self.question_budget_tracker.get_budget(pattern)
                questions_asked = self.question_budget_tracker.get_questions_asked(active_finding_id)
                budget_exhausted = self.question_budget_tracker.is_budget_exhausted(active_finding_id, pattern)

                # Completion offered if:
                # 1. Finding is clinically sufficient, OR
                # 2. Question budget exhausted
                if completion_status["is_sufficient"] or budget_exhausted:
                    completion_offered = True
                    # Convert location_context to dict for JSON serialization
                    location_dict = (
                        location_context.__dict__
                        if location_context and hasattr(location_context, '__dict__')
                        else location_context
                    )
                    completion_data = {
                        "pattern": pattern,
                        "location": location_dict,
                        "confidence": completion_status["confidence"],
                        "questions_asked": questions_asked,
                        "budget": budget,
                        "characteristics": characteristics,
                        "recommendation": completion_status["recommendation"],
                    }

                    logger.info(
                        f"[SPRINT 7] Completion offered for {active_finding_id} ({pattern}): "
                        f"sufficient={completion_status['is_sufficient']}, "
                        f"budget_exhausted={budget_exhausted}, "
                        f"confidence={completion_status['confidence']:.2f}"
                    )

        return {
            "next_question": next_question,
            "completion_offered": completion_offered,
            "completion_data": completion_data,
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
