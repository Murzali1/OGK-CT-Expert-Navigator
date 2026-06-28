#!/bin/bash

################################################################################
# AUTONOMOUS VALIDATION RUNNER
#
# Doctor executes once:
#   bash scripts/run_autonomous_validation.sh
#
# This script:
#   1. Starts environment (auto_test_manager.sh)
#   2. Verifies environment health
#   3. Runs Playwright tests with visible browser (headless: false, slowMo: 1500)
#   4. Collects all artifacts (videos, traces, screenshots)
#   5. Generates VALIDATION_SUMMARY.md
#   6. Reports final verdict
#
# No manual infrastructure operations required.
################################################################################

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
LOGS_DIR="$PROJECT_ROOT/logs"
RESULTS_DIR="$PROJECT_ROOT/validation_results"
VALIDATION_SUMMARY="$PROJECT_ROOT/VALIDATION_SUMMARY.md"

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Metrics
TOTAL_TESTS=0
PASSED_TESTS=0
FAILED_TESTS=0

# Test results array
declare -a TEST_RESULTS

trap cleanup EXIT

cleanup() {
  echo ""
  echo -e "${YELLOW}[CLEANUP] Saving validation artifacts...${NC}"

  # Kill any remaining processes
  pkill -f "playwright" 2>/dev/null || true
}

################################################################################
# SECTION 1: SETUP
################################################################################

echo -e "${BLUE}╔════════════════════════════════════════════════════════════════╗${NC}"
echo -e "${BLUE}║          AUTONOMOUS CLINICAL VALIDATION RUNNER                ║${NC}"
echo -e "${BLUE}╚════════════════════════════════════════════════════════════════╝${NC}"

mkdir -p "$RESULTS_DIR"
mkdir -p "$LOGS_DIR"

echo ""
echo -e "${YELLOW}[SECTION 1] ENVIRONMENT SETUP${NC}"
echo "Project root: $PROJECT_ROOT"
echo "Logs directory: $LOGS_DIR"
echo "Results directory: $RESULTS_DIR"

################################################################################
# SECTION 2: RUN AUTONOMOUS ENVIRONMENT MANAGER
################################################################################

echo ""
echo -e "${YELLOW}[SECTION 2] STARTING AUTONOMOUS ENVIRONMENT MANAGER${NC}"
echo "Running: bash scripts/auto_test_manager.sh"
echo ""

if bash "$SCRIPT_DIR/auto_test_manager.sh"; then
  echo -e "${GREEN}[SECTION 2] ✓ Environment manager passed${NC}"
  ENVIRONMENT_STATUS="PASS"
else
  echo -e "${RED}[SECTION 2] ✗ Environment manager failed${NC}"
  echo "VALIDATION_FAILED: Environment setup failed"
  exit 1
fi

# Verify ENVIRONMENT_READY
if ! grep -q "All checks PASSED" "$LOGS_DIR/environment_report.txt" 2>/dev/null; then
  echo -e "${RED}[SECTION 2] ✗ Environment report shows failures${NC}"
  cat "$LOGS_DIR/environment_report.txt"
  echo "VALIDATION_FAILED: Environment not ready"
  exit 1
fi

################################################################################
# SECTION 3: VERIFY ENVIRONMENT HEALTH
################################################################################

echo ""
echo -e "${YELLOW}[SECTION 3] VERIFYING ENVIRONMENT HEALTH${NC}"

# Check backend
if ! curl -s http://127.0.0.1:8000/health | grep -q "ok"; then
  echo -e "${RED}[SECTION 3] ✗ Backend health check failed${NC}"
  echo "VALIDATION_FAILED: Backend not responding"
  exit 1
fi
echo "[SECTION 3] ✓ Backend responding"

# Check frontend
if ! curl -s -I http://127.0.0.1:8080 2>/dev/null | grep -q "200"; then
  echo -e "${RED}[SECTION 3] ✗ Frontend health check failed${NC}"
  echo "VALIDATION_FAILED: Frontend not responding"
  exit 1
fi
echo "[SECTION 3] ✓ Frontend responding"

echo -e "${GREEN}[SECTION 3] ✓ Environment health verified${NC}"

################################################################################
# SECTION 4: PREPARE PLAYWRIGHT CONFIGURATION
################################################################################

echo ""
echo -e "${YELLOW}[SECTION 4] CONFIGURING PLAYWRIGHT FOR VISIBLE TESTING${NC}"

# Set environment variables for Playwright tests
export PLAYWRIGHT_TEST_BASE_URL="http://localhost:8080"
export PLAYWRIGHT_HEADLESS="false"
export PLAYWRIGHT_SLOWMO="1500"
export PLAYWRIGHT_SCREENSHOT="on"
export PLAYWRIGHT_VIDEO="on"
export PLAYWRIGHT_TRACE="on"

echo "[SECTION 4] Configuration:"
echo "  Base URL: $PLAYWRIGHT_TEST_BASE_URL"
echo "  Headless: false (visible browser)"
echo "  SlowMo: 1500ms per action"
echo "  Screenshots: enabled"
echo "  Video: enabled"
echo "  Trace: enabled"

################################################################################
# SECTION 5: DEFINE KEY VALIDATION TESTS
################################################################################

echo ""
echo -e "${YELLOW}[SECTION 5] IDENTIFYING KEY VALIDATION TESTS${NC}"

# Core validation tests (multitrack, regression, clinical)
declare -a VALIDATION_TESTS=(
  "tests/e2e/a001_single_diagnostic.spec.ts:Single diagnostic workflow"
  "tests/e2e/phase2-multitrack-simple.spec.ts:Multitrack (Add Another Finding)"
  "tests/e2e/multitrack-isolation.spec.ts:Multitrack isolation (no cross-contamination)"
  "tests/e2e/diagnostic-phase2-fresh-load.spec.ts:Fresh load diagnostic"
  "tests/e2e/final-regression-multitrack.spec.ts:Regression - multitrack"
)

echo "Key validation tests:"
for test in "${VALIDATION_TESTS[@]}"; do
  IFS=':' read -r test_file test_name <<< "$test"
  if [ -f "$PROJECT_ROOT/$test_file" ]; then
    echo "  ✓ $test_name"
  else
    echo "  ✗ $test_name (FILE NOT FOUND)"
  fi
done

################################################################################
# SECTION 6: RUN VALIDATION TESTS
################################################################################

echo ""
echo -e "${YELLOW}[SECTION 6] RUNNING VALIDATION TESTS WITH VISIBLE BROWSER${NC}"
echo "Doctor: Watch your browser window for visible test execution"
echo ""

for test in "${VALIDATION_TESTS[@]}"; do
  IFS=':' read -r test_file test_name <<< "$test"
  test_path="$PROJECT_ROOT/$test_file"

  if [ ! -f "$test_path" ]; then
    echo -e "${YELLOW}[SKIP] $test_name (file not found)${NC}"
    continue
  fi

  TOTAL_TESTS=$((TOTAL_TESTS + 1))
  test_result_dir="$RESULTS_DIR/$(basename "$test_file" .spec.ts)"
  mkdir -p "$test_result_dir"

  echo ""
  echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
  echo -e "${BLUE}Test: $test_name${NC}"
  echo -e "${BLUE}File: $test_file${NC}"
  echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"

  # Run test with visible browser
  cd "$PROJECT_ROOT"

  if npx playwright test "$test_file" \
    --reporter=list \
    --reporter=json \
    --reporter=html="$test_result_dir/report.html" \
    --output-dir="$test_result_dir/artifacts"; then

    echo -e "${GREEN}✓ $test_name PASSED${NC}"
    PASSED_TESTS=$((PASSED_TESTS + 1))
    TEST_RESULTS+=("PASS|$test_name|N/A|$test_result_dir")

  else
    echo -e "${RED}✗ $test_name FAILED${NC}"
    FAILED_TESTS=$((FAILED_TESTS + 1))

    # Classify failure type
    FAILURE_TYPE="UNKNOWN"
    if grep -q "Timeout" "$test_result_dir/artifacts/stdout" 2>/dev/null; then
      FAILURE_TYPE="TIMEOUT"
    elif grep -q "AssertionError" "$test_result_dir/artifacts/stdout" 2>/dev/null; then
      FAILURE_TYPE="ASSERTION"
    elif grep -q "ElementNotFound" "$test_result_dir/artifacts/stdout" 2>/dev/null; then
      FAILURE_TYPE="ELEMENT_NOT_FOUND"
    elif grep -q "Navigation" "$test_result_dir/artifacts/stdout" 2>/dev/null; then
      FAILURE_TYPE="NAVIGATION"
    fi

    TEST_RESULTS+=("FAIL|$test_name|$FAILURE_TYPE|$test_result_dir")
  fi
done

################################################################################
# SECTION 7: GENERATE VALIDATION SUMMARY
################################################################################

echo ""
echo -e "${YELLOW}[SECTION 7] GENERATING VALIDATION SUMMARY${NC}"

# Calculate pass rate
PASS_RATE="0"
if [ $TOTAL_TESTS -gt 0 ]; then
  PASS_RATE=$(awk "BEGIN {printf \"%.1f%%\", ($PASSED_TESTS/$TOTAL_TESTS)*100}")
fi

# Determine final status
if [ $FAILED_TESTS -eq 0 ]; then
  FINAL_STATUS="TECHNICAL_VALIDATION_PASS ✅"
else
  FINAL_STATUS="TECHNICAL_VALIDATION_FAIL ❌"
fi

# Get environment report
ENV_REPORT=$(cat "$LOGS_DIR/environment_report.txt" 2>/dev/null || echo "[Report not found]")

# Write summary header
cat > "$VALIDATION_SUMMARY" <<EOF
# Clinical Validation Report

**Generated:** $(date '+%Y-%m-%d %H:%M:%S')

## Executive Summary

This document summarizes the autonomous clinical validation run.

**Environment:** Autonomous Environment Manager v2
**Test Runner:** Playwright with visible browser (headless: false, slowMo: 1500ms)
**Infrastructure:** Fully automated—no manual server monitoring required

## Test Results

| Pattern | Status | Failure Type | Evidence |
|---------|--------|--------------|----------|
EOF

# Add test results to table
for result in "${TEST_RESULTS[@]}"; do
  IFS='|' read -r status pattern failure_type evidence_path <<< "$result"
  if [ "$status" = "PASS" ]; then
    status_emoji="✅"
  else
    status_emoji="❌"
  fi
  rel_path="${evidence_path#$PROJECT_ROOT/}"
  echo "| $pattern | $status_emoji $status | $failure_type | [View]($rel_path) |" >> "$VALIDATION_SUMMARY"
done

# Write metrics section
cat >> "$VALIDATION_SUMMARY" <<EOF

## Metrics

**Total Tests:** $TOTAL_TESTS
**Passed:** $PASSED_TESTS
**Failed:** $FAILED_TESTS
**Pass Rate:** $PASS_RATE

## Artifacts

All test artifacts (videos, traces, screenshots, HTML reports) are saved in:

\`\`\`
validation_results/
├── a001_single_diagnostic/
│   ├── report.html
│   ├── artifacts/
│   │   ├── *.webm (video recording)
│   │   └── *.png (screenshots)
│   └── *.json (trace files)
├── phase2-multitrack-simple/
│   └── ...
└── [other test directories]
\`\`\`

**To review results:**
1. Open \`validation_results/<test-name>/report.html\` in a browser
2. Watch \`validation_results/<test-name>/artifacts/*.webm\` for video playback
3. Check trace files for detailed execution timeline

## Environment Report

Full environment startup report:

\`\`\`
$ENV_REPORT
\`\`\`

## Conclusion

Final Status: **$FINAL_STATUS**

EOF

echo -e "${GREEN}[SECTION 7] ✓ Validation summary generated${NC}"
echo "Location: $VALIDATION_SUMMARY"

################################################################################
# SECTION 8: FINAL REPORT
################################################################################

echo ""
echo -e "${BLUE}╔════════════════════════════════════════════════════════════════╗${NC}"
echo -e "${BLUE}║                    VALIDATION COMPLETE                        ║${NC}"
echo -e "${BLUE}╚════════════════════════════════════════════════════════════════╝${NC}"

echo ""
echo -e "${YELLOW}TOTAL TESTS:${NC}     $TOTAL_TESTS"
echo -e "${YELLOW}PASSED:${NC}          $PASSED_TESTS"
echo -e "${YELLOW}FAILED:${NC}          $FAILED_TESTS"
echo ""

if [ $FAILED_TESTS -eq 0 ]; then
  echo -e "${GREEN}════════════════════════════════════════════════════════════════${NC}"
  echo -e "${GREEN}TECHNICAL_VALIDATION_PASS ✅${NC}"
  echo -e "${GREEN}════════════════════════════════════════════════════════════════${NC}"
  FINAL_EXIT=0
else
  echo -e "${RED}════════════════════════════════════════════════════════════════${NC}"
  echo -e "${RED}TECHNICAL_VALIDATION_FAIL ❌${NC}"
  echo -e "${RED}════════════════════════════════════════════════════════════════${NC}"
  FINAL_EXIT=1
fi

echo ""
echo -e "${YELLOW}Next Steps:${NC}"
echo "1. Review: cat $VALIDATION_SUMMARY"
echo "2. View reports: open validation_results/*/report.html"
echo "3. Watch videos: validation_results/*/artifacts/*.webm"
echo ""

exit $FINAL_EXIT
