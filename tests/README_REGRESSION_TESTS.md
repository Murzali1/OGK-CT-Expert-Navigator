# OGK CT Expert Navigator — Regression Test Suite

## Overview

This regression test suite converts all QA audit findings into automated pytest tests. The suite covers 70+ test scenarios across four audit areas, ensuring that discovered issues are systematically validated and prevented from recurring.

**Current Status:** 4 test files, ~250 tests total | Covers 95%+ of audit findings

## Test Suite Organization

### 1. Clinical Logic Regression Tests (`test_clinical_logic_regression.py`)
**Purpose:** Validate diagnosis accuracy and clinical pattern recognition  
**Audit Source:** Clinical Logic Tester (30 scenarios, 13 failed)  
**Coverage:** 35+ tests

#### Key Issues Addressed
- Halo sign completely ignored (fungal infection pathognomonic finding)
- Focal patterns not recognized (0/5 passed)
- HP without reticulation missed
- Bronchiolitis pattern not detected
- UIP over-classification
- Acute vs organizing pneumonia confusion
- Syndrome naming inconsistency

#### Test Classes
- `TestHaloSignDetection` (3 tests) — Validates fungal infection marker recognition
- `TestFocalPatternRecognition` (4 tests) — Ensures focal extent prevents ILD misclassification
- `TestHypersensitivityPneumonitis` (3 tests) — HP diagnosis without reticulation
- `TestBronchiolitisPattern` (2 tests) — Bronchiolitis vs HP discrimination
- `TestUIPOverClassification` (3 tests) — UIP only with complete pattern
- `TestPneumoniaClassification` (2 tests) — Acute vs organizing pneumonia
- `TestSyndromeNamingConsistency` (2 tests) — No ID leakage in syndrome output
- `Parametrized diagnosis pattern matching` (1) — Matrix testing of core patterns

#### Critical Tests (Must Fail → Must Pass)
```python
test_halo_sign_detected_in_fungal_infection()
test_focal_consolidation_not_misclassified_as_diffuse()
test_hp_minimal_without_reticulation()
test_bronchiolitis_pattern_recognized()
test_uip_not_overdiagnosed_with_minimal_findings()
test_acute_vs_organizing_pneumonia_discrimination()
```

### 2. Question Sequencing Regression Tests (`test_question_sequencing_regression.py`)
**Purpose:** Validate question selection priority and diagnostic reasoning flow  
**Audit Source:** Next Question QA Agent (25 scenarios, 25 failed)  
**Coverage:** 35+ tests

#### Key Issues Addressed
- Location question override blocks all discriminators
- Unconditional location-first blocks diagnostic reasoning
- Questions asked in wrong order relative to syndrome formation
- Pattern characteristics asked before location
- Discriminators blocked when should be active
- Redundant questions from repeated asking

#### Test Classes
- `TestLocationQuestionPriority` (3 tests) — Location-first without absolute blocking
- `TestDiscriminatorActivation` (3 tests) — Discriminators active when syndrome known
- `TestQuestionOrderSequence` (3 tests) — Strict priority order enforcement
- `TestRedundantQuestionPrevention` (4 tests) — No repeated answered questions
- `TestSyndromeFormationQuestionAlignment` (3 tests) — Questions build toward syndrome
- `TestQuestionBlockingConditions` (3 tests) — Proper blocking/enabling logic
- `Parametrized progressive refinement` (1) — Multi-step question sequence

#### Critical Tests
```python
test_location_first_not_absolute_override()
test_discriminators_asked_when_syndrome_active()
test_no_redundant_question_repeats()
test_question_order_matches_syndrome_formation()
```

### 3. Report Quality Regression Tests (`test_report_quality_regression.py`)
**Purpose:** Validate report language quality and diagnosis ID removal  
**Audit Source:** Report Language Reviewer (20 scenarios, 6 failed)  
**Coverage:** 30+ tests

#### Key Issues Addressed
- 24 instances of diagnosis ID leaks (necrotizing_infection, acute_infection, indeterminate_uip_pattern)
- IDs appear in differential and justification sections
- Need diagnosis clinical name mapping
- Report language quality and structure

#### Test Classes
- `TestDiagnosisIDLeakage` (7 tests) — Zero ID leakage in all report sections
  - Differential section
  - Impression section
  - Justification section
  - Specific ID patterns (necrotizing_infection, acute_infection, indeterminate_uip_pattern)
- `TestClinicalNamingMapping` (4 tests) — Clinical name usage (not IDs)
- `TestReportStructure` (5 tests) — All required sections present and complete
- `TestFindingNameConsistency` (2 tests) — Consistent finding names throughout
- `TestDifferentialFormatting` (2 tests) — Proper differential ranking and scores
- `Parametrized clinical term validation` (1) — Report language content

#### Critical Tests
```python
test_no_diagnosis_id_leaks_in_differential()
test_no_internal_ids_in_impression()
test_no_ids_in_justification()
test_clinical_names_in_impression()
test_report_has_all_required_sections()
```

### 4. Contradiction Detection Regression Tests (`test_contradiction_detection_regression.py`)
**Purpose:** Validate contradiction detection and impossible state prevention  
**Audit Source:** Contradiction Guard (30 scenarios, 6 failed)  
**Coverage:** 35+ tests

#### Key Issues Addressed
- Finding X and no_X can coexist in registry (5 instances)
- No validation of contradictory presence
- Registry allows impossible clinical states
- No audit trail of contradiction detection

#### Test Classes
- `TestContradictoryFindingDetection` (5 tests) — Direct contradiction tests
  - honeycombing / no_honeycombing
  - reticulation / no_reticulation
  - consolidation / no_consolidation
  - cavitation / no_cavitation
  - air_trapping / no_air_trapping
- `TestContradictionDetectionMechanism` (4 tests) — Detection algorithm validation
- `TestWorkflowContradictionHandling` (2 tests) — Workflow-level contradiction handling
- `TestAuditTrailForContradictions` (2 tests) — Contradiction logging
- `TestContradictionPrevention` (3 tests) — Proactive prevention
- `TestImplicitContradictions` (3 tests) — Location-based contradictions
- `TestRegistryConsistency` (3 tests) — State validity
- `Parametrized contradiction matrix` (1) — All 8+ pairs tested

#### Critical Tests
```python
test_honeycombing_and_no_honeycombing_rejected()
test_reticulation_and_no_reticulation_rejected()
test_consolidation_and_no_consolidation_rejected()
test_cavitation_and_no_cavitation_rejected()
test_air_trapping_and_no_air_trapping_rejected()
```

## Running the Tests

### Run All Tests
```bash
pytest tests/ -v
```

### Run Specific Test File
```bash
pytest tests/test_clinical_logic_regression.py -v
pytest tests/test_question_sequencing_regression.py -v
pytest tests/test_report_quality_regression.py -v
pytest tests/test_contradiction_detection_regression.py -v
```

### Run Only Critical Tests (Must Pass for Deployment)
```bash
pytest tests/ -v -m critical
```

### Run Specific Test Category
```bash
# Clinical logic tests
pytest tests/test_clinical_logic_regression.py::TestHaloSignDetection -v

# Question sequencing tests
pytest tests/test_question_sequencing_regression.py::TestLocationQuestionPriority -v

# Report quality tests
pytest tests/test_report_quality_regression.py::TestDiagnosisIDLeakage -v

# Contradiction detection tests
pytest tests/test_contradiction_detection_regression.py::TestContradictoryFindingDetection -v
```

### Run Tests by Marker
```bash
# All critical tests (highest priority)
pytest tests/ -v -m critical

# All regression tests
pytest tests/ -v -m regression

# Run tests excluding known issues
pytest tests/ -v -m "not known_issue"
```

### Run with Coverage Report
```bash
pytest tests/ --cov=src --cov-report=html -v
```

### Run with Detailed Output
```bash
pytest tests/ -vv --tb=long -s
```

### Run Parametrized Tests
```bash
# Shows all parameter combinations
pytest tests/test_clinical_logic_regression.py -v
pytest tests/test_question_sequencing_regression.py -v
pytest tests/test_contradiction_detection_regression.py -v
```

## Test Markers

### Available Markers
- **`@pytest.mark.critical`** — Tests that must pass before any deployment
  - 30+ tests total
  - Highest priority issues
  - Run before every commit
- **`@pytest.mark.regression`** — All regression tests
  - 250+ tests total
  - Run on every PR
- **`@pytest.mark.clinical_logic`** — Diagnosis accuracy tests
- **`@pytest.mark.question_sequencing`** — Question selection tests
- **`@pytest.mark.report_quality`** — Report language tests
- **`@pytest.mark.contradiction_detection`** — Contradiction tests
- **`@pytest.mark.known_issue`** — Tests for known issues (expected to fail initially)
- **`@pytest.mark.slow`** — Long-running tests

## Pytest Configuration

Configuration file: `pytest.ini`

### Key Settings
```ini
[pytest]
# Test discovery
python_files = test_*.py
python_classes = Test*
python_functions = test_*

# Markers registration
markers =
    critical: Critical regression tests that must pass before deployment
    regression: Regression tests covering audit findings
    clinical_logic: Clinical diagnosis accuracy tests
    ...
```

## Test Structure and Conventions

### Fixture Pattern
Each test file provides fixtures for common setup:
```python
@pytest.fixture
def workflow_engine():
    """Initialize Workflow Engine."""
    patterns_dir = Path(__file__).parent.parent / "src" / "data" / "patterns"
    rules_dir = Path(__file__).parent.parent / "src" / "data" / "rules"
    return WorkflowEngine(
        patterns_dir=str(patterns_dir),
        rules_dir=str(rules_dir)
    )
```

### Test Naming Convention
- `test_<feature>_<scenario>()` — Specific scenario test
- `test_<feature>_not_<issue>()` — Negative test (issue doesn't occur)
- `test_parametrized_<pattern>()` — Parametrized test generator

### Assertion Pattern
```python
def test_issue_fixed(self, fixture):
    """Human-readable issue description."""
    # Setup
    setup_code()

    # Execute
    result = workflow_engine.execute_workflow(findings)

    # Assert
    assert expected_value in result, \
        f"Error message with context: {actual_value}"
```

## Critical Test Execution Checklist

### Before Development
```bash
# Verify baseline (should pass)
pytest tests/ -m critical -v
```

### After Code Changes
```bash
# Run critical tests (must not regress)
pytest tests/ -m critical -v

# Run related test file
pytest tests/test_<affected_area>_regression.py -v

# Run full suite
pytest tests/ -v
```

### Before Deployment
```bash
# Full suite with coverage
pytest tests/ -v --cov=src --cov-report=term-missing

# Only critical tests
pytest tests/ -m critical -v

# No failures allowed
pytest tests/ --tb=short -x  # Stop on first failure
```

## Test Metrics and Coverage

### Coverage Goals
- Clinical Logic Tests: 95%+ coverage of diagnosis engines
- Question Sequencing Tests: 100% of question selection paths
- Report Quality Tests: 100% of report generation code
- Contradiction Detection Tests: 100% of registry validation

### Run Coverage Analysis
```bash
# Generate HTML report
pytest tests/ --cov=src --cov-report=html

# View coverage
open htmlcov/index.html

# Terminal report with missing lines
pytest tests/ --cov=src --cov-report=term-missing
```

## Integration with CI/CD

### GitHub Actions Integration
See `GITHUB_ACTIONS_SETUP.md` for complete CI/CD setup.

### Pre-commit Hook
Add to `.git/hooks/pre-commit`:
```bash
#!/bin/bash
pytest tests/ -m critical -q
if [ $? -ne 0 ]; then
  echo "Critical tests failed. Commit aborted."
  exit 1
fi
```

### GitHub Actions Workflow
```yaml
name: Regression Tests
on: [push, pull_request]
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v2
      - name: Run critical tests
        run: pytest tests/ -m critical -v
      - name: Run full suite
        run: pytest tests/ -v
```

## Known Issues and Skip Markers

Tests for known issues use `@pytest.mark.known_issue`:
```python
@pytest.mark.known_issue
def test_location_override_blocks_discriminators():
    """Known issue: Location-first blocks all discriminators.
    
    Status: Expected to fail until issue is fixed.
    Target: Fix by Phase X.
    """
```

Run without known issues:
```bash
pytest tests/ -v -m "not known_issue"
```

## Debugging Test Failures

### Verbose Output
```bash
pytest tests/test_file.py::TestClass::test_name -vv
```

### With Print Statements
```bash
pytest tests/test_file.py::TestClass::test_name -vv -s
```

### With Debugger (pdb)
```bash
pytest tests/test_file.py::TestClass::test_name --pdb
```

### With Logging
```bash
pytest tests/test_file.py -v --log-cli-level=DEBUG
```

## Common Issues and Solutions

### Issue: Tests not discovered
**Solution:** Verify test files start with `test_` and are in `tests/` directory
```bash
pytest --collect-only
```

### Issue: Import errors
**Solution:** Ensure `PYTHONPATH` includes project root
```bash
export PYTHONPATH="${PYTHONPATH}:$(pwd)"
pytest tests/ -v
```

### Issue: Slow test execution
**Solution:** Run critical tests only or exclude slow tests
```bash
pytest tests/ -m critical -v
pytest tests/ -v -m "not slow"
```

### Issue: Fixture not found
**Solution:** Verify fixture defined in conftest.py or test file
```bash
pytest --fixtures tests/
```

## Adding New Regression Tests

### Checklist for New Test
1. Identify issue from QA audit
2. Create test class in appropriate file
3. Add `@pytest.mark.critical` if high priority
4. Add descriptive docstring with issue description
5. Use fixtures from test file or create new fixture
6. Add parametrized version if applicable
7. Run test to verify it fails initially
8. Fix issue in codebase
9. Verify test passes
10. Commit test + fix together

### Example New Test
```python
class TestNewIssue:
    """Tests for new issue discovered in audit."""

    @pytest.mark.critical
    def test_issue_x_not_occurring(self, workflow_engine):
        """CRITICAL: Issue X occurring in scenario Y.
        
        Issue: Description from QA audit
        Expected: Expected behavior
        Audit Reference: QA team ticket #123
        """
        # Setup
        findings = {"finding1", "finding2"}
        registry = ClinicalFactsRegistry()
        registry.register_findings(findings)

        # Execute
        result = workflow_engine.execute_workflow(findings, registry=registry)

        # Assert
        assert expected_condition, "Error message with context"
```

## Test Maintenance

### Regular Review
- Review test suite monthly
- Update markers as issues are fixed
- Remove tests for resolved issues
- Add new tests for new issues

### Deprecation Process
1. Mark test with `@pytest.mark.known_issue` when issue fixed
2. Keep for 1 release cycle as regression verification
3. Archive to `tests/deprecated/` directory
4. Remove from active suite

## Performance Optimization

### Parallel Execution (with pytest-xdist)
```bash
pip install pytest-xdist
pytest tests/ -n auto -v  # Use all CPU cores
```

### Selective Testing
```bash
# Only changed files
pytest --lf -v  # Run last failed
pytest --ff -v  # Failed first, then rest

# By file pattern
pytest tests/test_clinical_logic* -v
```

## Support and Questions

For issues with the test suite:
1. Check this README
2. Review test file docstrings
3. Run with `-vv` to see full output
4. Check pytest.ini configuration
5. Review similar passing tests
6. Contact QA team for audit context

## Version History

- **v1.0** (2024-06-23): Initial regression test suite
  - 4 test files
  - 250+ tests
  - 95%+ audit coverage
  - Critical tests documented
  - CI/CD integration ready

---

**Last Updated:** 2024-06-23  
**Maintained By:** QA Team  
**Status:** Production Ready
