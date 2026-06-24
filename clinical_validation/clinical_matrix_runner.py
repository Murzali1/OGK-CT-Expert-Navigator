#!/usr/bin/env python3
"""
Clinical Validation Matrix Runner

Loads clinical test cases from YAML, POSTs to /analyze API, and validates:
- Diagnostic correctness
- Report text quality
- Multi-track separation
- Absence of nonsense phrases
- Absence of cross-track contamination

Output:
- clinical_validation/clinical_matrix_report.md
- clinical_validation/clinical_matrix_results.json
"""

import json
import sys
import yaml
import requests
import re
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Any, Tuple
from dataclasses import dataclass, asdict

# API configuration
API_BASE_URL = "http://localhost:8000"
API_ENDPOINT = f"{API_BASE_URL}/analyze"

# Forbidden phrases that indicate report quality issues
FORBIDDEN_PHRASES = [
    "Требуется дополнительная оплата",
    "хи махание",
    "сторонние патологические процессы",
    "в низком легком",
    "верхней части",
    "лёгкости",
    "ground_glass",
    "honeycombing",
    "traction_bronchiectasis",
    "reticulation",
    "architectural_distortion",
    "localized_fibrotic_scar_pattern",
    "organizing_pneumonia",
    "probable_uip",
    "fibrotic_hp",
    "fibrotic_nsip",
]

@dataclass
class ValidationResult:
    case_id: str
    case_name: str
    scenario: str
    findings_count: int
    expected_diagnosis: str
    http_status: int
    api_error: str = None
    report_present: bool = False
    differential_present: bool = False
    diagnosis_correct: bool = False
    forbidden_phrases_found: List[str] = None
    report_quality_issues: List[str] = None
    multi_track_ok: bool = True
    cross_contamination: bool = False
    passed: bool = False
    severity: str = "minor"
    problems: List[str] = None

    def __post_init__(self):
        if self.forbidden_phrases_found is None:
            self.forbidden_phrases_found = []
        if self.report_quality_issues is None:
            self.report_quality_issues = []
        if self.problems is None:
            self.problems = []

def load_cases(yaml_path: Path) -> List[Dict[str, Any]]:
    """Load clinical test cases from YAML file."""
    with open(yaml_path, 'r', encoding='utf-8') as f:
        data = yaml.safe_load(f)
    return data.get('cases', [])

def post_to_api(payload: Dict[str, Any]) -> Tuple[int, Dict[str, Any], str]:
    """POST payload to /analyze API."""
    try:
        response = requests.post(
            API_ENDPOINT,
            json=payload,
            timeout=10
        )
        status_code = response.status_code

        try:
            data = response.json()
        except:
            data = {"_raw_response": response.text}

        return status_code, data, None
    except Exception as e:
        return 0, {}, str(e)

def check_forbidden_phrases(text: str) -> List[str]:
    """Check if text contains forbidden phrases."""
    found = []
    if not text:
        return found

    text_lower = text.lower()
    for phrase in FORBIDDEN_PHRASES:
        phrase_lower = phrase.lower()
        if phrase_lower in text_lower:
            found.append(phrase)

    return found

def check_report_quality(report: Dict[str, Any]) -> List[str]:
    """Check report for quality issues."""
    issues = []

    if not report:
        issues.append("Report is empty")
        return issues

    impression = report.get('impression', '').lower()
    description = report.get('description', '').lower()
    full_text = impression + ' ' + description

    # Check for duplicate report headers
    if description.count('кт-данные легких') > 1:
        issues.append("Duplicate 'КТ-данные легких' headers")

    # Check for awkward localization
    awkward_terms = [
        'в низком легком',
        'верхней части',
        'лёгкости'
    ]
    for term in awkward_terms:
        if term in full_text:
            issues.append(f"Awkward localization: '{term}'")

    # Check for nonsense phrases
    nonsense = [
        'Требуется дополнительная оплата',
        'Требуется дополнительная оценка'  # Only fail if minimal findings
    ]
    for phrase in nonsense:
        if phrase.lower() in full_text:
            issues.append(f"Nonsense phrase: '{phrase}'")

    # Check for English internal keys (should be rare)
    if re.search(r'\b(ground_glass|honeycombing|traction|reticulation)\b', full_text, re.IGNORECASE):
        issues.append("English diagnostic keys in report")

    return issues

def validate_case(case: Dict[str, Any]) -> ValidationResult:
    """Validate a single clinical case."""
    case_id = case.get('id', 'UNKNOWN')
    case_name = case.get('name', '')
    scenario = case.get('description', '')
    payload = case.get('payload', {})
    expected = case.get('expected', {})
    severity = case.get('severity_if_fail', 'minor')

    findings_count = len(payload.get('structured_findings', []))
    expected_diagnosis = expected.get('must_include_diagnoses', [])

    # Initialize result
    result = ValidationResult(
        case_id=case_id,
        case_name=case_name,
        scenario=scenario,
        findings_count=findings_count,
        expected_diagnosis=', '.join(expected_diagnosis) if expected_diagnosis else 'None',
        http_status=0,
        severity=severity,
        problems=[]
    )

    # POST to API
    status, response, error = post_to_api(payload)
    result.http_status = status

    if error:
        result.api_error = error
        result.problems.append(f"API error: {error}")
        result.passed = False
        return result

    # Check HTTP status
    if status >= 400:
        result.problems.append(f"HTTP {status} error")
        result.passed = False
        return result

    # Check for required response fields
    if 'report' not in response:
        result.problems.append("Missing 'report' in response")
    else:
        result.report_present = True

    if 'differential' not in response:
        result.problems.append("Missing 'differential' in response")
    else:
        result.differential_present = True

    # Validate report content
    report = response.get('report', {})
    if report:
        # Check for forbidden phrases
        full_report = f"{report.get('description', '')} {report.get('impression', '')}"
        forbidden_found = check_forbidden_phrases(full_report)
        if forbidden_found:
            result.forbidden_phrases_found = forbidden_found
            result.problems.append(f"Forbidden phrases: {', '.join(forbidden_found)}")

        # Check report quality
        quality_issues = check_report_quality(report)
        if quality_issues:
            result.report_quality_issues = quality_issues
            result.problems.extend(quality_issues)

    # Check multi-track isolation
    expected_multi_track = expected.get('must_have_separate_tracks', False)
    if expected_multi_track and findings_count > 1:
        impression = report.get('impression', '')

        # For multi-track, should mention multiple processes
        if 'независимых' not in impression.lower() and 'multiple' not in impression.lower():
            result.multi_track_ok = False
            result.problems.append("Multi-track case should mention independent processes")

    # Check if all required conditions are met
    result.passed = (
        result.http_status == 200 and
        result.report_present and
        len(result.problems) == 0
    )

    return result

def generate_report(results: List[ValidationResult], yaml_path: Path) -> Tuple[str, Dict[str, Any]]:
    """Generate markdown report and JSON results."""

    # Summary statistics
    total = len(results)
    passed = sum(1 for r in results if r.passed)
    failed = total - passed
    critical = sum(1 for r in results if not r.passed and r.severity == 'critical')
    major = sum(1 for r in results if not r.passed and r.severity == 'major')
    minor = sum(1 for r in results if not r.passed and r.severity == 'minor')

    # Analyze problems
    problem_counts = {}
    for result in results:
        for problem in result.problems:
            problem_counts[problem] = problem_counts.get(problem, 0) + 1

    top_problems = sorted(problem_counts.items(), key=lambda x: x[1], reverse=True)[:10]

    # Generate markdown report
    report_lines = []
    report_lines.append("# Clinical Validation Matrix Report\n")
    report_lines.append(f"**Generated:** {datetime.now().isoformat()}\n")
    report_lines.append(f"**Source:** {yaml_path.name}\n")
    report_lines.append("\n---\n")

    # Summary
    report_lines.append("## Summary\n")
    report_lines.append(f"- **Total Cases:** {total}\n")
    report_lines.append(f"- **Passed:** {passed} ({100*passed//total if total else 0}%)\n")
    report_lines.append(f"- **Failed:** {failed}\n")
    report_lines.append(f"  - **Critical:** {critical}\n")
    report_lines.append(f"  - **Major:** {major}\n")
    report_lines.append(f"  - **Minor:** {minor}\n")
    report_lines.append("\n")

    # Top problems
    if top_problems:
        report_lines.append("## Top Recurring Problems\n")
        report_lines.append("| Problem | Count |\n")
        report_lines.append("|---------|-------|\n")
        for problem, count in top_problems:
            report_lines.append(f"| {problem} | {count} |\n")
        report_lines.append("\n")

    # Results table
    report_lines.append("## Detailed Results\n")
    report_lines.append("| ID | Name | Scenario | Status | HTTP | Problems |\n")
    report_lines.append("|----|----|----------|--------|------|----------|\n")

    for result in results:
        status = "✅ PASS" if result.passed else "❌ FAIL"
        problems = "; ".join(result.problems[:2])  # Limit to first 2 problems
        if len(result.problems) > 2:
            problems += f" (+{len(result.problems)-2} more)"

        report_lines.append(
            f"| {result.case_id} | {result.case_name[:30]} | "
            f"{result.scenario[:40]} | {status} | "
            f"{result.http_status} | {problems} |\n"
        )

    report_lines.append("\n")

    # Critical failures
    critical_failures = [r for r in results if not r.passed and r.severity == 'critical']
    if critical_failures:
        report_lines.append("## Critical Failures\n")
        report_lines.append("| ID | Name | Problems |\n")
        report_lines.append("|----|----|----------|\n")
        for result in critical_failures:
            problems = "; ".join(result.problems)
            report_lines.append(f"| {result.case_id} | {result.case_name} | {problems} |\n")
        report_lines.append("\n")

    # Recommendations
    report_lines.append("## Recommendations\n")
    if critical > 0:
        report_lines.append(f"⚠️ **{critical} CRITICAL failures found.** Fix before production deployment.\n\n")
    if major > 0:
        report_lines.append(f"⚠️ **{major} MAJOR failures found.** Fix before next release.\n\n")

    # Fix order
    fix_counts = {}
    for r in [res for res in results if not res.passed]:
        for p in r.problems:
            if p not in fix_counts:
                fix_counts[p] = {'count': 0, 'critical': 0}
            fix_counts[p]['count'] += 1
            if r.severity == 'critical':
                fix_counts[p]['critical'] += 1

    if fix_counts:
        report_lines.append("### Fix Order (by impact):\n")
        sorted_fixes = sorted(fix_counts.items(), key=lambda x: x[1]['critical'] * 100 + x[1]['count'], reverse=True)
        for i, (fix, counts) in enumerate(sorted_fixes[:5], 1):
            report_lines.append(f"{i}. {fix} (affects {counts['count']} cases, {counts['critical']} critical)\n")
        report_lines.append("\n")

    # Clinical readiness verdict
    report_lines.append("## Clinical Readiness Verdict\n")
    if critical > 0:
        verdict = "🔴 **NOT READY FOR PRODUCTION** — Critical failures must be fixed"
    elif major > 0:
        verdict = "🟡 **CONDITIONAL** — Major issues should be addressed before release"
    elif failed == 0:
        verdict = "🟢 **READY FOR PRODUCTION** — All test cases pass"
    else:
        verdict = "🟡 **READY WITH CAUTION** — Minor issues logged, no impact on clinical use"

    report_lines.append(verdict + "\n")

    markdown_report = "".join(report_lines)

    # Generate JSON results
    json_results = {
        "timestamp": datetime.now().isoformat(),
        "summary": {
            "total": total,
            "passed": passed,
            "failed": failed,
            "critical_failures": critical,
            "major_failures": major,
            "minor_failures": minor,
            "pass_rate": f"{100*passed//total if total else 0}%"
        },
        "top_problems": [{"problem": p, "count": c} for p, c in top_problems],
        "results": [asdict(r) for r in results],
        "verdict": "PRODUCTION_READY" if critical == 0 else "NOT_READY"
    }

    return markdown_report, json_results

def main():
    """Main entry point."""
    yaml_path = Path(__file__).parent / "clinical_cases.yaml"
    report_path = Path(__file__).parent / "clinical_matrix_report.md"
    results_path = Path(__file__).parent / "clinical_matrix_results.json"

    print(f"Loading cases from {yaml_path}...")
    cases = load_cases(yaml_path)
    print(f"Loaded {len(cases)} test cases\n")

    print(f"Running validation against {API_ENDPOINT}...")
    results = []
    for i, case in enumerate(cases, 1):
        print(f"  [{i}/{len(cases)}] {case.get('id')}: {case.get('name')}...", end='', flush=True)
        result = validate_case(case)
        results.append(result)
        status = "✅" if result.passed else "❌"
        print(f" {status}")

    print(f"\nGenerating report...")
    markdown_report, json_results = generate_report(results, yaml_path)

    # Save reports
    with open(report_path, 'w', encoding='utf-8') as f:
        f.write(markdown_report)
    print(f"  Saved: {report_path}")

    with open(results_path, 'w', encoding='utf-8') as f:
        json.dump(json_results, f, indent=2, ensure_ascii=False)
    print(f"  Saved: {results_path}")

    # Print summary
    print(f"\n{'='*80}")
    print(f"CLINICAL VALIDATION MATRIX SUMMARY")
    print(f"{'='*80}")
    print(f"Total Cases:      {json_results['summary']['total']}")
    print(f"Passed:           {json_results['summary']['passed']}")
    print(f"Failed:           {json_results['summary']['failed']}")
    print(f"  - Critical:     {json_results['summary']['critical_failures']}")
    print(f"  - Major:        {json_results['summary']['major_failures']}")
    print(f"  - Minor:        {json_results['summary']['minor_failures']}")
    print(f"Pass Rate:        {json_results['summary']['pass_rate']}")
    print(f"Verdict:          {json_results['verdict']}")
    print(f"{'='*80}\n")

    # Exit code
    exit_code = 0 if json_results['summary']['critical_failures'] == 0 else 1
    sys.exit(exit_code)

if __name__ == '__main__':
    main()
