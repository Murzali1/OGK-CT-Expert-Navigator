"""Test metrics and coverage tracking for regression tests.

Provides utilities for tracking test execution metrics, coverage,
and regression status over time.
"""

import json
import time
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Any, Optional
from dataclasses import dataclass, asdict
from enum import Enum


class TestCategory(Enum):
    """Test category classification."""
    CLINICAL_LOGIC = "clinical_logic"
    QUESTION_SEQUENCING = "question_sequencing"
    REPORT_QUALITY = "report_quality"
    CONTRADICTION_DETECTION = "contradiction_detection"


class TestStatus(Enum):
    """Test execution status."""
    PASSED = "passed"
    FAILED = "failed"
    SKIPPED = "skipped"
    ERROR = "error"


@dataclass
class TestMetric:
    """Single test execution metric."""
    test_name: str
    category: str
    status: str
    duration: float
    timestamp: str
    error_message: Optional[str] = None
    is_critical: bool = False
    audit_issue_id: Optional[str] = None


@dataclass
class CategoryMetrics:
    """Aggregated metrics for test category."""
    category: str
    total_tests: int
    passed: int
    failed: int
    skipped: int
    total_duration: float
    pass_rate: float
    average_duration: float


@dataclass
class RegressionReport:
    """Complete regression test report."""
    timestamp: str
    python_version: str
    total_tests: int
    total_passed: int
    total_failed: int
    total_skipped: int
    total_duration: float
    pass_rate: float
    critical_pass_rate: float
    coverage_percent: float
    categories: Dict[str, CategoryMetrics]
    tests: List[TestMetric]


class MetricsCollector:
    """Collect and aggregate test metrics."""

    def __init__(self, output_path: str = "test_metrics.json"):
        """Initialize metrics collector.

        Args:
            output_path: Path to save metrics JSON
        """
        self.output_path = Path(output_path)
        self.metrics: List[TestMetric] = []
        self.start_time = datetime.now()

    def add_test_metric(self,
                       test_name: str,
                       category: str,
                       status: str,
                       duration: float,
                       is_critical: bool = False,
                       error_message: Optional[str] = None,
                       audit_issue_id: Optional[str] = None) -> None:
        """Record a test execution metric.

        Args:
            test_name: Test function name
            category: Test category (clinical_logic, etc.)
            status: Test status (passed, failed, skipped)
            duration: Test execution time in seconds
            is_critical: Whether test is marked critical
            error_message: Error message if failed
            audit_issue_id: Associated audit issue identifier
        """
        metric = TestMetric(
            test_name=test_name,
            category=category,
            status=status,
            duration=duration,
            timestamp=datetime.now().isoformat(),
            error_message=error_message,
            is_critical=is_critical,
            audit_issue_id=audit_issue_id
        )
        self.metrics.append(metric)

    def get_category_metrics(self) -> Dict[str, CategoryMetrics]:
        """Aggregate metrics by category.

        Returns:
            Dictionary mapping category names to CategoryMetrics
        """
        categories: Dict[str, Dict[str, Any]] = {}

        for metric in self.metrics:
            cat = metric.category
            if cat not in categories:
                categories[cat] = {
                    'total': 0,
                    'passed': 0,
                    'failed': 0,
                    'skipped': 0,
                    'durations': []
                }

            categories[cat]['total'] += 1
            categories[cat]['durations'].append(metric.duration)

            if metric.status == TestStatus.PASSED.value:
                categories[cat]['passed'] += 1
            elif metric.status == TestStatus.FAILED.value:
                categories[cat]['failed'] += 1
            elif metric.status == TestStatus.SKIPPED.value:
                categories[cat]['skipped'] += 1

        # Convert to CategoryMetrics objects
        result = {}
        for cat, data in categories.items():
            total = data['total']
            total_duration = sum(data['durations'])
            pass_rate = (data['passed'] / total * 100) if total > 0 else 0
            avg_duration = (total_duration / total) if total > 0 else 0

            result[cat] = CategoryMetrics(
                category=cat,
                total_tests=total,
                passed=data['passed'],
                failed=data['failed'],
                skipped=data['skipped'],
                total_duration=total_duration,
                pass_rate=pass_rate,
                average_duration=avg_duration
            )

        return result

    def generate_report(self,
                       python_version: str = "3.10",
                       coverage_percent: float = 0.0) -> RegressionReport:
        """Generate complete regression report.

        Args:
            python_version: Python version used
            coverage_percent: Code coverage percentage

        Returns:
            Complete RegressionReport
        """
        total_tests = len(self.metrics)
        total_passed = sum(1 for m in self.metrics if m.status == TestStatus.PASSED.value)
        total_failed = sum(1 for m in self.metrics if m.status == TestStatus.FAILED.value)
        total_skipped = sum(1 for m in self.metrics if m.status == TestStatus.SKIPPED.value)
        total_duration = sum(m.duration for m in self.metrics)
        pass_rate = (total_passed / total_tests * 100) if total_tests > 0 else 0

        # Critical tests pass rate
        critical_tests = [m for m in self.metrics if m.is_critical]
        critical_passed = sum(1 for m in critical_tests if m.status == TestStatus.PASSED.value)
        critical_pass_rate = (critical_passed / len(critical_tests) * 100) if critical_tests else 100

        return RegressionReport(
            timestamp=datetime.now().isoformat(),
            python_version=python_version,
            total_tests=total_tests,
            total_passed=total_passed,
            total_failed=total_failed,
            total_skipped=total_skipped,
            total_duration=total_duration,
            pass_rate=pass_rate,
            critical_pass_rate=critical_pass_rate,
            coverage_percent=coverage_percent,
            categories=self.get_category_metrics(),
            tests=self.metrics
        )

    def save_report(self, report: RegressionReport) -> None:
        """Save report to JSON file.

        Args:
            report: RegressionReport to save
        """
        # Convert report to dict for JSON serialization
        report_dict = asdict(report)

        # Convert CategoryMetrics to dicts
        categories_dict = {}
        for cat_name, cat_metrics in report_dict['categories'].items():
            if isinstance(cat_metrics, CategoryMetrics):
                categories_dict[cat_name] = asdict(cat_metrics)
            else:
                categories_dict[cat_name] = cat_metrics

        report_dict['categories'] = categories_dict

        # Convert TestMetric objects
        tests_list = []
        for test in report_dict['tests']:
            if isinstance(test, TestMetric):
                tests_list.append(asdict(test))
            else:
                tests_list.append(test)

        report_dict['tests'] = tests_list

        with open(self.output_path, 'w') as f:
            json.dump(report_dict, f, indent=2)

    def print_summary(self, report: RegressionReport) -> None:
        """Print human-readable summary.

        Args:
            report: RegressionReport to display
        """
        print("\n" + "=" * 80)
        print("REGRESSION TEST REPORT")
        print("=" * 80)
        print(f"Timestamp:          {report.timestamp}")
        print(f"Python Version:     {report.python_version}")
        print(f"Coverage:           {report.coverage_percent:.1f}%")
        print("-" * 80)
        print(f"Total Tests:        {report.total_tests}")
        print(f"  ✓ Passed:         {report.total_passed} ({report.pass_rate:.1f}%)")
        print(f"  ✗ Failed:         {report.total_failed}")
        print(f"  ⊘ Skipped:        {report.total_skipped}")
        print(f"Total Duration:     {report.total_duration:.2f}s")
        print(f"Critical Pass Rate: {report.critical_pass_rate:.1f}%")
        print("-" * 80)

        print("\nBY CATEGORY:")
        for cat_name, cat_metrics in report.categories.items():
            print(f"\n{cat_name.upper()}:")
            print(f"  Tests:    {cat_metrics.total_tests}")
            print(f"  Passed:   {cat_metrics.passed} ({cat_metrics.pass_rate:.1f}%)")
            print(f"  Failed:   {cat_metrics.failed}")
            print(f"  Duration: {cat_metrics.total_duration:.2f}s (avg: {cat_metrics.average_duration:.3f}s)")

        if report.total_failed > 0:
            print("\n" + "=" * 80)
            print("FAILED TESTS:")
            for test in report.tests:
                if test.status == TestStatus.FAILED.value:
                    print(f"\n  ✗ {test.test_name}")
                    if test.error_message:
                        print(f"    Error: {test.error_message[:100]}...")
                    if test.audit_issue_id:
                        print(f"    Audit Issue: {test.audit_issue_id}")

        print("\n" + "=" * 80 + "\n")


class RegressionTracker:
    """Track regression metrics over time."""

    def __init__(self, history_path: str = "test_history.json"):
        """Initialize regression tracker.

        Args:
            history_path: Path to historical metrics file
        """
        self.history_path = Path(history_path)
        self.history: List[RegressionReport] = self._load_history()

    def _load_history(self) -> List[RegressionReport]:
        """Load historical metrics from file.

        Returns:
            List of previous RegressionReports
        """
        if not self.history_path.exists():
            return []

        try:
            with open(self.history_path, 'r') as f:
                data = json.load(f)
                # Convert to RegressionReport objects
                reports = []
                for report_data in data.get('reports', []):
                    # Simplified loading (full conversion would be complex)
                    reports.append(report_data)
                return reports
        except (json.JSONDecodeError, IOError):
            return []

    def add_report(self, report: RegressionReport) -> None:
        """Add new report to history.

        Args:
            report: RegressionReport to add
        """
        self.history.append(report)
        self._save_history()

    def _save_history(self) -> None:
        """Save history to file."""
        with open(self.history_path, 'w') as f:
            json.dump({
                'reports': [asdict(r) if hasattr(r, '__dataclass_fields__') else r
                           for r in self.history]
            }, f, indent=2)

    def get_trend(self, metric_name: str) -> List[tuple]:
        """Get trend for specific metric over time.

        Args:
            metric_name: Metric to track (e.g., 'pass_rate', 'coverage_percent')

        Returns:
            List of (timestamp, value) tuples
        """
        trend = []
        for report in self.history:
            if isinstance(report, dict) and metric_name in report:
                trend.append((report['timestamp'], report[metric_name]))
            elif hasattr(report, metric_name):
                trend.append((report.timestamp, getattr(report, metric_name)))

        return trend

    def detect_regression(self, current_report: RegressionReport,
                         threshold_pct: float = 5.0) -> Dict[str, Any]:
        """Detect regression in current report vs. history.

        Args:
            current_report: Current RegressionReport
            threshold_pct: Regression threshold percentage

        Returns:
            Dictionary with regression details
        """
        if not self.history:
            return {'regression_detected': False, 'reason': 'No historical data'}

        # Get last report
        last_report = self.history[-1]
        if isinstance(last_report, dict):
            last_pass_rate = last_report.get('pass_rate', 100)
            last_coverage = last_report.get('coverage_percent', 0)
        else:
            last_pass_rate = last_report.pass_rate if hasattr(last_report, 'pass_rate') else 100
            last_coverage = last_report.coverage_percent if hasattr(last_report, 'coverage_percent') else 0

        # Check for regression
        pass_rate_drop = last_pass_rate - current_report.pass_rate
        coverage_drop = last_coverage - current_report.coverage_percent

        regression_detected = (pass_rate_drop > threshold_pct or coverage_drop > threshold_pct)

        return {
            'regression_detected': regression_detected,
            'pass_rate_change': -pass_rate_drop,  # Negative = improvement
            'coverage_change': -coverage_drop,
            'threshold_pct': threshold_pct,
            'previous_pass_rate': last_pass_rate,
            'current_pass_rate': current_report.pass_rate,
            'previous_coverage': last_coverage,
            'current_coverage': current_report.coverage_percent,
        }


def generate_metrics_report() -> None:
    """Generate and display metrics report from test run.

    This function is designed to be called after pytest execution
    to collect and report metrics.
    """
    # Example usage (would be integrated with pytest hooks)
    collector = MetricsCollector()

    # Add example metrics
    collector.add_test_metric(
        test_name="test_halo_sign_detected",
        category="clinical_logic",
        status=TestStatus.PASSED.value,
        duration=0.45,
        is_critical=True,
        audit_issue_id="AUDIT-001"
    )

    collector.add_test_metric(
        test_name="test_location_override_blocks",
        category="question_sequencing",
        status=TestStatus.FAILED.value,
        duration=0.52,
        is_critical=True,
        error_message="Location question not blocked",
        audit_issue_id="AUDIT-015"
    )

    # Generate and display report
    report = collector.generate_report(coverage_percent=87.5)
    collector.print_summary(report)
    collector.save_report(report)

    # Track regression
    tracker = RegressionTracker()
    tracker.add_report(report)
    regression = tracker.detect_regression(report)

    if regression['regression_detected']:
        print(f"⚠️  REGRESSION DETECTED: Pass rate dropped {regression['pass_rate_change']:.1f}%")
    else:
        print("✓ No regression detected")


if __name__ == "__main__":
    generate_metrics_report()
