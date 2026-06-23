"""Clinical Validation Runner.

Executes validation test cases through the diagnostic workflow engine.
"""

import json
from pathlib import Path
from typing import List, Dict, Any
import sys

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.core.workflow_engine import WorkflowEngine


class ValidationCase:
    """Single validation test case."""

    def __init__(self, case_data: Dict[str, Any]):
        """Initialize from case data."""
        self.case_id = case_data.get('case_id')
        self.name = case_data.get('name')
        self.description = case_data.get('description')
        self.findings = set(case_data.get('findings', []))
        self.expected_primary = case_data.get('expected_primary')
        self.expected_syndrome = case_data.get('expected_syndrome')
        self.expected_alternative = case_data.get('expected_alternative')

        self.actual_primary = None
        self.actual_syndromes = []
        self.workflow_result = None

    def run(self, workflow_engine: WorkflowEngine) -> None:
        """Execute workflow for this case."""
        self.workflow_result = workflow_engine.execute_workflow(self.findings)
        self.actual_syndromes = self.workflow_result.get('syndromes', [])
        differential = self.workflow_result.get('differential', {})
        self.actual_primary = differential.get('primary_candidate')

    def syndrome_matches(self) -> bool:
        """Check if expected syndrome matches actual."""
        return self.expected_syndrome in self.actual_syndromes

    def primary_matches(self) -> bool:
        """Check if expected primary diagnosis matches actual."""
        return self.actual_primary == self.expected_primary

    def alternative_present(self) -> bool:
        """Check if expected alternative is suggested."""
        if not self.expected_alternative:
            return True

        differential = self.workflow_result.get('differential', {})
        alternatives = differential.get('alternative_candidates', [])
        return self.expected_alternative in alternatives

    def get_result(self) -> Dict[str, Any]:
        """Get validation result for this case."""
        return {
            'case_id': self.case_id,
            'name': self.name,
            'description': self.description,
            'findings_count': len(self.findings),
            'expected_syndrome': self.expected_syndrome,
            'actual_syndromes': self.actual_syndromes,
            'syndrome_match': self.syndrome_matches(),
            'expected_primary': self.expected_primary,
            'actual_primary': self.actual_primary,
            'primary_match': self.primary_matches(),
            'expected_alternative': self.expected_alternative,
            'alternative_present': self.alternative_present(),
            'all_match': self.syndrome_matches() and self.primary_matches()
        }


class ValidationRunner:
    """Runs validation test suite."""

    def __init__(self, cases_dir: str = None):
        """Initialize validation runner.

        Args:
            cases_dir: Path to directory containing case JSON files
        """
        if cases_dir is None:
            cases_dir = Path(__file__).parent / "cases"

        self.cases_dir = Path(cases_dir)
        self.workflow_engine = WorkflowEngine()
        self.cases: List[ValidationCase] = []
        self.results = []

    def load_cases(self) -> None:
        """Load all test cases from JSON files."""
        for json_file in self.cases_dir.glob("*.json"):
            try:
                with open(json_file, 'r', encoding='utf-8') as f:
                    cases_data = json.load(f)
                    for case_data in cases_data:
                        self.cases.append(ValidationCase(case_data))
            except Exception as e:
                print(f"Error loading {json_file}: {e}")

    def run_all(self) -> None:
        """Run all validation cases."""
        print(f"Running {len(self.cases)} validation cases...")
        print("=" * 80)

        for i, case in enumerate(self.cases, 1):
            try:
                case.run(self.workflow_engine)
                result = case.get_result()
                self.results.append(result)

                # Print progress
                status = "✓" if result['all_match'] else "✗"
                print(f"{status} [{i}/{len(self.cases)}] {case.case_id}: {case.name}")

            except Exception as e:
                print(f"✗ [{i}/{len(self.cases)}] {case.case_id}: ERROR - {str(e)}")
                self.results.append({
                    'case_id': case.case_id,
                    'error': str(e)
                })

        print("=" * 80)

    def get_statistics(self) -> Dict[str, Any]:
        """Calculate validation statistics."""
        total_cases = len(self.results)

        if total_cases == 0:
            return {}

        # Filter out error cases
        valid_results = [r for r in self.results if 'error' not in r]
        valid_count = len(valid_results)

        if valid_count == 0:
            return {'total_cases': total_cases, 'error_cases': total_cases}

        # Calculate accuracies
        syndrome_matches = sum(1 for r in valid_results if r.get('syndrome_match', False))
        primary_matches = sum(1 for r in valid_results if r.get('primary_match', False))
        alternative_matches = sum(1 for r in valid_results if r.get('alternative_present', False))
        all_matches = sum(1 for r in valid_results if r.get('all_match', False))

        return {
            'total_cases': total_cases,
            'error_cases': total_cases - valid_count,
            'valid_cases': valid_count,
            'syndrome_accuracy': f"{(syndrome_matches / valid_count * 100):.1f}%" if valid_count > 0 else "0%",
            'syndrome_matches': f"{syndrome_matches}/{valid_count}",
            'primary_accuracy': f"{(primary_matches / valid_count * 100):.1f}%" if valid_count > 0 else "0%",
            'primary_matches': f"{primary_matches}/{valid_count}",
            'alternative_accuracy': f"{(alternative_matches / valid_count * 100):.1f}%" if valid_count > 0 else "0%",
            'alternative_matches': f"{alternative_matches}/{valid_count}",
            'overall_accuracy': f"{(all_matches / valid_count * 100):.1f}%" if valid_count > 0 else "0%",
            'overall_matches': f"{all_matches}/{valid_count}"
        }

    def get_summary_by_category(self) -> Dict[str, Dict[str, Any]]:
        """Get statistics by diagnosis category."""
        categories = {
            'UIP': [r for r in self.results if 'UIP' in r.get('case_id', '')],
            'HP': [r for r in self.results if 'HP' in r.get('case_id', '')],
            'NSIP': [r for r in self.results if 'NSIP' in r.get('case_id', '')]
        }

        summary = {}
        for category, results in categories.items():
            if not results:
                continue

            valid_results = [r for r in results if 'error' not in r]
            if not valid_results:
                summary[category] = {
                    'total': len(results),
                    'error_cases': len(results)
                }
                continue

            syndrome_matches = sum(1 for r in valid_results if r.get('syndrome_match', False))
            primary_matches = sum(1 for r in valid_results if r.get('primary_match', False))
            all_matches = sum(1 for r in valid_results if r.get('all_match', False))

            summary[category] = {
                'total': len(results),
                'valid': len(valid_results),
                'errors': len(results) - len(valid_results),
                'syndrome_accuracy': f"{(syndrome_matches / len(valid_results) * 100):.1f}%",
                'primary_accuracy': f"{(primary_matches / len(valid_results) * 100):.1f}%",
                'overall_accuracy': f"{(all_matches / len(valid_results) * 100):.1f}%"
            }

        return summary

    def print_report(self) -> None:
        """Print validation report."""
        from clinical_validation.validation_report import print_validation_report
        print_validation_report(
            self.results,
            self.get_statistics(),
            self.get_summary_by_category()
        )

    def save_report(self, filepath: str = None) -> None:
        """Save validation report to file."""
        if filepath is None:
            filepath = Path(__file__).parent / "validation_results.json"

        report = {
            'cases': self.results,
            'statistics': self.get_statistics(),
            'summary_by_category': self.get_summary_by_category()
        }

        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(report, f, indent=2, ensure_ascii=False)

        print(f"\nReport saved to: {filepath}")


def main():
    """Run validation suite."""
    runner = ValidationRunner()
    runner.load_cases()
    print(f"Loaded {len(runner.cases)} test cases\n")

    runner.run_all()
    print()

    runner.print_report()
    runner.save_report()


if __name__ == "__main__":
    main()
