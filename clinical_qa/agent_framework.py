"""
SPRINT 14 — Agentic Clinical Repair Framework

Multi-agent evaluation and repair orchestration for Honeycombing pattern.
"""

import json
import re
from typing import Dict, List, Optional, Tuple


class UIPEvidenceAgent:
    """Clinical authority on UIP diagnosis appropriateness."""

    @staticmethod
    def evaluate(case_id: str, location_context: Dict, findings: List[str],
                 diagnosis: str) -> Tuple[str, str]:
        """
        Determine if diagnosis is clinically appropriate for the location+findings.

        Returns: (verdict: "PASS"/"FAIL", reason: str)
        """
        # Hard clinical rules
        is_unilateral = location_context.get('laterality') in ['left', 'right']
        is_focal = location_context.get('extent') == 'focal'
        is_upper_lobe = location_context.get('cranio_caudal') == 'upper'
        is_basal = location_context.get('cranio_caudal') == 'lower'
        is_subpleural = 'subpleural_distribution' in findings
        is_traction = 'traction_bronchiectasis' in findings
        is_reticulation = 'reticulation' in findings
        is_air_trapping = 'air_trapping' in findings
        is_mosaic = 'mosaic_attenuation' in findings
        is_honeycombing = 'honeycombing' in findings

        uip_diagnoses = ['probable_uip', 'probable_uip_pattern', 'definite_uip', 'uip']

        if diagnosis in uip_diagnoses and is_honeycombing:
            # UIP must be BLOCKED in these cases
            if is_unilateral:
                return "FAIL", "Unilateral honeycombing - UIP blocked, need localized_scarring/post-inflammatory"
            if is_focal:
                return "FAIL", "Focal honeycombing - UIP blocked, need localized_scarring/post-inflammatory"
            if is_upper_lobe:
                return "FAIL", "Upper-lobe honeycombing - UIP blocked, need fibrotic_hp/alternative"
            if is_air_trapping:
                return "FAIL", "Honeycombing + air_trapping - UIP blocked, need fibrotic_hp"
            if is_mosaic:
                return "FAIL", "Honeycombing + mosaic - UIP blocked, need fibrotic_hp"

            # UIP is allowed if proper distribution and fibrotic features
            if is_honeycombing and is_basal and is_subpleural and (is_traction or is_reticulation):
                return "PASS", "Classic UIP pattern: honeycombing + basal/lower + subpleural + traction/reticulation"

        return "PASS", f"Diagnosis {diagnosis} appropriate for findings"


class DifferentialDiagnosisAgent:
    """Ensures replacement diagnosis when UIP is blocked."""

    @staticmethod
    def evaluate(case_id: str, location_context: Dict, findings: List[str],
                 diagnosis: str, report_text: str) -> Tuple[str, str]:
        """
        Check if replacement diagnosis provided when UIP blocked.

        Returns: (verdict, reason)
        """
        is_unilateral = location_context.get('laterality') in ['left', 'right']
        is_focal = location_context.get('extent') == 'focal'
        is_upper_lobe = location_context.get('cranio_caudal') == 'upper'
        is_air_trapping = 'air_trapping' in findings
        is_mosaic = 'mosaic_attenuation' in findings
        is_honeycombing = 'honeycombing' in findings

        # Check if UIP should be blocked
        uip_blocked = is_honeycombing and (is_unilateral or is_focal or is_upper_lobe or is_air_trapping or is_mosaic)

        if not uip_blocked:
            return "PASS", "UIP not blocked - no replacement needed"

        # UIP is blocked - must have replacement
        uip_variants = ['probable_uip', 'definite_uip', 'confident UIP', 'вероятный UIP']
        has_uip = any(variant in report_text for variant in uip_variants)

        if has_uip:
            return "FAIL", "UIP appears in report despite being blocked by distribution"

        # Check for generic fallback
        if "неспецифичны" in report_text and "Требуется клинико" in report_text:
            if is_unilateral or is_focal:
                return "FAIL", "Generic fallback present - need localized_scarring/post-inflammatory"
            if is_upper_lobe:
                return "FAIL", "Generic fallback present - need fibrotic_hp/alternative"

        return "PASS", "Replacement diagnosis or appropriate handling provided"


class ReportQualityAgent:
    """Checks report for clinical appropriateness and Russian quality."""

    @staticmethod
    def evaluate(report_text: str) -> Tuple[str, List[str]]:
        """
        Quality check on report.

        Returns: (verdict, violations: List[str])
        """
        violations = []

        # Forbidden internal keys
        forbidden_keys = [
            'honeycombing', 'traction_bronchiectasis', 'reticulation',
            'fibrotic_hp', 'probable_uip', 'definite_uip', 'localized_scarring'
        ]

        for key in forbidden_keys:
            if key in report_text.lower():
                violations.append(f"Internal key leaked: {key}")

        # Forbidden Russian phrases
        forbidden_phrases = [
            "Требуется дополнительная оплата",
            "хи махание",
            "в низком легком"
        ]

        for phrase in forbidden_phrases:
            if phrase in report_text:
                violations.append(f"Forbidden phrase: {phrase}")

        # Check for generic fallback when it shouldn't be there
        if "неспецифичны" in report_text and "Требуется клинико" in report_text:
            # This might be OK in some cases, but not if diagnosis should be available
            pass  # Will be checked by other agents

        if violations:
            return "FAIL", violations
        return "PASS", []


class MultiTrackAgent:
    """Evaluates multi-track independence statements."""

    @staticmethod
    def evaluate(num_findings: int, report_text: str) -> Tuple[str, str]:
        """
        Check for independence statement in multi-track cases.

        Returns: (verdict, reason)
        """
        if num_findings < 2:
            return "PASS", "Single track - no independence statement needed"

        required_statement = "независимые патологические процессы"

        if required_statement in report_text:
            return "PASS", f"Independence statement present (multi-track: {num_findings} findings)"

        return "FAIL", f"Multi-track ({num_findings} findings) missing independence statement"


class RadiologyProfessorAgent:
    """Final clinical authority. Integrates all agent opinions."""

    @staticmethod
    def final_verdict(case_id: str, agents_verdicts: Dict[str, Tuple[str, str]]) -> Tuple[str, str, str]:
        """
        Synthesize all agent verdicts into final clinical pass/fail.

        Returns: (verdict, clinical_reasoning, severity)
        """
        failures = {k: v[1] for k, v in agents_verdicts.items() if v[0] == "FAIL"}

        if not failures:
            return "PASS", "All agents pass - case clinically sound", "PASS"

        # Check severity
        critical_failures = [
            "UIP appears in report despite being blocked",
            "Generic fallback present - need",
            "unilateral or focal honeycombing",
            "upper-lobe honeycombing",
            "air_trapping",
        ]

        is_critical = any(
            any(crit in reason for crit in critical_failures)
            for reason in failures.values()
        )

        reasoning = f"{case_id}: {'; '.join(failures.values())}"
        severity = "FAIL_CRITICAL" if is_critical else "FAIL_MINOR"

        return "FAIL", reasoning, severity
