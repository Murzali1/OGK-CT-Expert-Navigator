# GitHub Actions CI/CD Integration Guide

## Overview

This guide provides complete setup for automating regression tests in GitHub Actions. Tests run on every push/PR to catch regressions early.

## Setup Steps

### Step 1: Create Workflow File

Create `.github/workflows/regression-tests.yml`:

```yaml
name: Regression Test Suite

on:
  push:
    branches: [ main, develop ]
  pull_request:
    branches: [ main, develop ]

jobs:
  regression-tests:
    runs-on: ubuntu-latest
    strategy:
      matrix:
        python-version: [3.9, "3.10", "3.11"]

    steps:
    - uses: actions/checkout@v3

    - name: Set up Python ${{ matrix.python-version }}
      uses: actions/setup-python@v4
      with:
        python-version: ${{ matrix.python-version }}
        cache: 'pip'

    - name: Install dependencies
      run: |
        python -m pip install --upgrade pip
        pip install -r requirements.txt
        pip install pytest pytest-cov pytest-xdist

    - name: Run critical tests
      run: |
        pytest tests/ -m critical -v --tb=short

    - name: Run full regression suite
      run: |
        pytest tests/ -v --tb=short --cov=src --cov-report=term-missing

    - name: Upload coverage reports
      uses: codecov/codecov-action@v3
      with:
        file: ./coverage.xml
        flags: unittests
        name: codecov-umbrella
```

### Step 2: Create requirements.txt

Ensure test dependencies are listed:

```txt
# Core dependencies
fastapi>=0.95.0
pydantic>=2.0.0
python-multipart>=0.0.5

# Testing dependencies
pytest>=7.3.0
pytest-cov>=4.0.0
pytest-xdist>=3.2.0
pytest-timeout>=2.1.0
pytest-mock>=3.10.0

# Development
python-dotenv>=1.0.0
```

### Step 3: Pre-commit Hook Configuration

Add pre-commit hook to `.git/hooks/pre-commit`:

```bash
#!/bin/bash
# Pre-commit hook: Run critical tests before commit

echo "Running critical regression tests..."
pytest tests/ -m critical -q

if [ $? -ne 0 ]; then
  echo ""
  echo "❌ Critical tests failed. Commit aborted."
  echo "Run 'pytest tests/ -m critical -v' to see details."
  exit 1
fi

echo "✅ Critical tests passed."
```

Make executable:
```bash
chmod +x .git/hooks/pre-commit
```

## Workflow Configuration

### Critical Tests Workflow (Fast Path)

```yaml
  critical-tests:
    runs-on: ubuntu-latest
    name: Critical Tests (Fast Path)
    steps:
      - uses: actions/checkout@v3
      - uses: actions/setup-python@v4
        with:
          python-version: "3.10"
      
      - name: Install dependencies
        run: |
          pip install -r requirements.txt
          pip install pytest pytest-cov
      
      - name: Run critical tests only
        run: pytest tests/ -m critical -v --tb=short
```

This runs only the highest-priority tests (30+ tests) for fast feedback.

### Full Suite Workflow (Comprehensive)

```yaml
  full-suite:
    runs-on: ubuntu-latest
    name: Full Test Suite
    steps:
      - uses: actions/checkout@v3
      - uses: actions/setup-python@v4
      - name: Install dependencies
        run: pip install -r requirements.txt && pip install pytest pytest-cov
      
      - name: Run all regression tests
        run: pytest tests/ -v --tb=short
      
      - name: Generate coverage report
        run: pytest tests/ --cov=src --cov-report=html --cov-report=xml
      
      - name: Upload coverage
        uses: codecov/codecov-action@v3
```

## Action Triggers

### Trigger on Push to Main
```yaml
on:
  push:
    branches: [ main ]
```

### Trigger on Pull Requests
```yaml
on:
  pull_request:
    branches: [ main, develop ]
```

### Trigger on Schedule (Nightly)
```yaml
on:
  schedule:
    - cron: '0 2 * * *'  # Run at 2 AM UTC daily
```

### Trigger Manually
```yaml
on:
  workflow_dispatch:
```

## Matrix Testing

Test across multiple Python versions:

```yaml
strategy:
  matrix:
    python-version: [3.9, "3.10", "3.11", "3.12"]
    include:
      - python-version: "3.11"
        coverage: true
```

## Failure Handling

### Fail on First Failure
```yaml
- name: Run tests (fail fast)
  run: pytest tests/ -x  # Stop on first failure
```

### Continue on Failure (Collect All Results)
```yaml
- name: Run tests (collect all)
  run: pytest tests/ --tb=short
  continue-on-error: true
```

### Conditional Steps
```yaml
- name: Post failure comment
  if: failure()
  run: echo "Tests failed!"

- name: Post success
  if: success()
  run: echo "All tests passed!"
```

## Coverage Reporting

### Generate Coverage Report
```yaml
- name: Generate coverage report
  run: |
    pytest tests/ \
      --cov=src \
      --cov-report=html \
      --cov-report=xml \
      --cov-report=term-missing
```

### Upload to Codecov
```yaml
- name: Upload coverage to Codecov
  uses: codecov/codecov-action@v3
  with:
    file: ./coverage.xml
    flags: unittests
    name: codecov-umbrella
    fail_ci_if_error: false
```

### Codecov Configuration

Create `codecov.yml`:
```yaml
coverage:
  precision: 2
  round: down
  range: "70...100"

ignore:
  - "tests"
  - "setup.py"

comment:
  layout: "reach, diff, flags, files"
  behavior: default
  require_changes: no
  require_base: no
  require_head: yes
```

## Notifications and Status Checks

### Slack Notification
```yaml
- name: Notify Slack on failure
  if: failure()
  uses: slackapi/slack-github-action@v1.24.0
  with:
    webhook-url: ${{ secrets.SLACK_WEBHOOK }}
    payload: |
      {
        "text": "Regression tests failed",
        "blocks": [
          {
            "type": "section",
            "text": {
              "type": "mrkdwn",
              "text": "*Regression Tests Failed*\nBranch: ${{ github.ref }}\nCommit: ${{ github.sha }}"
            }
          }
        ]
      }
```

### GitHub Status Check
The workflow automatically updates PR status:
- ✅ All checks pass → PR can be merged
- ❌ Tests fail → PR blocked until fixed

## Local Testing Before Push

### Run Locally
```bash
# Critical tests
pytest tests/ -m critical -v

# Full suite
pytest tests/ -v

# With coverage
pytest tests/ --cov=src --cov-report=html
```

### Simulate CI Environment
```bash
# Run in Docker (same environment as CI)
docker run -it -v $(pwd):/app python:3.10 bash
cd /app
pip install -r requirements.txt
pytest tests/ -m critical -v
```

## Debugging CI Failures

### View Workflow Logs
1. Push to branch
2. Go to GitHub Actions tab
3. Click workflow run
4. See detailed logs

### SSH into Runner (GitHub Codespaces)
```yaml
- name: Setup tmate session
  if: failure()
  uses: mxschmitt/action-tmate@v3
```

Then SSH into the runner for debugging.

### Local Reproduction
```bash
# Install same dependencies
pip install -r requirements.txt
pip install pytest pytest-cov

# Run exact command from CI
pytest tests/ -v --tb=short
```

## Performance Optimization

### Parallel Testing
```yaml
- name: Run tests in parallel
  run: |
    pip install pytest-xdist
    pytest tests/ -n auto -v
```

### Cache Dependencies
```yaml
- uses: actions/setup-python@v4
  with:
    python-version: "3.10"
    cache: 'pip'
```

### Split Tests Across Matrices
```yaml
strategy:
  matrix:
    test-group: [clinical_logic, question_sequencing, report_quality, contradiction]

steps:
  - name: Run ${{ matrix.test-group }} tests
    run: pytest tests/ -m ${{ matrix.test-group }} -v
```

## Secrets and Configuration

### Setting Secrets
1. Go to Settings → Secrets and variables → Actions
2. Click "New repository secret"
3. Add `SLACK_WEBHOOK` or other secrets

### Using Secrets
```yaml
env:
  SLACK_WEBHOOK: ${{ secrets.SLACK_WEBHOOK }}
```

## Integration with Branch Protection

### Require Status Checks
1. Go to Settings → Branches
2. Add branch protection rule
3. Require "Regression Test Suite" to pass
4. Optionally require up-to-date branches

## Automated Fixes (Optional)

### Auto-format on Push
```yaml
- name: Run formatters
  run: |
    pip install black isort
    black tests/
    isort tests/
  
- name: Commit changes
  if: failure()
  run: |
    git config user.name "GitHub Actions"
    git config user.email "actions@github.com"
    git add tests/
    git commit -m "Auto-format tests"
    git push
```

## Release Checklist

Before releasing, ensure:
1. All critical tests pass locally
2. CI/CD workflow succeeds
3. Coverage report shows ≥85% coverage
4. No failing tests in any Python version
5. All known issues documented

```yaml
- name: Pre-release validation
  run: |
    pytest tests/ -m critical -v
    echo "Coverage must be ≥85%"
    pytest tests/ --cov=src --cov-report=term | grep -q "85%"
```

## Monitoring and Analytics

### Test Results History
GitHub Actions provides test result graphs automatically.

### Custom Dashboard
Consider using:
- GitHub Projects
- Grafana + Prometheus
- Custom analytics script

### Alert on Regression
```yaml
- name: Check for regression
  run: |
    # Compare current coverage to baseline
    CURRENT=$(pytest tests/ --cov=src -q | tail -1)
    BASELINE=85
    if [ $CURRENT -lt $BASELINE ]; then
      echo "Coverage regression detected: $CURRENT < $BASELINE"
      exit 1
    fi
```

## Troubleshooting

### Tests Pass Locally but Fail in CI
- Difference in Python version
- Missing dependencies
- Environment variables not set
- Path issues

**Solution:** Debug locally with:
```bash
python --version
pip freeze
export PYTHONPATH="${PYTHONPATH}:$(pwd)"
```

### Flaky Tests
Tests that pass/fail intermittently:
```yaml
- name: Run with retries
  run: pytest tests/ -v --reruns 3 --reruns-delay 1
```

### Timeout Issues
```yaml
- name: Run with timeout
  run: pytest tests/ -v --timeout=60
```

## Best Practices

1. **Keep Critical Tests Fast** (< 2 min total)
2. **Cache Dependencies** to speed up runs
3. **Fail Fast** on critical tests
4. **Generate Coverage** reports
5. **Notify on Failure** (Slack, email)
6. **Archive Logs** for debugging
7. **Use Matrix Testing** for version coverage
8. **Document All Secrets** in .env.example (no values)
9. **Review Logs** regularly for patterns
10. **Update Dependencies** periodically

## Complete Example Workflow

```yaml
name: Regression Test Suite - Complete Example

on:
  push:
    branches: [ main, develop ]
  pull_request:
    branches: [ main, develop ]
  schedule:
    - cron: '0 2 * * *'

jobs:
  critical-tests:
    runs-on: ubuntu-latest
    name: Critical Tests
    steps:
      - uses: actions/checkout@v3
      
      - name: Set up Python
        uses: actions/setup-python@v4
        with:
          python-version: "3.10"
          cache: 'pip'
      
      - name: Install dependencies
        run: |
          pip install --upgrade pip
          pip install -r requirements.txt
          pip install pytest pytest-cov
      
      - name: Run critical tests
        run: pytest tests/ -m critical -v --tb=short
      
      - name: Report results
        if: always()
        run: echo "Critical tests: ${{ job.status }}"

  full-suite:
    needs: critical-tests
    runs-on: ubuntu-latest
    name: Full Test Suite
    strategy:
      matrix:
        python-version: ["3.9", "3.10", "3.11"]
    
    steps:
      - uses: actions/checkout@v3
      
      - name: Set up Python ${{ matrix.python-version }}
        uses: actions/setup-python@v4
        with:
          python-version: ${{ matrix.python-version }}
          cache: 'pip'
      
      - name: Install dependencies
        run: |
          pip install --upgrade pip
          pip install -r requirements.txt
          pip install pytest pytest-cov pytest-xdist
      
      - name: Run full suite
        run: pytest tests/ -v --tb=short -n auto
      
      - name: Generate coverage
        if: matrix.python-version == '3.10'
        run: pytest tests/ --cov=src --cov-report=xml --cov-report=html
      
      - name: Upload coverage
        if: matrix.python-version == '3.10'
        uses: codecov/codecov-action@v3
        with:
          files: ./coverage.xml

  status-check:
    needs: [critical-tests, full-suite]
    runs-on: ubuntu-latest
    if: always()
    
    steps:
      - name: Check overall status
        run: |
          if [ "${{ needs.critical-tests.result }}" == "failure" ] || \
             [ "${{ needs.full-suite.result }}" == "failure" ]; then
            echo "Tests failed"
            exit 1
          fi
          echo "All tests passed"
```

---

**Setup Time:** ~15 minutes  
**Maintenance:** Minimal (update dependencies monthly)  
**Status:** Production Ready
