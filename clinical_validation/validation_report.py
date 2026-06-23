"""Validation Report Generator.

Formats and displays validation test results.
"""

from typing import List, Dict, Any
from datetime import datetime


def print_header(text: str, level: int = 1) -> None:
    """Print formatted header."""
    if level == 1:
        print("\n" + "=" * 80)
        print(f"  {text}")
        print("=" * 80)
    elif level == 2:
        print(f"\n{text}")
        print("-" * len(text))
    else:
        print(f"\n{text}")


def print_validation_report(
    results: List[Dict[str, Any]],
    statistics: Dict[str, Any],
    summary_by_category: Dict[str, Dict[str, Any]]
) -> None:
    """Print comprehensive validation report.

    Args:
        results: List of validation results
        statistics: Overall statistics
        summary_by_category: Statistics by diagnosis category
    """
    print_header("CLINICAL VALIDATION REPORT", level=1)
    print(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")

    # Overall Statistics
    print_header("OVERALL VALIDATION ACCURACY", level=2)
    stats = statistics
    if not stats or 'error_cases' in stats and stats.get('total_cases', 0) == stats.get('error_cases', 0):
        print("ERROR: Could not process validation cases")
        return

    total = stats.get('total_cases', 0)
    valid = stats.get('valid_cases', total)
    errors = stats.get('error_cases', 0)

    print(f"Total Cases:              {total}")
    if errors > 0:
        print(f"Error Cases:              {errors}")
    print(f"Valid Cases:              {valid}\n")

    print(f"Syndrome Accuracy:        {stats.get('syndrome_accuracy', 'N/A')} ({stats.get('syndrome_matches', 'N/A')})")
    print(f"Primary Diagnosis Accuracy: {stats.get('primary_accuracy', 'N/A')} ({stats.get('primary_matches', 'N/A')})")
    if 'alternative_accuracy' in stats:
        print(f"Alternative Diagnosis Accuracy: {stats.get('alternative_accuracy', 'N/A')} ({stats.get('alternative_matches', 'N/A')})")
    print(f"\nOverall Validation Accuracy: {stats.get('overall_accuracy', 'N/A')} ({stats.get('overall_matches', 'N/A')})")

    # Category Summary
    if summary_by_category:
        print_header("ACCURACY BY DIAGNOSIS CATEGORY", level=2)
        for category in ['UIP', 'HP', 'NSIP']:
            if category not in summary_by_category:
                continue

            cat_stats = summary_by_category[category]
            print(f"\n{category}:")
            print(f"  Total Cases:           {cat_stats.get('total', 0)}")
            if 'errors' in cat_stats and cat_stats['errors'] > 0:
                print(f"  Error Cases:           {cat_stats.get('errors', 0)}")
            print(f"  Valid Cases:           {cat_stats.get('valid', cat_stats.get('total', 0))}")
            print(f"  Syndrome Accuracy:     {cat_stats.get('syndrome_accuracy', 'N/A')}")
            print(f"  Primary Accuracy:      {cat_stats.get('primary_accuracy', 'N/A')}")
            print(f"  Overall Accuracy:      {cat_stats.get('overall_accuracy', 'N/A')}")

    # Detailed Case Results
    print_header("DETAILED CASE RESULTS", level=2)

    # Group by category
    categories = {}
    for result in results:
        if 'error' in result:
            cat = 'ERRORS'
        else:
            case_id = result.get('case_id', '')
            if case_id.startswith('UIP'):
                cat = 'UIP'
            elif case_id.startswith('HP'):
                cat = 'HP'
            elif case_id.startswith('NSIP'):
                cat = 'NSIP'
            else:
                cat = 'OTHER'

        if cat not in categories:
            categories[cat] = []
        categories[cat].append(result)

    # Print results by category
    for category in ['UIP', 'HP', 'NSIP', 'ERRORS', 'OTHER']:
        if category not in categories:
            continue

        cat_results = categories[category]
        if not cat_results:
            continue

        print(f"\n{category} Cases ({len(cat_results)}):")
        print("-" * 70)

        for result in cat_results:
            if 'error' in result:
                print(f"  ✗ {result.get('case_id', 'UNKNOWN')}: ERROR")
                print(f"    {result.get('error', 'Unknown error')}")
            else:
                case_id = result.get('case_id', 'UNKNOWN')
                name = result.get('name', '')
                status = "✓" if result.get('all_match') else "✗"

                print(f"  {status} {case_id}: {name}")

                # Show details if not matching
                if not result.get('all_match'):
                    if not result.get('syndrome_match'):
                        print(f"     Syndrome mismatch: expected '{result.get('expected_syndrome')}', got {result.get('actual_syndromes')}")
                    if not result.get('primary_match'):
                        print(f"     Primary mismatch: expected '{result.get('expected_primary')}', got '{result.get('actual_primary')}'")
                    if 'expected_alternative' in result and not result.get('alternative_present'):
                        print(f"     Alternative missing: expected '{result.get('expected_alternative')}'")

    # Summary and Recommendations
    print_header("VALIDATION SUMMARY", level=2)

    try:
        overall_acc = float(stats.get('overall_accuracy', '0%').rstrip('%'))
        syndrome_acc = float(stats.get('syndrome_accuracy', '0%').rstrip('%'))
        primary_acc = float(stats.get('primary_accuracy', '0%').rstrip('%'))
    except:
        overall_acc = 0
        syndrome_acc = 0
        primary_acc = 0

    if overall_acc >= 95:
        status = "✓ EXCELLENT"
        recommendation = "Clinical core meets production quality standards"
    elif overall_acc >= 85:
        status = "⚠ GOOD"
        recommendation = "Clinical core is functional with minor edge cases"
    elif overall_acc >= 70:
        status = "⚠ ACCEPTABLE"
        recommendation = "Clinical core requires refinement for specific cases"
    else:
        status = "✗ NEEDS WORK"
        recommendation = "Clinical core requires significant improvements"

    print(f"\nOverall Status: {status}")
    print(f"Recommendation: {recommendation}\n")

    print("Details:")
    print(f"  • Syndrome detection: {stats.get('syndrome_accuracy', 'N/A')} accuracy")
    print(f"  • Primary diagnosis: {stats.get('primary_accuracy', 'N/A')} accuracy")
    if 'alternative_accuracy' in stats:
        print(f"  • Alternative diagnosis: {stats.get('alternative_accuracy', 'N/A')} accuracy")

    if overall_acc < 100:
        print("\nAreas for improvement:")
        # Identify low-performing categories
        for cat in ['UIP', 'HP', 'NSIP']:
            if cat in summary_by_category:
                try:
                    cat_acc = float(summary_by_category[cat].get('overall_accuracy', '0%').rstrip('%'))
                    if cat_acc < 85:
                        print(f"  • {cat}: {summary_by_category[cat].get('overall_accuracy', 'N/A')} overall accuracy")
                except:
                    pass

    print("\n" + "=" * 80)
    print(f"End of Report")
    print("=" * 80 + "\n")


def print_quick_summary(
    statistics: Dict[str, Any],
    summary_by_category: Dict[str, Dict[str, Any]]
) -> None:
    """Print quick summary (minimal output)."""
    print("\nCLINICAL VALIDATION - QUICK SUMMARY")
    print("-" * 50)
    print(f"Overall Accuracy: {statistics.get('overall_accuracy', 'N/A')}")
    print(f"  Syndrome: {statistics.get('syndrome_accuracy', 'N/A')}")
    print(f"  Primary Diagnosis: {statistics.get('primary_accuracy', 'N/A')}")

    for cat in ['UIP', 'HP', 'NSIP']:
        if cat in summary_by_category:
            print(f"\n{cat}: {summary_by_category[cat].get('overall_accuracy', 'N/A')}")
