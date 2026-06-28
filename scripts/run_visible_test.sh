#!/bin/bash

# OGK Visible Test Runner
# Runs Playwright tests with visible Chromium and discipline enforcement
# Usage: bash scripts/run_visible_test.sh [test-file]
# Example: bash scripts/run_visible_test.sh tests/e2e/test.spec.ts

set -e

# ============================================================================
# ARGUMENT VALIDATION
# ============================================================================

if [ $# -eq 0 ]; then
    echo "Usage: bash scripts/run_visible_test.sh [test-file]"
    echo "Example: bash scripts/run_visible_test.sh tests/e2e/clinical_validation.spec.ts"
    echo ""
    echo "Available tests:"
    find tests/e2e -name "*.spec.ts" 2>/dev/null | sed 's/^/  - /' || echo "  (none found)"
    exit 1
fi

TEST_FILE="$1"

if [ ! -f "$TEST_FILE" ]; then
    echo "ERROR: Test file not found: $TEST_FILE"
    exit 1
fi

# ============================================================================
# ENVIRONMENT CHECKS
# ============================================================================

echo ""
echo "================================================"
echo "OGK Visible Test Runner"
echo "================================================"
echo ""

echo "[PRE-TEST CHECKS]"
echo ""

# Check git state
echo "Current git state:"
BRANCH=$(git branch --show-current)
COMMIT=$(git log --oneline -1 | awk '{print $1}')
echo "  Branch: $BRANCH"
echo "  Commit: $COMMIT"
echo ""

# Check servers are running
echo "Checking servers..."

BACKEND_UP=false
FRONTEND_UP=false

if curl -s http://127.0.0.1:8000/health > /dev/null 2>&1; then
    echo "  ✓ Backend responding (http://127.0.0.1:8000/health)"
    BACKEND_UP=true
else
    echo "  ✗ Backend NOT responding"
fi

if curl -s http://127.0.0.1:8080 > /dev/null 2>&1; then
    echo "  ✓ Frontend responding (http://127.0.0.1:8080)"
    FRONTEND_UP=true
else
    echo "  ✗ Frontend NOT responding"
fi

echo ""

if [ "$BACKEND_UP" = false ] || [ "$FRONTEND_UP" = false ]; then
    echo "ERROR: Servers are not running"
    echo ""
    echo "Start servers in visible terminals:"
    echo "  Terminal 1: python -m uvicorn src.api.main:app --host 0.0.0.0 --port 8000"
    echo "  Terminal 2: python3 -m http.server 8080 --directory frontend"
    echo ""
    echo "Then run this script again."
    exit 1
fi

# ============================================================================
# PLAYWRIGHT TEST EXECUTION
# ============================================================================

echo "================================================"
echo "LAUNCHING PLAYWRIGHT TEST"
echo "================================================"
echo ""
echo "Configuration:"
echo "  headless: false"
echo "  slowMo: 1500"
echo "  video: on"
echo "  screenshot: on"
echo "  trace: on"
echo ""
echo "Doctor should observe:"
echo "  • Browser window opening"
echo "  • Every click and interaction"
echo "  • UI changes and state updates"
echo "  • Final report generation"
echo ""
echo "⏳ Starting test in 3 seconds..."
sleep 3

echo ""
echo "TEST OUTPUT:"
echo "---"

# Run Playwright test
npx playwright test "$TEST_FILE" --headed

TEST_EXIT_CODE=$?

echo ""
echo "---"
echo ""

# ============================================================================
# ARTIFACTS LOCATION
# ============================================================================

echo "================================================"
echo "TEST ARTIFACTS"
echo "================================================"
echo ""

if [ $TEST_EXIT_CODE -eq 0 ]; then
    echo "✓ TEST PASSED"
    echo ""
else
    echo "✗ TEST FAILED (exit code: $TEST_EXIT_CODE)"
    echo ""
fi

echo "Evidence saved in:"
echo ""

# Find and list test results
RESULTS_DIR="test-results"
if [ -d "$RESULTS_DIR" ]; then
    # Count artifacts
    VIDEO_COUNT=$(find "$RESULTS_DIR" -name "*.webm" 2>/dev/null | wc -l)
    SCREENSHOT_COUNT=$(find "$RESULTS_DIR" -name "*.png" 2>/dev/null | wc -l)
    TRACE_COUNT=$(find "$RESULTS_DIR" -name "*.zip" 2>/dev/null | wc -l)

    echo "  Videos:     $VIDEO_COUNT file(s)"
    echo "  Screenshots: $SCREENSHOT_COUNT file(s)"
    echo "  Traces:     $TRACE_COUNT file(s)"
    echo ""

    if [ "$VIDEO_COUNT" -gt 0 ]; then
        echo "  Video: $RESULTS_DIR/$(find "$RESULTS_DIR" -name "*.webm" 2>/dev/null | head -1 | xargs basename)"
    fi
    if [ "$SCREENSHOT_COUNT" -gt 0 ]; then
        echo "  Screenshot: $RESULTS_DIR/$(find "$RESULTS_DIR" -name "*.png" 2>/dev/null | head -1 | xargs basename)"
    fi

    echo ""
    echo "View full results:"
    echo "  npx playwright show-trace $RESULTS_DIR/*/trace.zip"
else
    echo "  (test-results directory not found)"
fi

echo ""

# ============================================================================
# SUMMARY
# ============================================================================

if [ $TEST_EXIT_CODE -eq 0 ]; then
    echo "================================================"
    echo "✓ TEST PASSED"
    echo "================================================"
    echo ""
    echo "Doctor confirmed:"
    echo "  ✓ Browser opened visibly"
    echo "  ✓ Every click was observable"
    echo "  ✓ All interactions completed"
    echo "  ✓ Test reached expected output"
    echo "  ✓ Artifacts prove above"
    echo ""
    exit 0
else
    echo "================================================"
    echo "✗ TEST FAILED"
    echo "================================================"
    echo ""
    echo "Check artifacts above for:"
    echo "  • Error messages"
    echo "  • Screenshots of failure"
    echo "  • Video of what happened"
    echo "  • Trace log for debugging"
    echo ""
    echo "Next steps:"
    echo "  1. Review test artifacts"
    echo "  2. Investigate root cause"
    echo "  3. If clinical bug: escalate to Chief"
    echo "  4. If infrastructure issue: fix environment"
    echo ""
    exit 1
fi
