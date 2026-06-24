#!/usr/bin/env python3
"""
Clinical Report Quality Audit Suite
Tests 20 diagnostic scenarios for:
- snake_case leaks
- ID leaks (pattern/finding IDs)
- Terminology errors
- Formatting issues
- Placeholder text
- Report professionalism
"""

import json
import re
import sys
from pathlib import Path
from typing import Dict, List, Any, Tuple
from dataclasses import dataclass, field

# Add project to path
sys.path.insert(0, str(Path(__file__).parent))

from src.core.workflow_engine import WorkflowEngine
from src.api.main import AnalysisRequest, StructuredFinding, LocationContextModel


@dataclass
class ReportDefect:
    """Single report defect finding."""
    defect_type: str  # snake_case_leak, id_leak, terminology_error, etc.
    severity: str    # critical, warning, info
    location: str    # description, differential_diagnosis, impression, justification
    text: str        # The problematic text
    excerpt: str     # Context around the issue


@dataclass
class ReportAudit:
    """Audit results for a single report."""
    scenario_id: int
    scenario_name: str
    report: Dict[str, str]
    defects: List[ReportDefect] = field(default_factory=list)
    quality_score: float = 0.0
    grading: str = ""


class ReportQualityAuditor:
    """Audits clinical reports for quality issues."""

    # Patterns to detect defects
    SNAKE_CASE_PATTERN = re.compile(r'\b[a-z_]+_[a-z_]*\b')
    ID_LEAK_PATTERN = re.compile(r'\b(finding_|pattern_|syndrome_|diagnosis_|feature_)[a-z_]*\b')
    PLACEHOLDER_PATTERN = re.compile(r'\[\w+\]|{{[\w_]+}}|\{%[\w\s]+%\}')

    # Medical terminology that should NOT appear
    FORBIDDEN_TERMS = {
        'ground_glass': ('ground-glass opacity', 'ground_glass'),
        'honey_combing': ('honeycombing', 'honey_combing'),
        'traction_bronchiectasis': ('traction bronchiectasis', 'traction_bronchiectasis'),
        'basal': ('basilar', 'basal'),  # radiologist says basilar
        'upper_lobe': ('upper lobe', 'upper_lobe'),
        'lower_lobe': ('lower lobe', 'lower_lobe'),
        'bilateral': ('bilateral', 'bilateral'),  # OK if not underscored
        'unilateral': ('unilateral', 'unilateral'),  # OK if not underscored
        'consolidation': ('consolidation', 'consolidation'),  # OK if not underscored
        'fibrotic_hp': ('fibrotic hypersensitivity pneumonitis', 'fibrotic_hp'),
        'definite_uip': ('Definite UIP', 'definite_uip'),
        'probable_uip': ('Probable UIP', 'probable_uip'),
        'fibrotic_nsip': ('fibrotic NSIP', 'fibrotic_nsip'),
        'cavity': ('cavitation', 'cavity'),  # in ILD context
    }

    # Expected clinical terminology by section
    EXPECTED_TERMS = {
        'description': [
            'ground-glass', 'honeycombing', 'traction', 'reticulation',
            'consolidation', 'cavitation', 'opacity', 'attenuation',
            'basilar', 'apical', 'central', 'peripheral',
            'bilateral', 'unilateral', 'symmetric', 'asymmetric',
            'lower lobe', 'upper lobe', 'lingula',
        ],
        'differential': [
            'UIP', 'NSIP', 'hypersensitivity pneumonitis',
            'organizing pneumonia', 'infection', 'sarcoidosis',
        ],
        'impression': [
            'pattern', 'compatible with', 'consistent with',
            'cannot exclude', 'recommend', 'follow-up',
        ]
    }

    def audit_report(self, audit: ReportAudit) -> None:
        """Run full audit on a report."""
        report = audit.report

        # Check each section
        for section_name in ['description', 'differential_diagnosis', 'impression', 'diagnostic_justification']:
            if section_name not in report:
                continue
            text = report[section_name]

            self._check_snake_case(audit, section_name, text)
            self._check_id_leaks(audit, section_name, text)
            self._check_terminology(audit, section_name, text)
            self._check_placeholders(audit, section_name, text)
            self._check_structure(audit, section_name, text)
            self._check_repetition(audit, section_name, text)

        # Calculate quality score
        self._calculate_quality_score(audit)

    def _check_snake_case(self, audit: ReportAudit, section: str, text: str) -> None:
        """Detect snake_case leaks."""
        matches = self.SNAKE_CASE_PATTERN.findall(text)
        for match in matches:
            # Skip legitimate medical terms like "basal_drop" if clinical context
            if match in ['basal_drop', 'basilar_distribution']:
                continue
            if '_' in match and match.lower() not in ['t', 'x', 'ct']:
                excerpt = self._extract_excerpt(text, match)
                audit.defects.append(ReportDefect(
                    defect_type='snake_case_leak',
                    severity='critical',
                    location=section,
                    text=match,
                    excerpt=excerpt
                ))

    def _check_id_leaks(self, audit: ReportAudit, section: str, text: str) -> None:
        """Detect internal ID leaks."""
        # Pattern IDs: ground_glass, honeycombing_id, etc.
        id_patterns = [
            r'\b[a-z_]*_id\b',
            r'\b(pattern|finding|feature|syndrome|diagnosis)_\w+\b',
            r'\b(definite_uip|probable_uip|fibrotic_hp|fibrotic_nsip|localized_\w+)\b',
            r'\bground_glass\b',
            r'\bhoney_combing\b',
            r'\btraction_bronchiectasis\b',
            r'\bcavitation_finding\b',
            r'\borganizing_pneumonia\b',
        ]

        for pattern in id_patterns:
            matches = re.finditer(pattern, text)
            for match in matches:
                excerpt = self._extract_excerpt(text, match.group())
                audit.defects.append(ReportDefect(
                    defect_type='id_leak',
                    severity='critical',
                    location=section,
                    text=match.group(),
                    excerpt=excerpt
                ))

    def _check_terminology(self, audit: ReportAudit, section: str, text: str) -> None:
        """Detect medical terminology errors."""
        for bad_term, (good_term, orig) in self.FORBIDDEN_TERMS.items():
            if orig in text:
                # Check if it's snake_cased or malformed
                if '_' in orig and orig != good_term:
                    excerpt = self._extract_excerpt(text, orig)
                    audit.defects.append(ReportDefect(
                        defect_type='terminology_error',
                        severity='critical',
                        location=section,
                        text=f'"{orig}" should be "{good_term}"',
                        excerpt=excerpt
                    ))

    def _check_placeholders(self, audit: ReportAudit, section: str, text: str) -> None:
        """Detect placeholder text."""
        if self.PLACEHOLDER_PATTERN.search(text):
            matches = self.PLACEHOLDER_PATTERN.findall(text)
            for match in matches:
                excerpt = self._extract_excerpt(text, match)
                audit.defects.append(ReportDefect(
                    defect_type='placeholder_text',
                    severity='critical',
                    location=section,
                    text=match,
                    excerpt=excerpt
                ))

        # Check for [BLANK], undefined, etc.
        if re.search(r'\[BLANK\]|\[undefined\]|undefined|null', text, re.IGNORECASE):
            audit.defects.append(ReportDefect(
                defect_type='placeholder_text',
                severity='critical',
                location=section,
                text='[BLANK] or undefined placeholder',
                excerpt=text[:100]
            ))

    def _check_structure(self, audit: ReportAudit, section: str, text: str) -> None:
        """Check report structure quality."""
        # Description should be prose, not bullet points
        if section == 'description' and text.startswith('•') or text.startswith('-'):
            excerpt = self._extract_excerpt(text, '•')
            audit.defects.append(ReportDefect(
                defect_type='formatting_error',
                severity='warning',
                location=section,
                text='Description should be prose, not bullet points',
                excerpt=excerpt
            ))

        # Check for vague language
        if section in ['differential_diagnosis', 'impression']:
            if re.search(r'\?+$', text):  # Ends with questions
                audit.defects.append(ReportDefect(
                    defect_type='unclear_hierarchy',
                    severity='warning',
                    location=section,
                    text='Report ends with questions (unclear)',
                    excerpt=text[-50:]
                ))

    def _check_repetition(self, audit: ReportAudit, section: str, text: str) -> None:
        """Detect excessive repetition."""
        # Simple heuristic: check for repeated phrases
        words = text.split()
        if len(words) > 10:
            # Check if first 3 words appear again
            first_phrase = ' '.join(words[:3])
            if text.count(first_phrase) > 1:
                audit.defects.append(ReportDefect(
                    defect_type='repetition',
                    severity='warning',
                    location=section,
                    text=f'Repeated phrase: "{first_phrase}"',
                    excerpt=text[:100]
                ))

    def _extract_excerpt(self, text: str, keyword: str, context_chars: int = 50) -> str:
        """Extract context around a keyword."""
        idx = text.find(keyword)
        if idx == -1:
            return text[:100]
        start = max(0, idx - context_chars)
        end = min(len(text), idx + len(keyword) + context_chars)
        return text[start:end] + ("..." if end < len(text) else "")

    def _calculate_quality_score(self, audit: ReportAudit) -> None:
        """Calculate overall quality score (0-100)."""
        if not audit.defects:
            audit.quality_score = 100.0
            audit.grading = "EXCELLENT"
            return

        # Score calculation:
        # - Critical defect: -10 points
        # - Warning defect: -3 points
        # - Info defect: -1 point
        score = 100.0
        for defect in audit.defects:
            if defect.severity == 'critical':
                score -= 10
            elif defect.severity == 'warning':
                score -= 3
            else:
                score -= 1

        audit.quality_score = max(0, score)

        if audit.quality_score >= 95:
            audit.grading = "EXCELLENT"
        elif audit.quality_score >= 80:
            audit.grading = "GOOD"
        elif audit.quality_score >= 70:
            audit.grading = "ACCEPTABLE"
        else:
            audit.grading = "POOR"


def create_test_scenarios() -> List[Dict[str, Any]]:
    """Create 20 test scenarios."""
    return [
        # 1. Focal ground glass case
        {
            'id': 1,
            'name': 'Focal ground glass - central',
            'findings': ['ground_glass'],
            'location': {
                'laterality': None,
                'cranio_caudal': 'mid_lung',
                'axial_distribution': 'central',
                'extent': 'focal',
                'symmetry': None,
            },
            'check': 'no "ground_glass" in report; clinical term "ground-glass opacity"'
        },
        # 2. UIP definite case
        {
            'id': 2,
            'name': 'UIP definite - classic',
            'findings': ['honeycombing', 'traction_bronchiectasis', 'reticulation', 'basal', 'bilateral'],
            'location': {
                'laterality': 'bilateral',
                'cranio_caudal': 'lower_lobe',
                'axial_distribution': 'subpleural',
                'extent': 'diffuse',
                'symmetry': 'symmetric',
            },
            'check': '"Definite UIP" terminology; no snake_case'
        },
        # 3. HP suspected case
        {
            'id': 3,
            'name': 'HP suspected - air trapping',
            'findings': ['air_trapping', 'mosaic_attenuation', 'centrilobular', 'upper_lobe'],
            'location': {
                'laterality': 'bilateral',
                'cranio_caudal': 'upper_lobe',
                'axial_distribution': 'diffuse',
                'extent': 'mild',
                'symmetry': 'symmetric',
            },
            'check': '"Hypersensitivity pneumonitis" not "fibrotic_hp"'
        },
        # 4. Infection with cavity
        {
            'id': 4,
            'name': 'Cavitary infection',
            'findings': ['consolidation', 'cavitation', 'pleural_effusion'],
            'location': {
                'laterality': 'unilateral',
                'cranio_caudal': 'upper_lobe',
                'axial_distribution': 'apical',
                'extent': 'focal',
                'symmetry': None,
            },
            'check': '"Cavitary consolidation" not "cavitation_finding"'
        },
        # 5. Mixed reticulation + ground glass
        {
            'id': 5,
            'name': 'Mixed reticular + ground-glass',
            'findings': ['reticulation', 'ground_glass', 'bilateral'],
            'location': {
                'laterality': 'bilateral',
                'cranio_caudal': 'lower_lobe',
                'axial_distribution': 'peripheral',
                'extent': 'diffuse',
                'symmetry': 'symmetric',
            },
            'check': 'clear distinction between patterns; no snake_case'
        },
        # 6. Minimal air trapping
        {
            'id': 6,
            'name': 'Minimal air trapping - HP',
            'findings': ['air_trapping'],
            'location': {
                'laterality': 'bilateral',
                'cranio_caudal': 'mid_lung',
                'axial_distribution': 'diffuse',
                'extent': 'minimal',
                'symmetry': 'symmetric',
            },
            'check': 'not over-confident in diagnosis; reflects uncertainty'
        },
        # 7. Apical scarring
        {
            'id': 7,
            'name': 'Apical scar-like opacity',
            'findings': ['scar_like_opacity', 'upper_lobe', 'unilateral'],
            'location': {
                'laterality': 'unilateral',
                'cranio_caudal': 'upper_lobe',
                'axial_distribution': 'apical',
                'extent': 'focal',
                'symmetry': None,
            },
            'check': '"Scar-like opacity" not system ID terms'
        },
        # 8. Organizing pneumonia pattern
        {
            'id': 8,
            'name': 'Organizing pneumonia - OP',
            'findings': ['consolidation', 'bronchocentric', 'ground_glass'],
            'location': {
                'laterality': 'bilateral',
                'cranio_caudal': 'mid_lung',
                'axial_distribution': 'peribronchovascular',
                'extent': 'mild',
                'symmetry': 'symmetric',
            },
            'check': '"Organizing pneumonia" not "organizing_pneumonia"'
        },
        # 9. Infection - single cavitation
        {
            'id': 9,
            'name': 'Single cavity + consolidation',
            'findings': ['consolidation', 'cavitation'],
            'location': {
                'laterality': 'unilateral',
                'cranio_caudal': 'upper_lobe',
                'axial_distribution': 'apical_posterior',
                'extent': 'focal',
                'symmetry': None,
            },
            'check': 'proper infection terminology; no ID leaks'
        },
        # 10. NSIP pattern
        {
            'id': 10,
            'name': 'NSIP - ground glass + reticulation',
            'findings': ['ground_glass', 'reticulation', 'subpleural_sparing', 'symmetric'],
            'location': {
                'laterality': 'bilateral',
                'cranio_caudal': 'lower_lobe',
                'axial_distribution': 'peripheral',
                'extent': 'diffuse',
                'symmetry': 'symmetric',
            },
            'check': '"NSIP" or "nonspecific interstitial pneumonia" not "fibrotic_nsip"'
        },
        # 11. Sarcoidosis - nodular
        {
            'id': 11,
            'name': 'Sarcoidosis - nodular',
            'findings': ['nodular', 'bilateral', 'lymphadenopathy'],
            'location': {
                'laterality': 'bilateral',
                'cranio_caudal': None,
                'axial_distribution': 'hilar_mediastinal',
                'extent': 'diffuse',
                'symmetry': 'symmetric',
            },
            'check': '"Nodular opacities" not "nodular_finding"'
        },
        # 12. Pleural effusion
        {
            'id': 12,
            'name': 'Pleural effusion - bilateral',
            'findings': ['pleural_effusion', 'bilateral'],
            'location': {
                'laterality': 'bilateral',
                'cranio_caudal': 'basilar',
                'axial_distribution': 'pleural',
                'extent': 'moderate',
                'symmetry': 'symmetric',
            },
            'check': '"Pleural effusion" terminology; proper description'
        },
        # 13. Infection - miliary pattern
        {
            'id': 13,
            'name': 'Miliary pattern - TB',
            'findings': ['miliary', 'bilateral', 'upper_lobe'],
            'location': {
                'laterality': 'bilateral',
                'cranio_caudal': 'upper_lobe',
                'axial_distribution': 'diffuse',
                'extent': 'diffuse',
                'symmetry': 'symmetric',
            },
            'check': '"Miliary pattern" not system IDs; proper TB terminology'
        },
        # 14. Mixed UIP + infection overlap
        {
            'id': 14,
            'name': 'UIP-like + infection (consolidation)',
            'findings': ['honeycombing', 'consolidation', 'basal'],
            'location': {
                'laterality': 'bilateral',
                'cranio_caudal': 'lower_lobe',
                'axial_distribution': 'basilar',
                'extent': 'diffuse',
                'symmetry': 'asymmetric',
            },
            'check': 'clear differential between competing diagnoses'
        },
        # 15. Acute infection - lobar pneumonia
        {
            'id': 15,
            'name': 'Lobar pneumonia',
            'findings': ['consolidation'],
            'location': {
                'laterality': 'unilateral',
                'cranio_caudal': 'lower_lobe',
                'axial_distribution': 'lobar',
                'extent': 'lobar',
                'symmetry': None,
            },
            'check': '"Lobar consolidation" or "pneumonia"; clinical language'
        },
        # 16. HP + organizing pneumonia overlap
        {
            'id': 16,
            'name': 'HP overlap with organizing pneumonia',
            'findings': ['air_trapping', 'consolidation', 'ground_glass'],
            'location': {
                'laterality': 'bilateral',
                'cranio_caudal': 'mid_lung',
                'axial_distribution': 'peribronchovascular',
                'extent': 'mild',
                'symmetry': 'symmetric',
            },
            'check': 'differential clarity; proper terminology'
        },
        # 17. Severe UIP progression
        {
            'id': 17,
            'name': 'Severe UIP - traction, honeycombing',
            'findings': ['honeycombing', 'traction_bronchiectasis', 'bronchiectasis', 'basal', 'bilateral'],
            'location': {
                'laterality': 'bilateral',
                'cranio_caudal': 'lower_lobe',
                'axial_distribution': 'basilar',
                'extent': 'severe',
                'symmetry': 'symmetric',
            },
            'check': 'severity language appropriate; "severe" used correctly'
        },
        # 18. Lymphangitic carcinomatosis
        {
            'id': 18,
            'name': 'Lymphangitic spread',
            'findings': ['reticulation', 'peribronchovascular_thickening'],
            'location': {
                'laterality': 'bilateral',
                'cranio_caudal': None,
                'axial_distribution': 'peribronchovascular',
                'extent': 'diffuse',
                'symmetry': 'asymmetric',
            },
            'check': 'proper terminology; no misleading ILD diagnosis'
        },
        # 19. Atypical presentation - mixed findings
        {
            'id': 19,
            'name': 'Atypical mixed - no clear diagnosis',
            'findings': ['ground_glass', 'nodular', 'pleural_effusion'],
            'location': {
                'laterality': 'bilateral',
                'cranio_caudal': 'mid_lung',
                'axial_distribution': 'random',
                'extent': 'mild',
                'symmetry': 'asymmetric',
            },
            'check': 'acknowledges uncertainty; recommends follow-up'
        },
        # 20. Early interstitial disease
        {
            'id': 20,
            'name': 'Early interstitial disease - subtle',
            'findings': ['ground_glass', 'mild_reticulation'],
            'location': {
                'laterality': 'bilateral',
                'cranio_caudal': 'lower_lobe',
                'axial_distribution': 'peripheral',
                'extent': 'minimal',
                'symmetry': 'symmetric',
            },
            'check': 'careful language; "subtle" or "minimal" changes appropriate'
        },
    ]


async def run_audit_suite():
    """Run the full audit suite."""
    print("\n" + "="*100)
    print("CLINICAL REPORT QUALITY AUDIT - 20 SCENARIOS")
    print("="*100 + "\n")

    # Initialize workflow engine and auditor
    patterns_dir = Path(__file__).parent / "src" / "data" / "patterns"
    rules_dir = Path(__file__).parent / "src" / "data" / "rules"

    try:
        workflow_engine = WorkflowEngine(
            patterns_dir=str(patterns_dir),
            rules_dir=str(rules_dir)
        )
    except Exception as e:
        print(f"ERROR: Failed to initialize WorkflowEngine: {e}")
        return

    auditor = ReportQualityAuditor()
    scenarios = create_test_scenarios()

    all_audits = []

    # Run each scenario
    for scenario in scenarios:
        print(f"\nSCENARIO {scenario['id']}: {scenario['name']}")
        print("-" * 80)

        # Convert findings to structured findings with location context
        location_ctx = LocationContextModel(**scenario['location'])
        structured_findings = [
            StructuredFinding(
                pattern=finding,
                location_context=location_ctx,
                derived_location_features=[],
                source='audit_test'
            )
            for finding in scenario['findings']
        ]

        # Run through workflow
        try:
            # Create analysis request (location-first)
            findings_set = set(scenario['findings'])

            # Execute full workflow
            result = workflow_engine.execute_workflow(findings=findings_set)

            # Extract report
            if 'report' in result and result['report']:
                report = result['report']

                # Create audit record
                audit = ReportAudit(
                    scenario_id=scenario['id'],
                    scenario_name=scenario['name'],
                    report=report
                )

                # Run audit
                auditor.audit_report(audit)
                all_audits.append(audit)

                # Print results
                print(f"Quality Score: {audit.quality_score:.1f}/100 ({audit.grading})")
                print(f"\nDescription:\n{report.get('description', 'N/A')[:200]}...")
                print(f"\nDifferential:\n{report.get('differential_diagnosis', 'N/A')[:200]}...")

                if audit.defects:
                    print(f"\nDefects Found ({len(audit.defects)}):")
                    for defect in audit.defects[:5]:  # Show first 5
                        print(f"  • [{defect.severity.upper()}] {defect.defect_type} in {defect.location}")
                        print(f"    Text: {defect.text}")
                        print(f"    Context: ...{defect.excerpt}...")
            else:
                print("ERROR: No report generated")

        except Exception as e:
            print(f"ERROR: {e}")
            import traceback
            traceback.print_exc()

    # Generate summary report
    print("\n" + "="*100)
    print("AUDIT SUMMARY")
    print("="*100 + "\n")

    if not all_audits:
        print("No audits completed")
        return

    # Calculate statistics
    excellent = sum(1 for a in all_audits if a.grading == "EXCELLENT")
    good = sum(1 for a in all_audits if a.grading == "GOOD")
    acceptable = sum(1 for a in all_audits if a.grading == "ACCEPTABLE")
    poor = sum(1 for a in all_audits if a.grading == "POOR")
    avg_score = sum(a.quality_score for a in all_audits) / len(all_audits)

    print(f"Total Scenarios: {len(all_audits)}")
    print(f"Average Quality Score: {avg_score:.1f}/100")
    print(f"\nGrading Distribution:")
    print(f"  • EXCELLENT (95-100): {excellent}")
    print(f"  • GOOD (80-94):       {good}")
    print(f"  • ACCEPTABLE (70-79): {acceptable}")
    print(f"  • POOR (<70):         {poor}")

    # Aggregate defects
    all_defects = [d for a in all_audits for d in a.defects]
    if all_defects:
        defect_types = {}
        for defect in all_defects:
            dt = defect.defect_type
            defect_types[dt] = defect_types.get(dt, 0) + 1

        print(f"\nTotal Defects: {len(all_defects)}")
        print(f"Defect Types:")
        for dt, count in sorted(defect_types.items(), key=lambda x: -x[1]):
            print(f"  • {dt}: {count}")

        # Find top defects
        print(f"\nTop Defects by Type:")
        for dt in sorted(set(d.defect_type for d in all_defects)):
            matching = [d for d in all_defects if d.defect_type == dt]
            print(f"  • {dt} ({len(matching)} instances)")
            for d in matching[:2]:
                print(f"      - {d.text[:60]}")

    # Recommendation
    print(f"\n{'='*80}")
    if avg_score >= 80:
        recommendation = "YES - Acceptable for clinical review with minor issues"
    elif avg_score >= 70:
        recommendation = "CONDITIONAL - Needs terminology review before deployment"
    else:
        recommendation = "NO - Multiple critical issues require fixes"

    print(f"Recommendation: {recommendation}")
    print(f"{'='*80}\n")

    # Output detailed audit log
    output_file = Path(__file__).parent / "audit_results.json"
    audit_data = {
        'summary': {
            'total_scenarios': len(all_audits),
            'average_score': avg_score,
            'grading_distribution': {
                'excellent': excellent,
                'good': good,
                'acceptable': acceptable,
                'poor': poor,
            },
            'recommendation': recommendation,
        },
        'audits': [
            {
                'scenario_id': a.scenario_id,
                'scenario_name': a.scenario_name,
                'quality_score': a.quality_score,
                'grading': a.grading,
                'defect_count': len(a.defects),
                'defects': [
                    {
                        'type': d.defect_type,
                        'severity': d.severity,
                        'location': d.location,
                        'text': d.text,
                        'excerpt': d.excerpt,
                    }
                    for d in a.defects
                ]
            }
            for a in all_audits
        ]
    }

    with open(output_file, 'w') as f:
        json.dump(audit_data, f, indent=2, ensure_ascii=False)

    print(f"Full audit report saved to: {output_file}\n")


if __name__ == '__main__':
    import asyncio
    asyncio.run(run_audit_suite())
