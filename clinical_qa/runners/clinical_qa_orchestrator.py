"""Clinical QA Orchestrator - Coordinates all agents and generates reports.

Runs deterministic QA evaluation on Playwright snapshots.
"""

import json
import yaml
from pathlib import Path
from typing import Dict, List, Any
from datetime import datetime

from ..agents.next_question_agent import NextQuestionAgent
from ..agents.answer_option_agent import AnswerOptionAgent
from ..agents.track_isolation_agent import TrackIsolationAgent
from ..agents.report_language_agent import ReportLanguageAgent
from ..agents.diagnosis_agent import DiagnosisAgent
from ..agents.radiology_professor_agent import RadiologyProfessorAgent


class ClinicalQAOrchestrator:
    """Orchestrates clinical QA evaluation across all agents."""

    def __init__(self, snapshots_dir: str, cases_file: str, output_dir: str):
        """Initialize orchestrator.

        Args:
            snapshots_dir: Directory containing Playwright snapshots
            cases_file: YAML file with test cases
            output_dir: Directory for output reports
        """
        self.snapshots_dir = Path(snapshots_dir)
        self.cases_file = Path(cases_file)
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

        # Initialize agents
        self.next_question_agent = NextQuestionAgent()
        self.answer_option_agent = AnswerOptionAgent()
        self.track_isolation_agent = TrackIsolationAgent()
        self.report_language_agent = ReportLanguageAgent()
        self.diagnosis_agent = DiagnosisAgent()
        self.professor_agent = RadiologyProfessorAgent()

        # Load cases
        self.cases = self._load_cases()

    def _load_cases(self) -> Dict[str, Any]:
        """Load test cases from YAML."""
        with open(self.cases_file, 'r', encoding='utf-8') as f:
            data = yaml.safe_load(f)
        return {case['id']: case for case in data.get('cases', [])}

    def run_qa_evaluation(self) -> Dict[str, Any]:
        """Run QA evaluation on all snapshots.

        Returns:
            Summary results dict
        """
        results = {
            'timestamp': datetime.now().isoformat(),
            'total_cases': len(self.cases),
            'cases': {},
            'summary': {
                'passed': 0,
                'failed': 0,
                'critical': 0,
                'major': 0,
                'minor': 0,
            },
            'recurring_issues': {},
        }

        for case_id, case_def in self.cases.items():
            case_result = self._evaluate_case(case_id, case_def)
            results['cases'][case_id] = case_result

            # Update summary
            if case_result['passed']:
                results['summary']['passed'] += 1
            else:
                results['summary']['failed'] += 1
                verdict = case_result['overall_verdict']
                if 'CRITICAL' in verdict:
                    results['summary']['critical'] += 1
                elif 'MAJOR' in verdict:
                    results['summary']['major'] += 1
                else:
                    results['summary']['minor'] += 1

            # Track recurring issues
            for issue in case_result.get('all_issues', []):
                issue_key = issue.split(':')[0].strip()
                results['recurring_issues'][issue_key] = \
                    results['recurring_issues'].get(issue_key, 0) + 1

        return results

    def _evaluate_case(self, case_id: str, case_def: Dict[str, Any]) -> Dict[str, Any]:
        """Evaluate single case using all agents.

        Args:
            case_id: Case ID
            case_def: Case definition

        Returns:
            Evaluation result for this case
        """
        # Load snapshot(s) for this case
        snapshots = self._load_case_snapshots(case_id)

        if not snapshots:
            return {
                'case_id': case_id,
                'passed': False,
                'overall_verdict': 'FAIL_CRITICAL',
                'all_issues': ['No snapshots found for case'],
                'notes': 'Playwright runner did not generate snapshots'
            }

        # Evaluate each snapshot (usually just one final snapshot)
        all_issues = []
        all_verdicts = {}

        for snapshot in snapshots:
            # Run all agents
            evaluations = {
                'NextQuestionAgent': self.next_question_agent.evaluate(snapshot),
                'AnswerOptionAgent': self.answer_option_agent.evaluate(snapshot),
                'TrackIsolationAgent': self.track_isolation_agent.evaluate(snapshot),
                'ReportLanguageAgent': self.report_language_agent.evaluate(snapshot),
                'DiagnosisAgent': self.diagnosis_agent.evaluate(snapshot, case_def),
            }

            # Get overall verdict from professor
            professor_result = self.professor_agent.evaluate(evaluations)

            all_verdicts = evaluations
            all_issues.extend(professor_result.get('all_issues', []))

        # Create case result
        return {
            'case_id': case_id,
            'case_name': case_def.get('name', ''),
            'agent_verdicts': all_verdicts,
            'all_issues': all_issues,
            'total_issues': len(all_issues),
            'passed': len(all_issues) == 0,
            'overall_verdict': 'PASS' if len(all_issues) == 0 else 'FAIL_MAJOR',
        }

    def _load_case_snapshots(self, case_id: str) -> List[Dict[str, Any]]:
        """Load snapshot files for a case.

        Args:
            case_id: Case ID

        Returns:
            List of snapshot dicts
        """
        snapshots = []
        pattern = f"{case_id}_step_*.json"

        for snapshot_file in self.snapshots_dir.glob(pattern):
            try:
                with open(snapshot_file, 'r', encoding='utf-8') as f:
                    snapshot = json.load(f)
                    snapshots.append(snapshot)
            except Exception as e:
                print(f"Error loading {snapshot_file}: {e}")

        return snapshots

    def generate_reports(self, results: Dict[str, Any]) -> None:
        """Generate markdown and JSON reports.

        Args:
            results: QA evaluation results
        """
        # Generate markdown report
        markdown_report = self._generate_markdown_report(results)
        markdown_path = self.output_dir / 'ground_glass_qa_report.md'
        with open(markdown_path, 'w', encoding='utf-8') as f:
            f.write(markdown_report)
        print(f"Saved: {markdown_path}")

        # Generate JSON results
        json_path = self.output_dir / 'ground_glass_qa_results.json'
        with open(json_path, 'w', encoding='utf-8') as f:
            json.dump(results, f, indent=2, ensure_ascii=False)
        print(f"Saved: {json_path}")

        # Generate defect table (CSV)
        csv_report = self._generate_defect_table(results)
        csv_path = self.output_dir / 'ground_glass_defect_table.csv'
        with open(csv_path, 'w', encoding='utf-8') as f:
            f.write(csv_report)
        print(f"Saved: {csv_path}")

    def _generate_markdown_report(self, results: Dict[str, Any]) -> str:
        """Generate markdown report."""
        summary = results['summary']
        total = results['total_cases']

        report = f"""# Ground Glass QA Report

**Generated:** {results['timestamp']}

## Summary

- **Total Cases:** {total}
- **Passed:** {summary['passed']} ({100*summary['passed']//total}%)
- **Failed:** {summary['failed']} ({100*summary['failed']//total}%)
  - Critical: {summary['critical']}
  - Major: {summary['major']}
  - Minor: {summary['minor']}

## Top Recurring Issues

"""
        # Top 10 issues
        sorted_issues = sorted(
            results['recurring_issues'].items(),
            key=lambda x: x[1],
            reverse=True
        )[:10]

        for issue, count in sorted_issues:
            report += f"- {issue}: {count} cases\n"

        report += "\n## Case Results\n\n"

        # List all cases
        passed_cases = []
        failed_cases = []

        for case_id, case_result in results['cases'].items():
            if case_result['passed']:
                passed_cases.append(case_id)
            else:
                failed_cases.append((case_id, case_result))

        if failed_cases:
            report += "### Failed Cases\n\n"
            for case_id, result in failed_cases:
                report += f"- **{case_id}** ({result['overall_verdict']})\n"
                for issue in result.get('all_issues', [])[:3]:
                    report += f"  - {issue}\n"

        report += f"\n### Passed Cases ({len(passed_cases)})\n\n"
        for case_id in passed_cases[:10]:
            report += f"- {case_id}\n"

        return report

    def _generate_defect_table(self, results: Dict[str, Any]) -> str:
        """Generate CSV defect table."""
        rows = [
            'Case ID,Case Name,Verdict,Issues,Severity,Suggested Fix'
        ]

        for case_id, case_result in results['cases'].items():
            if not case_result['passed']:
                case_name = case_result.get('case_name', '')
                verdict = case_result['overall_verdict']
                issues = '; '.join(case_result.get('all_issues', [])[:2])
                severity = 'CRITICAL' if 'CRITICAL' in verdict else 'MAJOR' if 'MAJOR' in verdict else 'MINOR'

                rows.append(f'"{case_id}","{case_name}","{verdict}","{issues}","{severity}","See issues"')

        return '\n'.join(rows)
