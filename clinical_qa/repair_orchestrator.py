"""
Lead Architect Agent — Identifies exact repair targets.
"""

class LeadArchitectAgent:
    """Analyzes failures and prescribes minimal fixes."""

    @staticmethod
    def diagnose_failure(case_id: str, failure_reason: str, diagnosis: str) -> dict:
        """
        Identify root cause and repair target.

        Returns: {
            'file': str,
            'function': str,
            'root_cause': str,
            'patch_target': str,
            'patch_type': 'logic' | 'mapping' | 'flow'
        }
        """

        # Unilateral/focal/upper-lobe honeycombing getting probable_uip
        if "UIP appears in report despite being blocked" in failure_reason:
            if "unilateral" in failure_reason or "focal" in failure_reason:
                return {
                    'file': 'src/core/differential_engine.py',
                    'function': '_get_uip_replacement_diagnosis',
                    'root_cause': 'location_context not extracted from region_id in API request',
                    'patch_target': 'workflow_engine execute_workflow()',
                    'patch_type': 'flow',
                    'action': 'Ensure location_context fields are populated from region_id mapping before workflow exec'
                }
            elif "upper-lobe" in failure_reason:
                return {
                    'file': 'src/core/differential_engine.py',
                    'function': '_get_uip_replacement_diagnosis',
                    'root_cause': 'cranio_caudal not extracted properly',
                    'patch_target': 'workflow_engine or API location extraction',
                    'patch_type': 'flow',
                    'action': 'Verify location_context.cranio_caudal is populated from zone mapping'
                }

        # Generic fallback when replacement exists
        if "Generic fallback present" in failure_reason:
            return {
                'file': 'src/core/report_engine.py',
                'function': '_generate_clinical_differential',
                'root_cause': 'differential engine returning None or generic diagnosis',
                'patch_target': 'differential_engine.generate_differential',
                'patch_type': 'logic',
                'action': 'Check if location_context is passed and structured_finding is available'
            }

        # Multi-track missing independence statement
        if "independence statement" in failure_reason:
            return {
                'file': 'src/core/report_engine.py',
                'function': 'generate_report',
                'root_cause': 'multi_track_statement not generated or not included in report',
                'patch_target': 'report_engine.generate_report',
                'patch_type': 'logic',
                'action': 'Ensure multi_track_statement added for len(structured_findings) >= 2'
            }

        return {
            'file': 'unknown',
            'function': 'unknown',
            'root_cause': failure_reason,
            'patch_target': 'investigation needed',
            'patch_type': 'unknown',
            'action': 'Manual investigation required'
        }


class AutoPatchAgent:
    """Applies minimal surgical fixes."""

    @staticmethod
    def generate_patch(diagnosis: dict) -> dict:
        """Generate minimal patch for diagnosed failure."""

        if "location_context not extracted from region_id" in diagnosis.get('root_cause', ''):
            return {
                'type': 'flow_fix',
                'file': 'src/api/main.py',
                'location': 'in /analyze endpoint, before execute_workflow',
                'action': 'Extract laterality and cranio_caudal from region_id if location_context fields are None',
                'code_change': '''
# PATCH: Extract location from region_id if not populated
if request.structured_findings and not all([
    request.structured_findings[0].location_context.laterality,
    request.structured_findings[0].location_context.cranio_caudal
]):
    region_id = request.structured_findings[0].region_id
    mapping = {
        'left_upper': {'laterality': 'left', 'cranio_caudal': 'upper'},
        'left_lower': {'laterality': 'left', 'cranio_caudal': 'lower'},
        'right_upper': {'laterality': 'right', 'cranio_caudal': 'upper'},
        'right_lower': {'laterality': 'right', 'cranio_caudal': 'lower'},
        'right_middle': {'laterality': 'right', 'cranio_caudal': 'middle'},
    }
    if region_id in mapping:
        request.structured_findings[0].location_context.laterality = mapping[region_id]['laterality']
        request.structured_findings[0].location_context.cranio_caudal = mapping[region_id]['cranio_caudal']
'''
            }

        return {'type': 'unknown', 'action': 'Cannot auto-generate patch - manual review needed'}
