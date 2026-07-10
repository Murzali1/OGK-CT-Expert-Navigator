"""Question Engine - Selects next most useful diagnostic question.

Core responsibility: Given current findings and differential diagnosis,
determine which unknown finding would most reduce diagnostic uncertainty.

Strategy: DIFFERENTIAL-DRIVEN question selection
- Questions prioritized by diagnostic discrimination value
- Not by feature relationships (avoid checklist behavior)
- Maximize information gain for current diagnoses
"""

import json
import os
import logging
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple
from .concept_resolution_layer import ConceptResolutionLayer
from .clinical_facts_registry import ClinicalFactsRegistry
from .diagnostic_feature_map import DiagnosticFeatureMap
from .location_context import LocationContext, LocationState, LocationQuestionLibrary
from .diagnostic_value_calculator import DiagnosticValueCalculator
from .diagnostic_discriminators import get_discriminators_for_differential, get_discriminators_for_pair
from .diagnostic_lock_engine import DiagnosticLockEngine
from .diagnostic_evidence_map import get_evidence_weight  # TASK 36: Minimal fix for honeycombing exclusion

logger = logging.getLogger(__name__)


class QuestionEngine:
    """Selects the next clinically useful question based on current findings."""

    def __init__(self, patterns_dir: Optional[str] = None):
        """Initialize Question Engine with pattern definitions.

        Args:
            patterns_dir: Path to directory containing pattern JSON files.
                         Defaults to src/data/patterns/
        """
        if patterns_dir is None:
            # Derive from this file's location
            current_dir = Path(__file__).parent
            patterns_dir = current_dir.parent / "data" / "patterns"

        self.patterns_dir = Path(patterns_dir)
        self.patterns: Dict[str, dict] = {}
        self.concept_resolution = ConceptResolutionLayer()
        self.diagnostic_feature_map = DiagnosticFeatureMap()
        self.location_question_library = LocationQuestionLibrary()
        self.diagnostic_value_calculator = DiagnosticValueCalculator()
        self.diagnostic_lock_engine = DiagnosticLockEngine()
        self._load_patterns()

    def _load_patterns(self) -> None:
        """Load all pattern definitions from JSON files."""
        if not self.patterns_dir.exists():
            raise FileNotFoundError(f"Patterns directory not found: {self.patterns_dir}")

        for json_file in self.patterns_dir.glob("*.json"):
            try:
                with open(json_file, 'r', encoding='utf-8') as f:
                    pattern_data = json.load(f)
                    pattern_id = pattern_data.get('id')
                    if pattern_id:
                        self.patterns[pattern_id] = pattern_data
            except (json.JSONDecodeError, IOError) as e:
                raise ValueError(f"Error loading pattern {json_file}: {e}")

    def _should_ask_question(
        self,
        target_feature: str,
        clinical_facts_registry: ClinicalFactsRegistry
    ) -> bool:
        """Check if a question should be asked based on clinical facts registry.

        Args:
            target_feature: The finding being asked about
            clinical_facts_registry: Global facts registry

        Returns:
            True if question should be asked, False if fact already known
        """
        # Map finding to its clinical concept
        if target_feature not in ClinicalFactsRegistry.FINDING_TO_CONCEPT:
            return True  # Unknown finding, can ask

        concept = ClinicalFactsRegistry.FINDING_TO_CONCEPT[target_feature]

        # Skip if this clinical fact is already known
        if clinical_facts_registry.is_known(concept):
            return False

        return True

    def _is_question_already_answered_as_negative(
        self,
        target_feature: str,
        current_findings: Set[str]
    ) -> bool:
        """Check if a question has already been answered as negative.

        TASK 1: Universal rule to prevent re-asking answered questions.

        Args:
            target_feature: The feature to check (e.g., 'reticulation')
            current_findings: Set of confirmed findings

        Returns:
            True if "no_<target_feature>" exists in findings, False otherwise
        """
        negative_finding = f"no_{target_feature}"
        if negative_finding in current_findings:
            return True
        return False

    def _select_focal_ggc_question(
        self,
        findings_set: Set[str],
        registry: ClinicalFactsRegistry
    ) -> Optional[Dict]:
        """Focal GGO pathway: consolidation → nodule → cavity → air_bronchogram → halo.

        Suppresses diffuse ILD patterns (reticulation, honeycombing, etc.)

        FALLBACK: If all focal candidates answered but no diagnosis confirmed,
        ask high-value fibrosis discriminators to avoid checklist termination.

        Returns:
            Next question dict or None
        """
        candidates = ["consolidation", "nodule", "cavity", "air_bronchogram", "halo_sign"]
        blocked_patterns = {"reticulation", "honeycombing", "traction_bronchiectasis",
                           "air_trapping", "subpleural_sparing", "mosaic_attenuation"}

        for q_id in candidates:
            # Skip if already answered
            if q_id in findings_set or f"no_{q_id}" in findings_set:
                continue
            # Skip if blocked by focal pattern
            if q_id in blocked_patterns:
                continue
            # Skip if already in registry
            if not self._should_ask_question(q_id, registry):
                continue

            return {
                "question": f"Is {self._humanize_feature(q_id)} present?",
                "target_feature": q_id,
                "type": "focal",
                "reason": f"Focal ground glass pathway: characterizing {q_id}",
                "priority": "high",
                "allowed_answers": self._get_allowed_answers(q_id)
            }

        # FALLBACK: If all focal candidates answered, ask high-value fibrosis discriminators
        # This prevents "stuck" state where focal GGO has no next question
        fallback_candidates = [
            "reticulation",      # Most common in fibrosis
            "traction_bronchiectasis",  # UIP indicator
            "honeycombing",      # Advanced fibrosis
            "air_trapping",      # HP/hypersensitivity indicator
        ]

        for q_id in fallback_candidates:
            if q_id not in findings_set and f"no_{q_id}" not in findings_set:
                if self._should_ask_question(q_id, registry):
                    return {
                        "question": f"Is {self._humanize_feature(q_id)} present?",
                        "target_feature": q_id,
                        "type": "fibrosis_discriminator",
                        "reason": f"Focal GGO fallback: assess fibrotic features ({q_id})",
                        "priority": "high",
                        "allowed_answers": self._get_allowed_answers(q_id)
                    }

        return None

    def _select_inflammatory_question(
        self,
        findings_set: Set[str],
        registry: ClinicalFactsRegistry
    ) -> Optional[Dict]:
        """Consolidation pathway: air_bronchogram → cavity → pleural_effusion.

        Suppresses diffuse ILD patterns.

        Returns:
            Next question dict or None
        """
        candidates = ["air_bronchogram", "cavity", "pleural_effusion"]
        blocked_patterns = {"reticulation", "honeycombing", "traction_bronchiectasis",
                           "air_trapping", "subpleural_sparing", "mosaic_attenuation"}

        for q_id in candidates:
            if q_id in findings_set or f"no_{q_id}" in findings_set:
                continue
            if q_id in blocked_patterns:
                continue
            if not self._should_ask_question(q_id, registry):
                continue

            return {
                "question": f"Is {self._humanize_feature(q_id)} present?",
                "target_feature": q_id,
                "type": "focal",
                "reason": f"Focal inflammatory pathway: characterizing {q_id}",
                "priority": "high",
                "allowed_answers": self._get_allowed_answers(q_id)
            }

        return None

    def _select_cavity_question(
        self,
        findings_set: Set[str],
        registry: ClinicalFactsRegistry
    ) -> Optional[Dict]:
        """Cavity pathway: wall_thickness → air_fluid_level → tree_in_bud → pleural_effusion.

        Suppresses diffuse ILD patterns.

        Returns:
            Next question dict or None
        """
        candidates = ["wall_thickness", "air_fluid_level", "tree_in_bud", "pleural_effusion"]
        blocked_patterns = {"reticulation", "honeycombing", "traction_bronchiectasis",
                           "air_trapping", "subpleural_sparing", "mosaic_attenuation"}

        for q_id in candidates:
            if q_id in findings_set or f"no_{q_id}" in findings_set:
                continue
            if q_id in blocked_patterns:
                continue
            if not self._should_ask_question(q_id, registry):
                continue

            return {
                "question": f"Is {self._humanize_feature(q_id)} present?",
                "target_feature": q_id,
                "type": "focal",
                "reason": f"Cavitary pathway: characterizing {q_id}",
                "priority": "high",
                "allowed_answers": self._get_allowed_answers(q_id)
            }

        return None

    def _select_nodular_question(
        self,
        findings_set: Set[str],
        registry: ClinicalFactsRegistry
    ) -> Optional[Dict]:
        """Nodule pathway: nodule_margin → nodule_size → nodule_calcification → halo_sign.

        Suppresses diffuse ILD patterns.

        Returns:
            Next question dict or None
        """
        candidates = ["nodule_margin", "nodule_size", "nodule_calcification", "halo_sign"]
        blocked_patterns = {"reticulation", "honeycombing", "traction_bronchiectasis",
                           "air_trapping", "subpleural_sparing", "mosaic_attenuation"}

        for q_id in candidates:
            if q_id in findings_set or f"no_{q_id}" in findings_set:
                continue
            if q_id in blocked_patterns:
                continue
            if not self._should_ask_question(q_id, registry):
                continue

            return {
                "question": f"Is {self._humanize_feature(q_id)} present?",
                "target_feature": q_id,
                "type": "focal",
                "reason": f"Nodular pathway: characterizing {q_id}",
                "priority": "high",
                "allowed_answers": self._get_allowed_answers(q_id)
            }

        return None

    def _select_halo_sign_question(
        self,
        findings_set: Set[str],
        registry: ClinicalFactsRegistry
    ) -> Optional[Dict]:
        """Halo sign pathway: immunocompromised → fungal_risk_factors → antifungal_therapy.

        For invasive fungal infections.

        Returns:
            Next question dict or None
        """
        candidates = ["immunocompromised", "fungal_risk_factors", "antifungal_therapy"]

        for q_id in candidates:
            if q_id in findings_set or f"no_{q_id}" in findings_set:
                continue
            if not self._should_ask_question(q_id, registry):
                continue

            return {
                "question": f"Is {self._humanize_feature(q_id)} present?",
                "target_feature": q_id,
                "type": "focal",
                "reason": f"Halo sign pathway: evaluating fungal infection risk",
                "priority": "high",
                "allowed_answers": self._get_allowed_answers(q_id)
            }

        return None

    def select_next_question(
        self,
        current_findings: Set[str] = None,
        pattern_state: Dict = None,
        clinical_facts_registry: ClinicalFactsRegistry = None,
        differential: Dict = None,
        location_state: LocationState = None,
        evidence_scores: List = None,
        syndrome_result: "SyndromeDetectionResult" = None,
        findings: Set[str] = None,  # Alternative parameter name for backward compatibility
        findings_set: Set[str] = None,  # Original parameter name
        answered_questions: Set[str] = None  # For test compatibility
    ) -> Dict[str, any]:
        """Select next question using NEW PRIORITY HIERARCHY.

        Algorithm (LOCATION-FIRST architecture):
        TIER 1 (CRITICAL): LocationContext questions
        TIER 2: PatternCharacteristics
        TIER 3: RelatedFindings with diagnostic discrimination
        TIER 4: Diagnostic hypothesis

        Args:
            current_findings: Set of finding IDs confirmed so far
            pattern_state: Dict tracking characterization of each pattern
            clinical_facts_registry: Global registry of known clinical facts
            differential: Current differential diagnosis dict with candidates
            location_state: LocationState tracking location context answers
            evidence_scores: DiagnosticScore objects for lock evaluation
            findings: Alternative parameter name for current_findings (keyword)
            findings_set: Original parameter name for current_findings (positional)

        Returns:
            Dictionary with question details
        """
        # Handle backward compatibility - accept multiple parameter names
        if findings is not None:
            current_findings = findings
        elif findings_set is not None:
            current_findings = findings_set
        elif current_findings is None:
            current_findings = set()

        # Merge answered_questions into current_findings if provided (for test compatibility)
        if answered_questions:
            current_findings = current_findings.union(answered_questions)

        # Initialize pattern_state if needed
        if pattern_state is None:
            pattern_state = self._initialize_pattern_state(current_findings)

        # Initialize location_state if needed
        if location_state is None:
            location_state = LocationState()

        # Initialize registry if not provided
        if clinical_facts_registry is None:
            clinical_facts_registry = ClinicalFactsRegistry()
            clinical_facts_registry.register_findings(current_findings)

        # TEMPORARY DEBUG LOGGING - Inside QuestionEngine
        print("\n========== QUESTION ENGINE TRACE ==========")
        print(f"Findings: {current_findings}")
        print(f"Location state: {location_state}")
        print(f"Differential: {differential}")
        if syndrome_result:
            print(f"Syndrome: {syndrome_result.primary_syndrome}")
            print(f"Allowed domains: {syndrome_result.allowed_question_domains}")
        print("===========================================\n")

        # ========== CRITICAL SAFETY CHECK (Session 19): FOCAL HONEYCOMBING ==========
        # If focal honeycombing detected WITHOUT bilateral/diffuse evidence, MUST continue asking
        # Focal honeycombing alone is NOT sufficient for UIP diagnosis - requires clarification
        is_focal_hc = self._is_focal_honeycombing_without_bilateral(
            current_findings,
            location_state
        )

        if is_focal_hc:
            print("[SAFETY OVERRIDE] Focal honeycombing detected")
            # CRITICAL: If location_context ALREADY confirms focal extent (extent="focal"),
            # then we already know it's not bilateral/diffuse.
            # Don't ask bilateral_distribution again - it's redundant.
            # Instead, ask the NEXT most important fibrotic question
            # (traction_bronchiectasis, reticulation, architectural_distortion)

            location_extent_known = (
                location_state and
                location_state.location_context and
                location_state.location_context.extent == "focal"
            )

            if location_extent_known:
                print("[SAFETY OVERRIDE] Location extent already confirmed as FOCAL from map click")
                print("[SAFETY OVERRIDE] Skipping redundant bilateral_distribution question")
                print("[SAFETY OVERRIDE] Asking for fibrosis-defining questions instead")

                # Ask for traction, reticulation, or architectural_distortion
                # (most important fibrosis-defining features for UIP confirmation)
                fibrotic_questions = [
                    "traction_bronchiectasis",
                    "reticulation",
                    "architectural_distortion"
                ]

                for target_feature in fibrotic_questions:
                    if target_feature not in current_findings and f"no_{target_feature}" not in current_findings:
                        # Return the first available fibrosis-defining question
                        # CRITICAL: Populate allowed_answers from Knowledge Base
                        allowed_answers = self._get_allowed_answers(target_feature)

                        return {
                            "question": f"Is {target_feature.replace('_', ' ')} present?",
                            "target_feature": target_feature,
                            "type": "primary",
                            "priority": "high",
                            "reason": "[SAFETY OVERRIDE] Fibrosis-defining feature (focal honeycombing confirmed)",
                            "allowed_answers": allowed_answers
                        }

            # If location extent NOT known, proceed with bilateral clarification
            print("[SAFETY OVERRIDE] Asking for extent clarification (bilateral vs focal)")
            focal_hc_q = self._select_focal_honeycombing_clarification(
                current_findings,
                clinical_facts_registry
            )
            if focal_hc_q:
                return focal_hc_q
            # If no clarification question available, continue to normal flow

        # ========== EARLY EXIT: DIAGNOSTIC LOCK CHECK (Phase 5) ==========
        # If leading diagnosis is mathematically secured, complete workflow early
        # BUT: Safety override takes precedence - focal honeycombing bypasses lock
        if evidence_scores and len(evidence_scores) > 1:
            # CRITICAL: If focal honeycombing, do NOT apply lock
            if is_focal_hc:
                print("[SAFETY OVERRIDE] Focal honeycombing prevents diagnostic lock")
                pass  # Skip lock check, continue to normal question selection
            else:
                scores = {hyp.diagnosis: hyp.score for hyp in evidence_scores}
                can_change, reason = self.diagnostic_lock_engine.can_any_remaining_question_change_leader(
                    scores, current_findings, current_findings
                )
                if not can_change:
                    # Lock activated - BUT CRITICAL: Check if missing critical questions remain
                    # Import guard to check for missing critical context
                    from .premature_completion_guard import PrematureCompletionGuard
                    from .clinical_question_prioritizer import ClinicalQuestionPrioritizer

                    guard = PrematureCompletionGuard()
                    prioritizer = ClinicalQuestionPrioritizer()

                    missing = guard.get_missing_critical_questions(
                        current_findings,
                        location_state,
                        syndrome_result.__dict__ if syndrome_result else None,
                        differential
                    )

                    if missing:
                        # Lock is active BUT critical questions remain unanswered
                        # Use prioritizer to select BEST critical question (not just first)
                        print(f"[DIAGNOSTIC LOCK GUARD] Lock active but critical missing: {missing}")

                        # Get location context for prioritization
                        location_ctx_dict = None
                        if location_state and location_state.location_context:
                            location_ctx_dict = location_state.location_context.__dict__

                        # Identify active pathway and score candidates
                        active_pathway = prioritizer.identify_active_pathway(current_findings)

                        # CRITICAL: Get active syndrome from syndrome_result
                        active_syndrome = None
                        if syndrome_result:
                            active_syndrome = syndrome_result.primary_syndrome

                        best_question = prioritizer.select_best_question(
                            missing,
                            current_findings,
                            location_ctx_dict,
                            active_pathway,
                            active_syndrome
                        )

                        if best_question:
                            print(f"[CLINICAL PRIORITIZER] Selected best question: {best_question}")
                            # Get question for this missing feature
                            q = self.get_question_for_feature(best_question)
                            if q:
                                q["reason"] = f"[LOCK BYPASS] Critical context needed: {best_question}"
                                return q

                    # No missing critical questions - safe to complete with lock
                    return {
                        "question": "Diagnostic evaluation complete.",
                        "target_feature": None,
                        "type": "complete",
                        "reason": f"Diagnostic lock: {reason}",
                        "priority": "low",
                        "allowed_answers": []
                    }

        # ========== TIER 1 (CRITICAL): LOCATION CONTEXT ==========
        # HARD RESET: SKIP location questions if location came from structured_finding (map_click)
        # Location questions are ONLY asked if location context was NOT pre-populated
        skip_location_due_to_structured_finding = (
            location_state and
            location_state.location_context and
            location_state.location_context.source == "structured_finding"
        )

        if skip_location_due_to_structured_finding:
            print("[HARD RESET] Location questions skipped - structured finding source detected")
        else:
            # MUST collect location information for any finding before asking about characteristics
            # Only ask location questions if there are current findings
            if current_findings:
                if not location_state.is_location_complete():
                    location_q = self._select_location_question(location_state)
                    if location_q:
                        return location_q

        # ========== NEW: FOCAL SYNDROME ROUTING (Phase 6) ==========
        # If focal syndrome detected, use specialized question pathways
        # Routes BEFORE pattern characteristics to prioritize focal-specific questions
        if syndrome_result and syndrome_result.primary_syndrome in {
            "halo_sign_syndrome",
            "cavitary_syndrome",
            "localized_nodular_syndrome",
            "localized_inflammatory_syndrome"
        }:
            focal_syndrome = syndrome_result.primary_syndrome
            print(f"[FOCAL ROUTING] Routing to {focal_syndrome}")

            focal_question = None

            if focal_syndrome == "halo_sign_syndrome":
                focal_question = self._select_halo_sign_question(current_findings, clinical_facts_registry)
            elif focal_syndrome == "cavitary_syndrome":
                focal_question = self._select_cavity_question(current_findings, clinical_facts_registry)
            elif focal_syndrome == "localized_nodular_syndrome":
                focal_question = self._select_nodular_question(current_findings, clinical_facts_registry)
            elif focal_syndrome == "localized_inflammatory_syndrome":
                focal_question = self._select_inflammatory_question(current_findings, clinical_facts_registry)

            if focal_question:
                return focal_question

        # ========== TIER 2: PATTERN CHARACTERISTICS ==========
        # Only after location is known, ask about pattern-specific characteristics
        incomplete_patterns = self._get_incomplete_patterns(pattern_state)

        if incomplete_patterns:
            # Focus on first incomplete pattern
            pattern_id = incomplete_patterns[0]
            state = pattern_state[pattern_id]

            # Get next characteristic question using existing logic
            char_question = self._get_next_characteristic_question(pattern_id, state)

            if char_question:
                # Extract question fields
                q_id = char_question.get("id")
                options = char_question.get("options", [])
                question_text = char_question.get("question_ru", char_question.get("question", ""))
                priority_val = char_question.get("priority", "high")

                # Convert numeric priority to string if needed
                if isinstance(priority_val, int):
                    priority_val = ["low", "medium", "high", "critical"][min(priority_val - 1, 3)]

                # Target feature must be the question ID to enable per-question storage
                # Frontend uses target_feature as the key in characteristics object
                # Using pattern_id caused all reticulation answers to overwrite each other
                target_feature = q_id

                # Check if allowed by syndrome
                if not self._is_question_allowed_by_syndrome(target_feature, syndrome_result):
                    print(f"[SYNDROME FILTER] Skipping characteristic question {target_feature}: suppressed by {syndrome_result.primary_syndrome}")
                    # Fall through to next section to continue searching
                else:
                    return {
                        "question": question_text,
                        "target_feature": target_feature,
                        "type": "characteristic",
                        "characteristic_question_id": q_id,  # Store the specific question ID for reference
                        "parent_pattern": pattern_id,
                        "reason": f"Characterizing {self._humanize_feature(pattern_id)}",
                        "priority": str(priority_val),
                        "allowed_answers": self._format_characteristic_answers(options)
                    }

            # If we get here: no more characteristics for this pattern
            # (either all answered or pattern has no characteristics)
            # Pattern is already marked complete by _get_next_characteristic_question

        # ========== TIER 2: HIGH-VALUE DISCRIMINATORS (NEW Phase 3) ==========
        # PRIORITY 2: Evidence-based discriminator selection
        if differential:
            high_value_q = self._select_high_value_discriminator(
                current_findings,
                differential,
                clinical_facts_registry
            )
            if high_value_q:
                target_feature = high_value_q.get("target_feature")

                # TASK 1: Check if already answered as negative
                if self._is_question_already_answered_as_negative(target_feature, current_findings):
                    print(f"[SKIPPING QUESTION] target_feature = {target_feature}, reason = already answered as no_{target_feature}")
                    # Skip this question, continue searching
                    pass
                # NEW Phase 5.6: Check if allowed by syndrome
                elif self._is_question_allowed_by_syndrome(target_feature, syndrome_result):
                    logger.info(f"Selected high-value discriminator: {target_feature} (DV={high_value_q.get('diagnostic_value', 0)})")
                    return high_value_q
                else:
                    print(f"[SYNDROME FILTER] Blocking high-value discriminator {target_feature}: suppressed by {syndrome_result.primary_syndrome}")

        # ========== TIER 3: RELATED FINDINGS (WITH DISCRIMINATION) ==========
        # PRIORITY 3a: DIFFERENTIAL-DRIVEN (if differential available)
        if differential:
            discriminating_q = self._select_discriminating_question(
                current_findings,
                differential,
                pattern_state,
                clinical_facts_registry
            )
            if discriminating_q:
                target_feature = discriminating_q.get("target_feature")

                # TASK 1: Check if already answered as negative
                if self._is_question_already_answered_as_negative(target_feature, current_findings):
                    print(f"[SKIPPING QUESTION] target_feature = {target_feature}, reason = already answered as no_{target_feature}")
                    # Skip this question, continue searching
                    pass
                # [CRITICAL DEBUG] Show why we ask or skip this question
                elif self._should_ask_question(target_feature, clinical_facts_registry):
                    self._print_known_findings_debug(current_findings, location_state, clinical_facts_registry, target_feature)

                    if self._is_question_allowed_by_syndrome(target_feature, syndrome_result):
                        return discriminating_q
                    else:
                        print(f"[SYNDROME FILTER] Blocking discriminating question {target_feature}: suppressed by {syndrome_result.primary_syndrome}")
                elif self._is_question_allowed_by_syndrome(target_feature, syndrome_result):
                    return discriminating_q
                else:
                    print(f"[SYNDROME FILTER] Blocking discriminating question {target_feature}: suppressed by {syndrome_result.primary_syndrome}")

        # PRIORITY 3b: Ask about new/related findings (pattern-based)
        # CRITICAL SAFETY: Prevent Ground Glass from falling into checklist
        if "ground_glass" in current_findings:
            # Ground Glass should NOT ask generic related_findings checklist
            # BUT it MUST ask CRITICAL discriminators for fibrosis vs inflammatory differentiation
            print("[GGO SAFETY] Ground Glass detected - filtering to critical discriminators only")

            # CRITICAL DISCRIMINATORS that define GGO pathway (regardless of pattern completion)
            # These are essential for UIP/NSIP/HP/OP differentiation
            critical_discriminators = {
                "reticulation",         # Essential for ILD diagnosis
                "traction_bronchiectasis",  # UIP-defining feature
                "honeycombing",         # Advanced fibrosis
                "air_trapping",         # Hypersensitivity marker
                "architectural_distortion",  # Fibrotic distortion marker
            }

            # Get all unknown findings, then filter to critical discriminators only
            all_unknown = self._get_unknown_related_findings(current_findings)
            unknown_findings = all_unknown & critical_discriminators

            if unknown_findings:
                print(f"[GGO SAFETY] Allowing critical discriminators: {unknown_findings}")
        else:
            unknown_findings = self._get_unknown_related_findings(current_findings)

        if not unknown_findings:
            return {
                "question": "All patterns have been evaluated.",
                "target_feature": None,
                "type": "complete",
                "reason": "Diagnostic evaluation complete",
                "priority": "low",
                "allowed_answers": []
            }

        # NEW: Location-based pre-filtering - before scoring, suppress incompatible patterns
        # This ensures focal patterns prioritize appropriate questions early
        if location_state and location_state.location_context:
            if location_state.location_context.extent == "focal":
                # Filter out diffuse patterns early
                unknown_findings = self._pre_filter_by_focal_extent(unknown_findings)
            elif location_state.location_context.extent == "diffuse":
                # Filter out focal patterns early
                unknown_findings = self._pre_filter_by_diffuse_extent(unknown_findings)

        if not unknown_findings:
            return {
                "question": "All patterns have been evaluated.",
                "target_feature": None,
                "type": "complete",
                "reason": "Diagnostic evaluation complete",
                "priority": "low",
                "allowed_answers": []
            }

        scored_findings = self._score_findings(unknown_findings, current_findings, differential=differential)

        # Filter scored findings to skip questions about already-known facts
        valid_scored_findings = [
            (feature, score, reason) for feature, score, reason in scored_findings
            if self._should_ask_question(feature, clinical_facts_registry)
        ]

        if valid_scored_findings:
            target_feature, score, reason = valid_scored_findings[0]

            # [CRITICAL DEBUG] Show why we ask or skip this question
            self._print_known_findings_debug(
                current_findings, location_state, clinical_facts_registry,
                target_feature,
                skip_reason="Candidate from related findings"
            )

            # NEW Phase 5.6: Check if allowed by syndrome
            if not self._is_question_allowed_by_syndrome(target_feature, syndrome_result):
                print(f"[SYNDROME FILTER] Blocking related finding question {target_feature}: suppressed by {syndrome_result.primary_syndrome}")
                # Skip to next finding
                valid_scored_findings = valid_scored_findings[1:]
                if valid_scored_findings:
                    target_feature, score, reason = valid_scored_findings[0]
                else:
                    # No more valid findings
                    return {
                        "question": "All clinically relevant patterns have been evaluated.",
                        "target_feature": None,
                        "type": "complete",
                        "reason": "Diagnostic evaluation complete (syndrome constraints met)",
                        "priority": "low",
                        "allowed_answers": []
                    }

            priority = self._determine_priority(score, target_feature, current_findings)
            allowed_answers = self._get_allowed_answers(target_feature)

            # Mark new pattern as "needs characterization"
            if target_feature not in pattern_state:
                pattern_state[target_feature] = {
                    "is_complete": False,
                    "characteristics": {}
                }

            return {
                "question": f"Is {self._humanize_feature(target_feature)} present?",
                "target_feature": target_feature,
                "type": "primary",
                "reason": reason,
                "priority": priority,
                "allowed_answers": allowed_answers
            }

        return {
            "question": "Unable to determine next question",
            "target_feature": None,
            "type": "unknown",
            "reason": "No unknown findings to evaluate",
            "priority": "low",
            "allowed_answers": []
        }

    def _select_location_question(self, location_state: LocationState) -> Optional[Dict]:
        """Select next location context question (TIER 1 PRIORITY).

        Location context is MANDATORY before asking about characteristics or related findings.
        Questions follow strict priority order:
        1. laterality (right/left/bilateral)
        2. cranio_caudal (upper/middle/lower/diffuse)
        3. axial_distribution (subpleural/peribronchovascular/central/diffuse)
        4. extent (focal/multifocal/diffuse)
        5. symmetry (symmetric/asymmetric/unilateral)
        6. subpleural_sparing (if HP suspected)

        Returns:
            Question dict or None if location context is complete
        """
        # Get next unanswered location field
        next_field = location_state.get_next_question_field()

        if next_field is None:
            # All required location fields answered
            return None

        # Get question template from library
        question_template = self.location_question_library.get_question(next_field, language="en")

        if question_template is None:
            return None

        # Format allowed_answers to include 'type' field for consistency
        formatted_answers = [
            {
                "label": opt["label"],
                "value": opt["value"],
                "type": "location"  # All location answers are 'location' type
            }
            for opt in question_template.get("allowed_answers", [])
        ]

        return {
            "question": question_template.get("question", ""),
            "target_feature": f"location_{next_field}",
            "type": "location",
            "tier": 1,
            "location_field": next_field,
            "reason": question_template.get("reason_en", "Establishing spatial context for accurate diagnosis"),
            "priority": question_template.get("priority", "critical"),
            "allowed_answers": formatted_answers
        }

    def _select_discriminating_question(self,
                                       current_findings: Set[str],
                                       differential: Dict,
                                       pattern_state: Dict,
                                       clinical_facts_registry: ClinicalFactsRegistry) -> Optional[Dict]:
        """Select question that best discriminates between current diagnoses.

        DIFFERENTIAL-DRIVEN strategy:
        1. Get discriminating features for current diagnostic candidates
        2. Filter to only unknown features
        3. Score by diagnostic value (how well they distinguish diagnoses)
        4. Return highest-scoring discriminating question

        Returns None if no discriminating features available.
        """
        # Get current diagnostic candidates
        candidates = []
        primary = differential.get('primary_candidate')
        if primary:
            candidates.append(primary)
        candidates.extend(differential.get('alternative_candidates', []))

        if len(candidates) < 2:
            # Only one diagnosis - not a discrimination scenario
            return None

        # Get features that discriminate between current diagnoses
        discriminating = self.diagnostic_feature_map.get_discriminating_features_for_differential(candidates)

        if not discriminating:
            return None

        # Build set of answered features (including both positive and negative answers)
        answered_features = set(current_findings)
        for finding in current_findings:
            # If we have no_<feature>, the feature itself has been answered
            if finding.startswith('no_'):
                base_feature = finding[3:]  # Remove 'no_' prefix
                answered_features.add(base_feature)
            # If we have <feature>, also add the no_ version to mark as answered
            elif f'no_{finding}' not in current_findings:
                # Only add if we don't have the explicit no_ version
                pass

        # Filter to unknown findings
        unknown_discriminating = discriminating - answered_features

        if not unknown_discriminating:
            return None

        # Score discriminating features by diagnostic value
        scored = self.diagnostic_feature_map.filter_features_by_diagnostic_value(
            unknown_discriminating, candidates
        )

        if not scored:
            return None

        # Filter by registry (skip if already known)
        for target_feature, score in scored:
            if not self._should_ask_question(target_feature, clinical_facts_registry):
                continue

            # TASK 36: MINIMAL FIX - Filter out features that are excluding for ALL active diagnoses
            # Feature is allowed only if it supports at least one active diagnosis
            # This prevents honeycombing from being selected for consolidation
            feature_has_support = False
            for diagnosis in candidates:
                weight = get_evidence_weight(diagnosis, target_feature)
                if weight > 0:  # Any positive weight = supporting/strongly_supporting
                    feature_has_support = True
                    break

            if not feature_has_support:
                # Feature is excluding for all active diagnoses - skip it
                continue

            priority = "critical" if score >= 9 else "high" if score >= 7 else "medium"

            return {
                "question": f"Is {self._humanize_feature(target_feature)} present?",
                "target_feature": target_feature,
                "type": "discriminating",
                "reason": f"Distinguishes between {candidates[0]} and alternatives (value: {score:.1f})",
                "priority": priority,
                "allowed_answers": self._get_allowed_answers(target_feature)
            }

        return None

    def _select_high_value_discriminator(
        self,
        current_findings: Set[str],
        differential: Dict,
        clinical_facts_registry: ClinicalFactsRegistry,
    ) -> Optional[Dict]:
        """
        Select highest-value discriminator between current competing diagnoses.

        NEW Phase 3 method: Evidence-based question selection.

        Uses diagnostic_discriminators and diagnostic_value_calculator
        instead of pattern relationships.

        Returns None if no high-value discriminators available.
        """
        # Get primary diagnosis and alternatives
        primary = differential.get("primary_candidate")
        alternatives = differential.get("alternative_candidates", [])

        if not primary or len(alternatives) < 1:
            return None

        # Get all discriminators needed for this differential
        all_discriminators = get_discriminators_for_differential(primary, alternatives)

        if not all_discriminators:
            return None

        # Build set of answered features
        answered_features = set(current_findings)
        for finding in current_findings:
            if finding.startswith("no_"):
                base = finding[3:]
                answered_features.add(base)

        # Get top competing diagnoses (first two by score)
        all_candidates = [primary] + alternatives
        competing_pair = all_candidates[: min(2, len(all_candidates))]

        if len(competing_pair) < 2:
            return None

        primary_comp = competing_pair[0]
        alternative_comp = competing_pair[1]

        # Get discriminators for this pair
        pair_discriminators = get_discriminators_for_pair(primary_comp, alternative_comp)

        if not pair_discriminators:
            return None

        # Find highest-value unanswered discriminator
        best_feature = None
        best_dv = 0

        for feature in pair_discriminators:
            # Skip if already answered
            if feature in answered_features or f"no_{feature}" in answered_features:
                continue

            # Skip if already in registry
            if not self._should_ask_question(feature, clinical_facts_registry):
                continue

            # TASK 36: MINIMAL FIX - Filter out features that are excluding for ALL active diagnoses
            # Feature is allowed only if it supports at least one active diagnosis
            # This prevents honeycombing from being selected for consolidation
            feature_has_support = False
            for diagnosis in [primary_comp, alternative_comp]:
                weight = get_evidence_weight(diagnosis, feature)
                if weight > 0:  # Any positive weight = supporting/strongly_supporting
                    feature_has_support = True
                    break

            if not feature_has_support:
                # Feature is excluding for all active diagnoses - skip it
                continue

            # Calculate diagnostic value
            dv = self.diagnostic_value_calculator.calculate_diagnostic_value(
                feature, primary_comp, alternative_comp
            )

            if dv > best_dv:
                best_dv = dv
                best_feature = feature

        if not best_feature or best_dv == 0:
            return None

        # Categorize DV
        dv_category = self.diagnostic_value_calculator.categorize_dv(best_dv)

        # Set priority based on DV
        if dv_category == "pathognomonic":
            priority = "critical"
        elif dv_category in ("very_high", "high"):
            priority = "high"
        else:
            priority = "medium"

        # Create reason with diagnostic explanation
        reason = f"Discriminator between {primary_comp} and {alternative_comp} (diagnostic value: {best_dv})"

        return {
            "question": f"Is {self._humanize_feature(best_feature)} present?",
            "target_feature": best_feature,
            "type": "discriminating",
            "competing_diagnoses": [primary_comp, alternative_comp],
            "diagnostic_value": best_dv,
            "dv_category": dv_category,
            "reason": reason,
            "priority": priority,
            "allowed_answers": self._get_allowed_answers(best_feature),
        }

    def _get_unknown_related_findings(self, current_findings: Set[str]) -> Set[str]:
        """Get all unknown related findings for currently known patterns.

        For each known finding, collect its related_findings that are unknown.

        A finding is considered "known" if either:
        - The positive version is in current_findings (e.g., 'honeycombing')
        - A negative version is in current_findings (e.g., 'no_honeycombing' or 'reticulation_no_honeycombing')

        This ensures negative answers don't trigger the same question again.
        Handles multiple negative formats:
        - no_X (direct negative)
        - pattern_no_X (characteristic negative, e.g., reticulation_no_honeycombing)
        """
        unknown = set()

        # Build set of all answered findings (positive and negative versions)
        answered_findings = set(current_findings)

        for finding in current_findings:
            # Handle format: no_X (e.g., no_traction_bronchiectasis, no_honeycombing)
            if finding.startswith('no_'):
                base_finding = finding[3:]  # Remove 'no_' prefix
                answered_findings.add(base_finding)
                answered_findings.add(f'no_{base_finding}')

            # Handle format: pattern_no_X (e.g., reticulation_no_honeycombing)
            elif '_no_' in finding:
                # Split on '_no_' to get the base finding name
                parts = finding.split('_no_')
                if len(parts) >= 2:
                    base_finding = parts[-1]  # Get X from pattern_no_X
                    answered_findings.add(base_finding)
                    answered_findings.add(f'no_{base_finding}')

            # If positive base finding (no underscores or not a special format)
            else:
                if '_' not in finding or finding in self.patterns:
                    # Mark both positive and negative versions as answered
                    answered_findings.add(f'no_{finding}')
                    # Also handle if it's a characteristic (has underscore)
                    if '_' in finding:
                        # Extract base pattern name (e.g., 'honeycombing' from 'reticulation_honeycombing')
                        parts = finding.split('_')
                        if len(parts) == 2:
                            base = parts[-1]
                            answered_findings.add(f'no_{base}')

        for finding_id in current_findings:
            # Extract base pattern from finding (e.g., 'ground_glass_predominance' → 'ground_glass')
            base_pattern = self._extract_base_pattern(finding_id)

            # Check both the original finding_id and the extracted base pattern
            pattern = None
            if finding_id in self.patterns:
                pattern = self.patterns[finding_id]
            elif base_pattern and base_pattern in self.patterns:
                pattern = self.patterns[base_pattern]

            if pattern:
                related = set(pattern.get('related_findings', []))

                # Filter by answered findings (base logic)
                potential_unknown = related - answered_findings

                # Further filter by concept resolution: exclude findings whose concepts are already resolved
                # This prevents asking about traction_bronchiectasis if it was already answered
                # as reticulation_with_traction during characteristic questions
                truly_unknown = self.concept_resolution.get_unresolved_related_findings(
                    potential_unknown,
                    current_findings
                )

                unknown.update(truly_unknown)

        # CRITICAL: Filter out GGO characteristic findings from related_findings
        # GGO characteristics (ggo_extent_*, ggo_symmetry_*, etc) are answered via characteristic questions
        # They should NEVER be asked again as related_findings
        unknown = {f for f in unknown if not f.startswith("ggo_")}

        return unknown

    def _score_findings(self,
                       unknown_findings: Set[str],
                       current_findings: Set[str],
                       differential: Dict = None) -> List[tuple]:
        """Score unknown findings by their discriminating value.

        Higher score = more likely to narrow differential diagnosis.

        Returns:
            List of (finding_id, score, reason) tuples, sorted by score (desc)
        """
        scored = []

        for finding_id in unknown_findings:
            if finding_id not in self.patterns:
                # Skip documented patterns not yet in JSON
                continue

            score = self._calculate_discriminating_value(finding_id, current_findings)
            reason = self._generate_reason(finding_id, current_findings, differential=differential)

            # Calculate position weight: earlier appearance in related_findings = higher priority
            position_weight = self._get_position_weight(finding_id, current_findings)

            scored.append((finding_id, score, reason, position_weight))

        # Sort by score descending, then by position weight (earlier = higher)
        # This ensures: (1) high scores first, (2) within same score, earlier positions first
        scored.sort(key=lambda x: (x[1], x[3]), reverse=True)
        return [(f, s, r) for f, s, r, _ in scored]

    def _get_position_weight(self, finding_id: str, current_findings: Set[str]) -> float:
        """Calculate weight based on position in related_findings.

        Earlier position in related_findings = higher priority.
        Returns highest position score across all current patterns.
        Handles both positive and negative findings (e.g., 'consolidation' and 'no_consolidation').
        """
        best_position_score = 0.0

        for current_id in current_findings:
            # Extract base pattern name (handles no_X, uncertain_X formats)
            base_pattern = self._extract_base_pattern(current_id)

            # Check both the original ID and the extracted base pattern
            pattern = None
            if current_id in self.patterns:
                pattern = self.patterns[current_id]
            elif base_pattern and base_pattern in self.patterns:
                pattern = self.patterns[base_pattern]

            if pattern:
                related = pattern.get('related_findings', [])
                if finding_id in related:
                    position = related.index(finding_id)
                    # Convert position to score: first position = 10.0, second = 9.0, etc
                    position_score = max(0, 10.0 - position)
                    best_position_score = max(best_position_score, position_score)

        return best_position_score

    def _calculate_discriminating_value(self, finding_id: str, current_findings: Set[str]) -> float:
        """Calculate how much this finding would discriminate between diagnoses.

        Algorithm prioritizes:
        1. Findings related to the majority of current patterns (high confidence)
        2. Findings that distinguish between competing diagnoses
        3. Negative findings (honeycombing absence) in fibrosis pathway

        Clinical heuristic: Once fibrosis markers (reticulation, traction) are known,
        honeycombing is more important than re-confirming ground_glass.
        """
        if finding_id not in self.patterns:
            return 0.0

        finding_pattern = self.patterns[finding_id]
        score = 0.0

        # Count how many current patterns relate to this finding
        relation_count = 0
        for current_id in current_findings:
            if current_id in self.patterns:
                current_pattern = self.patterns[current_id]
                if finding_id in current_pattern.get('related_findings', []):
                    relation_count += 1

        # Score based on relation count (penalize if only related to 1 pattern)
        if relation_count >= 2:
            score += 3.0  # Strong signal: related to multiple patterns
        elif relation_count == 1:
            score += 1.0  # Weaker signal: related to only one pattern

        # Clinical priority boost: honeycombing in fibrosis context
        fibrosis_markers = {'reticulation', 'traction_bronchiectasis'}
        if (finding_id == 'honeycombing' and
                fibrosis_markers.issubset(current_findings)):
            score += 2.0  # Boost honeycombing when fibrosis pathway is active

        # Clinical priority boost: air_trapping in UIP-vs-HP differentiation
        fibrosis_complete = {'reticulation', 'traction_bronchiectasis', 'honeycombing'}
        if (finding_id == 'air_trapping' and
                fibrosis_complete.issubset(current_findings)):
            score += 3.0  # High boost: differentiate UIP from HP when fibrosis pattern complete
        elif (finding_id == 'air_trapping' and
                'honeycombing' in current_findings):
            score += 1.5  # Moderate boost when honeycombing present but fibrosis not fully confirmed

        # Factor: How many diagnoses does this finding support?
        supported_diagnoses = set(finding_pattern.get('supports', []))
        if len(supported_diagnoses) >= 3:
            score += 0.5  # Slight boost for broad diagnostic support

        return score

    def _generate_reason(self, finding_id: str, current_findings: Set[str],
                         differential: Dict = None) -> str:
        """Generate human-readable diagnostic reason for asking about this finding.

        Prioritizes diagnostic reasoning over pattern relationships.
        Shows which diagnoses this finding would help discriminate between.
        """
        if finding_id not in self.patterns:
            return f"Evaluate {finding_id} to narrow differential"

        pattern = self.patterns[finding_id]
        finding_name = pattern.get('russian_name', finding_id)

        # If differential provided, explain diagnostic value
        if differential:
            candidates = []
            primary = differential.get('primary_candidate')
            if primary:
                candidates.append(primary)
            candidates.extend(differential.get('alternative_candidates', []))

            if len(candidates) >= 2:
                # Check which diagnoses this finding helps discriminate
                discriminating = self.diagnostic_feature_map.get_discriminating_features_for_differential(candidates)

                if finding_id in discriminating:
                    # This finding distinguishes between current diagnoses
                    # Map diagnosis IDs to readable names
                    diagnosis_names = {
                        'uip': 'UIP', 'definite_uip': 'Definite UIP', 'probable_uip_pattern': 'Probable UIP',
                        'fibrotic_nsip': 'Fibrotic NSIP', 'fibrotic_hp': 'Chronic HP',
                        'organizing_pneumonia': 'Organizing Pneumonia',
                        'acute_infection': 'Acute Infection', 'necrotizing_infection': 'Necrotizing Infection'
                    }
                    primary_name = diagnosis_names.get(candidates[0], candidates[0])
                    alternatives_str = " или ".join([diagnosis_names.get(c, c) for c in candidates[1:3]])
                    return f"Помогает отличить {alternatives_str} от {primary_name}"

        # Fallback: Show diagnostic importance without pattern relationships
        # Don't use "directly relates to" language - focus on diagnostic value
        supports = set(pattern.get('supports', []))
        excludes = set(pattern.get('excludes', []))

        if supports or excludes:
            # This finding helps identify or exclude certain diagnoses
            return f"Помогает подтвердить или исключить некоторые диагнозы"

        return f"{finding_name} важен для оценки дифференциального диагноза"

    def _determine_priority(self, score: float, finding_id: str, current_findings: Set[str]) -> str:
        """Determine priority level based on score and context."""
        if score >= 3.0:
            return "critical"
        elif score >= 2.0:
            return "high"
        elif score >= 1.0:
            return "medium"
        else:
            return "low"

    def _humanize_feature(self, feature_id: str) -> str:
        """Convert feature ID to human-readable question fragment."""
        if feature_id in self.patterns:
            name = self.patterns[feature_id].get('russian_name', feature_id)
            # Make lowercase for natural language
            return name.lower()
        return feature_id.replace('_', ' ')

    def _is_location_distribution_feature(self, target_feature: str) -> bool:
        """Check if target_feature is a location/distribution characteristic.

        Location/distribution features are those where answer options like
        'bilateral', 'diffuse', 'subpleural', etc. are appropriate.
        """
        location_features = {
            'axial_distribution',
            'cranio_caudal',
            'extent',
            'symmetry',
            'bilateral_distribution',
            'diffuse_distribution',
            'subpleural_distribution',
            'central_distribution',
            'peribronchovascular_distribution',
            'basal_predominance',
            'upper_predominance',
            'subpleural_sparing',
        }
        return target_feature in location_features

    def _get_valid_characteristic_keys(self, target_feature: str) -> Set[str]:
        """Determine which report_phrase keys are valid answer options.

        For simple presence features (consolidation, cavity, etc.), only
        yes/no/uncertain are valid. Characteristics like 'bilateral',
        'with_air_bronchogram', etc. should NOT appear as direct answer options.

        Args:
            target_feature: Pattern ID being asked about

        Returns:
            Set of valid report_phrase keys for this feature
        """
        # Location/distribution features: allow location options
        if self._is_location_distribution_feature(target_feature):
            return {
                'bilateral', 'diffuse', 'focal', 'subpleural', 'central',
                'peribronchovascular', 'basal', 'upper', 'lower', 'symmetric',
                'asymmetric'
            }

        # YES/NO presence features: characteristics should NOT be direct answers
        # They should trigger follow-up questions instead
        forbidden_characteristic_keys = {
            'basic', 'bilateral', 'diffuse', 'focal',
            'with_air_bronchogram', 'with_cavitation',
            'organizing_pneumonia', 'infectious', 'necrotizing',
            'subpleural', 'central', 'peribronchovascular', 'basal', 'upper', 'lower',
            'symmetric', 'asymmetric',
            'lobar', 'segmental', 'tree_in_bud'
        }

        # Return empty set for YES/NO questions (only yes/no/uncertain allowed)
        return set()

    def _get_allowed_answers(self, target_feature: str) -> List[Dict[str, str]]:
        """Get allowed answer options from Knowledge Base for a given feature.

        SPRINT 10: Strict answer option isolation based on feature type.

        Returns list of answer dictionaries with structure:
        {
            "label": "Display text",
            "value": "ID to add to findings",
            "type": "negative|positive|characteristic|uncertain"
        }

        For YES/NO features: Only Нет, Есть, Сомневаюсь
        For location features: Only location options
        For others: Filter characteristics appropriately

        If pattern not found, returns fallback answers.

        TASK 32: Guarantees non-empty return - never returns empty list.

        Args:
            target_feature: Pattern ID being asked about

        Returns:
            List of answer option dictionaries (never empty)
        """
        if target_feature not in self.patterns:
            # Fallback for unknown patterns
            return self._get_fallback_answers(target_feature)

        pattern = self.patterns[target_feature]
        answers = []

        # Answer 1: Negative (Нет)
        answers.append({
            "label": "Нет",
            "value": f"no_{target_feature}",
            "type": "negative"
        })

        # Answer 2: Positive (Есть)
        answers.append({
            "label": "Есть",
            "value": target_feature,
            "type": "positive"
        })

        # Answers 3+: Characteristics - FILTERED by feature type
        # Only include characteristics that are valid for this feature type
        valid_keys = self._get_valid_characteristic_keys(target_feature)

        if valid_keys:  # Only add characteristics if they're allowed for this feature
            report_phrases = pattern.get("report_phrases", {})
            characteristic_labels = pattern.get("characteristic_labels", {})

            for key in report_phrases.keys():
                if key in valid_keys:  # STRICT FILTER: Only include valid keys
                    label = characteristic_labels.get(key, key.replace('_', ' ').title())
                    answers.append({
                        "label": label,
                        "value": f"{target_feature}_{key}",
                        "type": "characteristic"
                    })

        # Last answer: Uncertain (Сомневаюсь)
        answers.append({
            "label": "Сомневаюсь",
            "value": f"uncertain_{target_feature}",
            "type": "uncertain"
        })

        # TASK 32: Safety check - ensure answers is never empty
        # This guarantees frontend always has buttons to display
        if not answers or len(answers) == 0:
            print(f"[SAFETY] Empty answers for {target_feature}, using fallback")
            return self._get_fallback_answers(target_feature)

        # TASK 32: Debug logging for allowed_answers
        print(f"\n[ALLOWED_ANSWERS] Feature: {target_feature}")
        print(f"[ALLOWED_ANSWERS] Count: {len(answers)}")
        for i, ans in enumerate(answers):
            print(f"  [{i}] {ans.get('label')} → {ans.get('value')} ({ans.get('type')})")

        return answers

    def _get_fallback_answers(self, target_feature: str) -> List[Dict[str, str]]:
        """Return fallback answers when pattern is not found in Knowledge Base.

        Args:
            target_feature: Pattern ID being asked about

        Returns:
            List of basic answer options (Нет, Есть, Сомневаюсь)
        """
        fallback_answers = [
            {
                "label": "Нет",
                "value": f"no_{target_feature}",
                "type": "negative"
            },
            {
                "label": "Есть",
                "value": target_feature,
                "type": "positive"
            },
            {
                "label": "Сомневаюсь",
                "value": f"uncertain_{target_feature}",
                "type": "uncertain"
            }
        ]

        # TASK 32: Debug logging for fallback
        print(f"\n[FALLBACK_ANSWERS] Feature: {target_feature}")
        print(f"[FALLBACK_ANSWERS] Count: {len(fallback_answers)}")
        for i, ans in enumerate(fallback_answers):
            print(f"  [{i}] {ans.get('label')} → {ans.get('value')} ({ans.get('type')})")

        return fallback_answers

    def get_pattern_info(self, pattern_id: str) -> Optional[Dict]:
        """Get full pattern definition by ID."""
        return self.patterns.get(pattern_id)

    def list_patterns(self) -> List[str]:
        """List all available pattern IDs."""
        return sorted(self.patterns.keys())

    def _initialize_pattern_state(self, current_findings: Set[str]) -> Dict:
        """Initialize pattern state tracking from current findings.

        For each pattern that's been identified (has any finding related to it):
        - Mark it as incomplete if it has characteristic_questions
        - Track which characteristics have been answered

        Args:
            current_findings: Set of confirmed findings

        Returns:
            Dict mapping pattern_id to characterization state
        """
        pattern_state = {}
        identified_patterns = set()

        # Pass 1: Identify all patterns represented in findings
        for finding in current_findings:
            base_pattern = self._extract_base_pattern(finding)
            if base_pattern and base_pattern in self.patterns:
                identified_patterns.add(base_pattern)

        # Pass 2: Initialize state for each pattern, track answered characteristics
        for pattern_id in identified_patterns:
            pattern = self.patterns[pattern_id]
            char_questions = pattern.get("characteristic_questions", [])

            # Build map of characteristic questions by their adds_finding
            char_map = {}
            for q in char_questions:
                for opt in q.get("options", []):
                    adds_finding = opt.get("adds_finding")
                    if adds_finding:
                        char_map[adds_finding] = q.get("id")

            # Determine which characteristics have been answered
            answered_characteristics = {}
            for finding in current_findings:
                if finding in char_map:
                    answered_characteristics[char_map[finding]] = finding

            # Check if pattern is complete (all characteristics answered)
            is_complete = (
                len(char_questions) > 0 and
                len(answered_characteristics) >= len(char_questions)
            )

            pattern_state[pattern_id] = {
                "is_complete": is_complete,
                "characteristics": answered_characteristics,
                "total_characteristics": len(char_questions)
            }

        return pattern_state

    def _extract_base_pattern(self, finding: str) -> str:
        """Extract base pattern ID from a finding ID.

        Examples:
            'reticulation' → 'reticulation'
            'reticulation_mild' → 'reticulation'
            'reticulation_subpleural' → 'reticulation'
            'no_traction_bronchiectasis' → 'traction_bronchiectasis'
            'ggo_extent_focal' → 'ground_glass'
            'ggo_symmetry_bilateral' → 'ground_glass'

        Args:
            finding: Finding ID

        Returns:
            Base pattern ID or None if not recognized
        """
        # CRITICAL: Handle GGO characteristic findings
        if finding.startswith("ggo_"):
            # GGO characteristics (ggo_extent_*, ggo_symmetry_*, etc) belong to ground_glass pattern
            return "ground_glass"

        # Handle negative findings
        if finding.startswith("no_"):
            finding = finding[3:]  # Remove "no_"

        # Handle uncertain findings
        if finding.startswith("uncertain_"):
            finding = finding[10:]  # Remove "uncertain_"

        # Try exact match first
        if finding in self.patterns:
            return finding

        # Try to find base pattern by matching pattern IDs
        for pattern_id in self.patterns.keys():
            if finding.startswith(pattern_id + "_"):
                return pattern_id

        return None

    def _get_incomplete_patterns(self, pattern_state: Dict) -> List[str]:
        """Get list of patterns that need more characterization.

        Args:
            pattern_state: Dict of pattern characterization status

        Returns:
            List of pattern IDs that are not complete, sorted by priority
        """
        incomplete = []

        for pattern_id, state in pattern_state.items():
            if not state.get("is_complete", False):
                incomplete.append(pattern_id)

        # Sort by priority (patterns with fewer characteristics answered first)
        def sort_key(pattern_id):
            state = pattern_state[pattern_id]
            characteristics = state.get("characteristics", {})
            # Earlier patterns (more fundamental) get higher priority
            pattern_list = sorted(self.patterns.keys())
            pattern_index = pattern_list.index(pattern_id) if pattern_id in pattern_list else 999
            return (len(characteristics), pattern_index)

        incomplete.sort(key=sort_key)
        return incomplete

    def _get_next_characteristic_question(self, pattern_id: str, state: Dict) -> Dict:
        """Get the next characteristic question to ask about a pattern.

        Args:
            pattern_id: Pattern being characterized
            state: Current characterization state for this pattern

        Returns:
            Next characteristic question dict or None if pattern is complete
        """
        if pattern_id not in self.patterns:
            return None

        pattern = self.patterns[pattern_id]
        char_questions = pattern.get("characteristic_questions", [])

        if not char_questions:
            # No characteristics defined, mark as complete
            state["is_complete"] = True
            return None

        answered = state.get("characteristics", {})

        # Find first unanswered question by priority
        for q in sorted(char_questions, key=lambda x: x.get("priority", 999)):
            q_id = q.get("id")
            if q_id not in answered:
                return q

        # All questions answered, mark as complete
        state["is_complete"] = True
        return None

    def _format_characteristic_answers(self, options: List[Dict]) -> List[Dict]:
        """Format characteristic question options into allowed_answers format.

        Args:
            options: List of option dicts from characteristic_questions

        Returns:
            List of allowed_answer dicts for API response
        """
        answers = []

        for option in options:
            answers.append({
                "label": option.get("label_ru", option.get("value", "")),
                "value": option.get("adds_finding", option.get("value", "")),
                "type": "characteristic"
            })

        return answers

    def _pre_filter_by_focal_extent(self, unknown_findings: Set[str]) -> Set[str]:
        """Pre-filter unknown findings to suppress diffuse patterns when extent="focal".

        This is applied BEFORE scoring to ensure focal patterns prioritize appropriately.

        Suppressed patterns (clearly diffuse, not compatible with focal findings):
          - Diffuse: reticulation, honeycombing, traction_bronchiectasis, air_trapping, mosaic_attenuation
          - Small-airway: tree_in_bud, centrilobular_nodules
        """
        # Suppress only clearly diffuse/non-focal patterns
        diffuse_patterns = {
            "reticulation", "honeycombing", "traction_bronchiectasis", "air_trapping",
            "mosaic_attenuation", "tree_in_bud", "centrilobular_nodules"
        }

        # Return all findings except the clearly diffuse ones
        return unknown_findings - diffuse_patterns

    def _pre_filter_by_diffuse_extent(self, unknown_findings: Set[str]) -> Set[str]:
        """Pre-filter unknown findings to suppress focal patterns when extent="diffuse".

        This is applied BEFORE scoring to ensure diffuse patterns take priority.
        Suppressed patterns: consolidation, cavity, air_bronchogram, nodule, halo, reverse_halo, mass, spiculation
        """
        focal_patterns = {
            "consolidation", "cavity", "air_bronchogram", "nodule", "halo", "reverse_halo",
            "mass", "spiculation"
        }
        return unknown_findings - focal_patterns

    def _filter_by_focal_extent(self, scored_findings: List[tuple]) -> List[tuple]:
        """Filter findings to prioritize focal-specific patterns when extent="focal".

        Core focal patterns: consolidation, cavity, air_bronchogram, nodule, halo, reverse_halo, mass, spiculation
        Secondary (complication patterns): pleural_effusion, pleural_thickening
        Diffuse patterns: reticulation, honeycombing, traction_bronchiectasis, air_trapping, mosaic_attenuation

        Strategy: When extent="focal", prioritize focal patterns first, suppress diffuse.
        """
        core_focal_patterns = {
            "consolidation", "cavity", "air_bronchogram", "nodule", "halo", "reverse_halo",
            "mass", "spiculation"
        }
        diffuse_patterns = {
            "reticulation", "honeycombing", "traction_bronchiectasis", "air_trapping",
            "mosaic_attenuation", "tree_in_bud", "centrilobular_nodules"
        }

        focal_findings = []
        secondary_findings = []

        for feature, score, reason in scored_findings:
            if feature in core_focal_patterns:
                focal_findings.append((feature, score, reason))
            elif feature not in diffuse_patterns:
                # These are secondary patterns (pleural_effusion, etc.) - ask after core focal
                secondary_findings.append((feature, score, reason))
            # else: suppress diffuse patterns when extent=focal

        # Return core focal findings first, then secondary patterns
        return focal_findings + secondary_findings

    def _filter_by_diffuse_extent(self, scored_findings: List[tuple]) -> List[tuple]:
        """Filter findings to prioritize diffuse patterns when extent="diffuse".

        Focal patterns: consolidation, cavity, air_bronchogram, nodule, halo, reverse_halo, mass, spiculation
        Diffuse patterns: reticulation, honeycombing, traction_bronchiectasis, air_trapping, mosaic_attenuation

        Strategy: When extent="diffuse", suppress focal findings, prioritize diffuse patterns.
        """
        focal_patterns = {
            "consolidation", "cavity", "air_bronchogram", "nodule", "halo", "reverse_halo",
            "mass", "spiculation"
        }
        diffuse_patterns = {
            "reticulation", "honeycombing", "traction_bronchiectasis", "air_trapping",
            "mosaic_attenuation", "tree_in_bud", "centrilobular_nodules"
        }

        diffuse_findings = []
        other_findings = []

        for feature, score, reason in scored_findings:
            if feature in diffuse_patterns:
                diffuse_findings.append((feature, score, reason))
            elif feature not in focal_patterns:
                other_findings.append((feature, score, reason))
            # else: suppress focal patterns when extent=diffuse

        # Return diffuse findings first, then others
        return diffuse_findings + other_findings

    def _is_question_allowed_by_syndrome(
        self,
        target_feature: str,
        syndrome_result: "SyndromeDetectionResult"
    ) -> bool:
        """Check if a question is allowed by active syndrome constraints.

        Args:
            target_feature: The finding being asked about
            syndrome_result: SyndromeDetectionResult with allowed/suppressed domains

        Returns:
            True if question is allowed, False if suppressed by syndrome
        """
        if not syndrome_result or not syndrome_result.primary_syndrome:
            return True  # No syndrome active, all questions allowed

        # If there are suppressed features, check against them
        if target_feature in syndrome_result.suppressed_features:
            return False

        # If there are specific allowed domains and this isn't in them, block it
        if syndrome_result.allowed_question_domains:
            return target_feature in syndrome_result.allowed_question_domains

        # No restrictions
        return True

    def _print_known_findings_debug(
        self,
        current_findings: Set[str],
        location_state: "LocationState",
        clinical_facts_registry: "ClinicalFactsRegistry",
        candidate_target: str,
        skip_reason: str = None
    ) -> None:
        """Print debug info about what findings are already known.

        [CRITICAL DEBUG] Shows why QuestionEngine asks or skips questions.
        """
        from src.core.location_evidence_adapter import LocationEvidenceAdapter

        # Get derived location features
        derived_features = set()
        if location_state and location_state.location_context:
            adapter = LocationEvidenceAdapter()
            location_dict = location_state.location_context.__dict__
            derived_features = adapter.convert_to_evidence_findings(location_dict)

        # Get already-known findings from registry
        already_known = set()
        if clinical_facts_registry and hasattr(clinical_facts_registry, 'facts'):
            already_known = set(clinical_facts_registry.facts.keys())

        # Determine if we're asking or skipping
        is_known = candidate_target in already_known
        skip_decision = "SKIP" if is_known else "ASK"

        print("\n" + "="*80)
        print("KNOWN FINDINGS DEBUG")
        print("="*80)
        print(f"\nraw_findings:\n  {sorted(list(current_findings))}")

        if derived_features:
            print(f"\nderived_location_features:\n  {sorted(list(derived_features))}")
        else:
            print(f"\nderived_location_features:\n  (none)")

        if already_known:
            print(f"\nalready_known_findings ({len(already_known)} total):")
            for concept in sorted(list(already_known))[:15]:
                print(f"  - {concept}")
            if len(already_known) > 15:
                print(f"  ... and {len(already_known) - 15} more")
        else:
            print(f"\nalready_known_findings:\n  (none)")

        print(f"\ncandidate_question:\n  {candidate_target}")

        print(f"\nskip_decision:\n  {skip_decision}")

        if is_known:
            print(f"\nreason:\n  ALREADY IN REGISTRY: {candidate_target} was registered as known fact")
        elif skip_reason:
            print(f"\nreason:\n  {skip_reason}")
        else:
            print(f"\nreason:\n  Will ask this question")

        print("="*80 + "\n")

    def _is_focal_honeycombing_without_bilateral(
        self,
        findings_set: Set[str],
        location_state: Optional[LocationState]
    ) -> bool:
        """
        CRITICAL SAFETY CHECK (Session 19):
        Detect focal honeycombing without bilateral/diffuse indicators.

        Focal honeycombing in one region is NOT UIP.
        UIP requires bilateral or diffuse involvement.

        Args:
            findings_set: Current set of findings
            location_state: Current location context

        Returns:
            True if pattern is focal honeycombing without bilateral evidence
        """
        if "honeycombing" not in findings_set:
            return False

        if not location_state or not location_state.location_context:
            return False

        location = location_state.location_context

        # Check if pattern is focal or asymmetric
        is_focal = location.extent == "focal"
        is_asymmetric = location.symmetry == "asymmetric"

        # Check if bilateral or diffuse indicators present in findings
        has_bilateral_in_findings = "bilateral_distribution" in findings_set
        has_diffuse_in_findings = "diffuse_distribution" in findings_set

        # Check if location indicates diffuse
        is_diffuse_location = location.extent == "diffuse"

        # If focal/asymmetric without bilateral/diffuse, this is a safety concern
        if (is_focal or is_asymmetric) and not (has_bilateral_in_findings or has_diffuse_in_findings or is_diffuse_location):
            return True

        return False

    def _select_focal_honeycombing_clarification(
        self,
        findings_set: Set[str],
        registry: ClinicalFactsRegistry
    ) -> Optional[Dict]:
        """
        When focal honeycombing detected without bilateral evidence,
        ask clarification questions before allowing workflow completion.

        Priority sequence:
        1. bilateral_distribution - Does pattern involve both lungs?
        2. diffuse_distribution - Is pattern widespread, not localized?
        3. traction_bronchiectasis - Supporting UIP finding
        4. reticulation - Supporting UIP finding

        Args:
            findings_set: Current findings
            registry: Clinical facts registry

        Returns:
            Next question dict or None if all clarifications answered
        """
        # Sequence of clarification questions for focal honeycombing
        clarification_sequence = [
            "bilateral_distribution",
            "diffuse_distribution",
            "multifocal_process",
            "traction_bronchiectasis",
            "reticulation"
        ]

        for q_id in clarification_sequence:
            # Skip if already answered
            if q_id in findings_set or f"no_{q_id}" in findings_set:
                continue

            # Skip if already in registry
            if not self._should_ask_question(q_id, registry):
                continue

            return {
                "question": f"Is {self._humanize_feature(q_id)} present?",
                "target_feature": q_id,
                "type": "clarification",
                "reason": "Focal honeycombing requires clarification - verifying bilateral/diffuse nature",
                "priority": "critical",
                "allowed_answers": self._get_allowed_answers(q_id)
            }

        # All clarification questions answered
        return None
