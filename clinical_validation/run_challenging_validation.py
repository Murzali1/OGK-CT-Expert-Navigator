"""Challenging Validation Suite Runner.

Executes advanced validation cases to identify system weaknesses.
"""

import json
from pathlib import Path
from typing import List, Dict, Any
from collections import defaultdict
import sys

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.core.workflow_engine import WorkflowEngine


class ChallengingValidationCase:
    """Challenging validation test case with difficulty levels."""

    def __init__(self, case_data: Dict[str, Any]):
        """Initialize from case data."""
        self.case_id = case_data.get('case_id')
        self.findings = set(case_data.get('findings', []))
        self.expected_primary = case_data.get('expected_primary')
        self.expected_alternatives = case_data.get('expected_alternatives', [])
        self.expected_syndrome = case_data.get('expected_syndrome')
        self.difficulty = case_data.get('difficulty', 'moderate')
        self.rationale = case_data.get('rationale', '')
        self.category = self._extract_category()

        self.actual_primary = None
        self.actual_syndromes = []
        self.actual_alternatives = []
        self.workflow_result = None

    def _extract_category(self) -> str:
        """Extract disease category from case_id."""
        if self.case_id.startswith('UIP'):
            return 'UIP'
        elif self.case_id.startswith('HP'):
            return 'HP'
        elif self.case_id.startswith('NSIP'):
            return 'NSIP'
        elif self.case_id.startswith('OP'):
            return 'Organizing Pneumonia'
        elif self.case_id.startswith('INF'):
            return 'Infection'
        return 'Unknown'

    def run(self, workflow_engine: WorkflowEngine) -> None:
        """Execute workflow for this case."""
        self.workflow_result = workflow_engine.execute_workflow(self.findings)
        self.actual_syndromes = self.workflow_result.get('syndromes', [])
        differential = self.workflow_result.get('differential', {})
        self.actual_primary = differential.get('primary_candidate')
        self.actual_alternatives = differential.get('alternative_candidates', [])

    def primary_matches(self) -> bool:
        """Check if primary diagnosis matches (handles None/null cases)."""
        if self.expected_primary is None:
            # For cases where we expect null (not a classic disease)
            return self.actual_primary is None
        return self.actual_primary == self.expected_primary

    def syndrome_matches(self) -> bool:
        """Check if expected syndrome is detected."""
        if self.expected_syndrome is None:
            return True  # Don't require syndrome for non-classic diseases
        return self.expected_syndrome in self.actual_syndromes

    def alternatives_match(self) -> bool:
        """Check if expected alternatives are suggested."""
        if not self.expected_alternatives:
            return True  # No alternatives expected
        return any(alt in self.actual_alternatives for alt in self.expected_alternatives)

    def clinically_acceptable_match(self) -> bool:
        """Check if result is clinically acceptable (at least primary or alternatives correct).

        Useful for real-world clinical decision support where:
        - Primary diagnosis correct = high quality
        - At least one alternative correct = moderate quality
        - Either of above = clinically useful
        """
        primary_ok = self.primary_matches()
        syndrome_ok = self.syndrome_matches()
        alternatives_ok = self.alternatives_match()

        # Clinically acceptable if:
        # 1. Primary is correct (regardless of others), OR
        # 2. Primary is null (expected) and at least syndrome or alternative is correct
        if primary_ok:
            if self.expected_primary is None:
                return syndrome_ok or alternatives_ok
            return True
        return False

    def get_result(self) -> Dict[str, Any]:
        """Get validation result for this case."""
        return {
            'case_id': self.case_id,
            'category': self.category,
            'difficulty': self.difficulty,
            'rationale': self.rationale,
            'findings_count': len(self.findings),
            'expected_primary': self.expected_primary,
            'actual_primary': self.actual_primary,
            'primary_match': self.primary_matches(),
            'expected_syndrome': self.expected_syndrome,
            'actual_syndromes': self.actual_syndromes,
            'syndrome_match': self.syndrome_matches(),
            'expected_alternatives': self.expected_alternatives,
            'actual_alternatives': self.actual_alternatives,
            'alternatives_match': self.alternatives_match(),
            'clinically_acceptable_match': self.clinically_acceptable_match(),
            'strict_all_match': self.primary_matches() and self.syndrome_matches() and self.alternatives_match()
        }


class ChallengingValidationRunner:
    """Runs challenging validation test suite."""

    def __init__(self, cases_dir: str = None):
        """Initialize challenging validation runner."""
        if cases_dir is None:
            cases_dir = Path(__file__).parent / "challenging_cases"

        self.cases_dir = Path(cases_dir)
        self.workflow_engine = WorkflowEngine()
        self.cases: List[ChallengingValidationCase] = []
        self.results = []

    def load_cases(self) -> None:
        """Load all challenging test cases from JSON files."""
        for json_file in self.cases_dir.glob("*.json"):
            try:
                with open(json_file, 'r', encoding='utf-8') as f:
                    cases_data = json.load(f)
                    for case_data in cases_data:
                        self.cases.append(ChallengingValidationCase(case_data))
            except Exception as e:
                print(f"Error loading {json_file}: {e}")

    def run_all(self) -> None:
        """Run all challenging validation cases."""
        print(f"Running {len(self.cases)} challenging validation cases...")
        print("=" * 80)

        for i, case in enumerate(self.cases, 1):
            try:
                case.run(self.workflow_engine)
                result = case.get_result()
                self.results.append(result)

                # Print progress
                status = "✓" if result['all_match'] else "✗"
                print(f"{status} [{i:2d}/{len(self.cases)}] {case.case_id} ({case.difficulty})")

            except Exception as e:
                print(f"✗ [{i:2d}/{len(self.cases)}] {case.case_id}: ERROR - {str(e)}")
                self.results.append({
                    'case_id': case.case_id,
                    'error': str(e)
                })

        print("=" * 80)

    def get_statistics(self) -> Dict[str, Any]:
        """Calculate validation statistics."""
        valid_results = [r for r in self.results if 'error' not in r]

        if not valid_results:
            return {'error': 'No valid results'}

        total = len(self.results)
        errors = total - len(valid_results)

        # Overall metrics
        primary_matches = sum(1 for r in valid_results if r.get('primary_match', False))
        syndrome_matches = sum(1 for r in valid_results if r.get('syndrome_match', False))
        alternative_matches = sum(1 for r in valid_results if r.get('alternatives_match', False))
        clinically_acceptable = sum(1 for r in valid_results if r.get('clinically_acceptable_match', False))
        strict_all = sum(1 for r in valid_results if r.get('strict_all_match', False))

        return {
            'total_cases': total,
            'error_cases': errors,
            'valid_cases': len(valid_results),
            'primary_accuracy': f"{(primary_matches / len(valid_results) * 100):.1f}%",
            'primary_matches': f"{primary_matches}/{len(valid_results)}",
            'syndrome_accuracy': f"{(syndrome_matches / len(valid_results) * 100):.1f}%",
            'syndrome_matches': f"{syndrome_matches}/{len(valid_results)}",
            'alternative_accuracy': f"{(alternative_matches / len(valid_results) * 100):.1f}%",
            'alternative_matches': f"{alternative_matches}/{len(valid_results)}",
            'clinically_acceptable_accuracy': f"{(clinically_acceptable / len(valid_results) * 100):.1f}%",
            'clinically_acceptable_matches': f"{clinically_acceptable}/{len(valid_results)}",
            'strict_all_match_accuracy': f"{(strict_all / len(valid_results) * 100):.1f}%",
            'strict_all_matches': f"{strict_all}/{len(valid_results)}"
        }

    def get_statistics_by_category(self) -> Dict[str, Dict[str, Any]]:
        """Get statistics by disease category."""
        categories = defaultdict(list)
        for result in self.results:
            if 'error' not in result:
                cat = result.get('category', 'Unknown')
                categories[cat].append(result)

        stats = {}
        for category in ['UIP', 'HP', 'NSIP', 'Organizing Pneumonia', 'Infection']:
            results = categories[category]
            if not results:
                continue

            primary_matches = sum(1 for r in results if r.get('primary_match', False))
            syndrome_matches = sum(1 for r in results if r.get('syndrome_match', False))
            alternative_matches = sum(1 for r in results if r.get('alternatives_match', False))
            clinically_acceptable = sum(1 for r in results if r.get('clinically_acceptable_match', False))
            strict_all = sum(1 for r in results if r.get('strict_all_match', False))

            stats[category] = {
                'total': len(results),
                'primary_accuracy': f"{(primary_matches / len(results) * 100):.1f}%",
                'primary_matches': f"{primary_matches}/{len(results)}",
                'syndrome_accuracy': f"{(syndrome_matches / len(results) * 100):.1f}%",
                'syndrome_matches': f"{syndrome_matches}/{len(results)}",
                'alternative_accuracy': f"{(alternative_matches / len(results) * 100):.1f}%",
                'alternative_matches': f"{alternative_matches}/{len(results)}",
                'clinically_acceptable_accuracy': f"{(clinically_acceptable / len(results) * 100):.1f}%",
                'clinically_acceptable_matches': f"{clinically_acceptable}/{len(results)}",
                'strict_all_match_accuracy': f"{(strict_all / len(results) * 100):.1f}%",
                'strict_all_matches': f"{strict_all}/{len(results)}"
            }

        return stats

    def get_statistics_by_difficulty(self) -> Dict[str, Dict[str, Any]]:
        """Get statistics by difficulty level."""
        difficulties = defaultdict(list)
        for result in self.results:
            if 'error' not in result:
                diff = result.get('difficulty', 'unknown')
                difficulties[diff].append(result)

        stats = {}
        for difficulty in ['easy', 'moderate', 'hard', 'expert']:
            results = difficulties[difficulty]
            if not results:
                continue

            all_matches = sum(1 for r in results if r.get('all_match', False))

            stats[difficulty] = {
                'total': len(results),
                'accuracy': f"{(all_matches / len(results) * 100):.1f}%",
                'matches': f"{all_matches}/{len(results)}"
            }

        return stats

    def get_top_misclassified(self, n: int = 10) -> List[Dict[str, Any]]:
        """Get top misclassified cases with details."""
        misclassified = [r for r in self.results if 'error' not in r and not r.get('all_match', False)]

        # Sort by number of mismatches
        for case in misclassified:
            mismatches = 0
            if not case.get('primary_match'): mismatches += 1
            if not case.get('syndrome_match'): mismatches += 1
            if not case.get('alternatives_match'): mismatches += 1
            case['mismatches'] = mismatches

        misclassified.sort(key=lambda x: -x['mismatches'])
        return misclassified[:n]

    def print_report(self) -> None:
        """Print comprehensive validation report."""
        print_challenging_report(
            self.results,
            self.get_statistics(),
            self.get_statistics_by_category(),
            self.get_statistics_by_difficulty(),
            self.get_top_misclassified(10)
        )

    def save_report(self, filepath: str = None) -> None:
        """Save validation report to file."""
        if filepath is None:
            filepath = Path(__file__).parent / "validation_v2_results.json"

        report = {
            'cases': self.results,
            'statistics': self.get_statistics(),
            'statistics_by_category': self.get_statistics_by_category(),
            'statistics_by_difficulty': self.get_statistics_by_difficulty(),
            'top_misclassified': self.get_top_misclassified(15)
        }

        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(report, f, indent=2, ensure_ascii=False)

        print(f"\nReport saved to: {filepath}")


def print_challenging_report(
    results: List[Dict[str, Any]],
    statistics: Dict[str, Any],
    stats_by_category: Dict[str, Dict[str, Any]],
    stats_by_difficulty: Dict[str, Dict[str, Any]],
    top_misclassified: List[Dict[str, Any]]
) -> None:
    """Print challenging validation report."""
    print("\n" + "=" * 80)
    print("  CHALLENGING VALIDATION REPORT V2")
    print("=" * 80 + "\n")

    # Overall Statistics
    print("OVERALL STATISTICS:")
    print("-" * 40)
    total = statistics.get('total_cases', 0)
    errors = statistics.get('error_cases', 0)
    print(f"Total Cases:           {total}")
    if errors > 0:
        print(f"Error Cases:           {errors}")
    print(f"Valid Cases:           {statistics.get('valid_cases', 0)}\n")
    print(f"Primary Accuracy:           {statistics.get('primary_accuracy', 'N/A'):8} ({statistics.get('primary_matches', 'N/A')})")
    print(f"Syndrome Accuracy:          {statistics.get('syndrome_accuracy', 'N/A'):8} ({statistics.get('syndrome_matches', 'N/A')})")
    print(f"Alternative Accuracy:       {statistics.get('alternative_accuracy', 'N/A'):8} ({statistics.get('alternative_matches', 'N/A')})")
    print(f"\nClinically Acceptable:      {statistics.get('clinically_acceptable_accuracy', 'N/A'):8} ({statistics.get('clinically_acceptable_matches', 'N/A')})")
    print(f"Strict All Match (old):     {statistics.get('strict_all_match_accuracy', 'N/A'):8} ({statistics.get('strict_all_matches', 'N/A')})\n")

    # By Category
    print("ACCURACY BY DISEASE CATEGORY:")
    print("-" * 40)
    for category in ['UIP', 'HP', 'NSIP', 'Organizing Pneumonia', 'Infection']:
        if category not in stats_by_category:
            continue
        cat_stats = stats_by_category[category]
        print(f"\n{category}:")
        print(f"  Overall:   {cat_stats.get('overall_accuracy', 'N/A')} ({cat_stats.get('overall_matches', 'N/A')})")
        print(f"  Primary:   {cat_stats.get('primary_accuracy', 'N/A')} ({cat_stats.get('primary_matches', 'N/A')})")
        print(f"  Syndrome:  {cat_stats.get('syndrome_accuracy', 'N/A')} ({cat_stats.get('syndrome_matches', 'N/A')})")

    # By Difficulty
    print("\n\nACCURACY BY DIFFICULTY LEVEL:")
    print("-" * 40)
    for difficulty in ['easy', 'moderate', 'hard', 'expert']:
        if difficulty not in stats_by_difficulty:
            continue
        diff_stats = stats_by_difficulty[difficulty]
        print(f"{difficulty.upper():10} {diff_stats.get('accuracy', 'N/A'):8} ({diff_stats.get('matches', 'N/A')})")

    # Top Misclassified
    print("\n\nTOP 10 MISCLASSIFIED CASES:")
    print("-" * 70)
    for i, case in enumerate(top_misclassified[:10], 1):
        print(f"\n{i}. {case.get('case_id')} ({case.get('difficulty').upper()})")
        print(f"   Expected Primary: {case.get('expected_primary')}")
        print(f"   Actual Primary:   {case.get('actual_primary')}")
        if case.get('expected_syndrome'):
            print(f"   Expected Syndrome: {case.get('expected_syndrome')}")
            print(f"   Actual Syndromes:  {case.get('actual_syndromes')}")
        if case.get('expected_alternatives'):
            print(f"   Expected Alternatives: {case.get('expected_alternatives')}")
            print(f"   Actual Alternatives:   {case.get('actual_alternatives')}")

    print("\n" + "=" * 80)


def main():
    """Run challenging validation suite."""
    runner = ChallengingValidationRunner()
    runner.load_cases()
    print(f"Loaded {len(runner.cases)} challenging test cases\n")

    runner.run_all()
    print()

    runner.print_report()
    runner.save_report()


if __name__ == "__main__":
    main()
