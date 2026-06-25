"""RadiologyProfessorAgent - Combines all evaluator results into final verdict.

Synthesizes:
- NextQuestionAgent
- AnswerOptionAgent
- TrackIsolationAgent
- ReportLanguageAgent
- DiagnosisAgent

Produces final clinical verdict.
"""

from typing import Dict, List, Any


class RadiologyProfessorAgent:
    """Synthesizes all agent evaluations into final clinical verdict."""

    def __init__(self):
        """Initialize agent."""
        pass

    def evaluate(self, evaluations: Dict[str, Dict[str, Any]]) -> Dict[str, Any]:
        """Synthesize all agent evaluations.

        Args:
            evaluations: Dict mapping agent name to evaluation result

        Returns:
            Final verdict with overall pass/fail and summary
        """
        # Collect all results
        verdicts = {}
        all_issues = []
        severity_levels = []

        for agent_name, result in evaluations.items():
            verdict = result.get('verdict', 'UNKNOWN')
            verdicts[agent_name] = verdict

            if not result.get('pass', False):
                severity = result.get('severity', 'minor')
                severity_levels.append(severity)
                all_issues.extend(result.get('issues', []))

        # Determine overall verdict based on severities
        overall_verdict = self._determine_overall_verdict(severity_levels)

        return {
            'agent': 'RadiologyProfessorAgent',
            'overall_verdict': overall_verdict,
            'agent_verdicts': verdicts,
            'all_issues': all_issues,
            'total_issues': len(all_issues),
            'pass': overall_verdict == 'PASS',
            'summary': self._generate_summary(overall_verdict, all_issues)
        }

    def _determine_overall_verdict(self, severity_levels: List[str]) -> str:
        """Determine overall verdict based on individual severities.

        Args:
            severity_levels: List of severity strings from failing agents

        Returns:
            Overall verdict
        """
        if not severity_levels:
            return 'PASS'

        # If any critical failure, overall is FAIL_CRITICAL
        if 'critical' in severity_levels:
            return 'FAIL_CRITICAL'

        # If any major failure, overall is FAIL_MAJOR
        if 'major' in severity_levels:
            return 'FAIL_MAJOR'

        # Otherwise minor failures
        return 'FAIL_MINOR'

    def _generate_summary(self, verdict: str, issues: List[str]) -> str:
        """Generate human-readable summary.

        Args:
            verdict: Overall verdict
            issues: List of all issues

        Returns:
            Summary string
        """
        if verdict == 'PASS':
            return "All checks passed. Workflow clinically appropriate."

        issue_count = len(issues)
        critical_count = sum(1 for issue in issues if 'critical' in issue.lower())
        major_count = sum(1 for issue in issues if 'major' in issue.lower())

        summary = f"{verdict}: {issue_count} issues found"
        if critical_count > 0:
            summary += f" ({critical_count} critical, {major_count} major)"

        return summary
