#!/bin/bash

# OGK Environment Verification Script
# Run before any test to ensure infrastructure is ready
# Usage: bash scripts/verify_env.sh

set -e

echo ""
echo "================================================"
echo "OGK CT Expert Navigator — Environment Check"
echo "================================================"
echo ""

# Track pass/fail
CHECKS_PASSED=0
CHECKS_FAILED=0

# Color codes
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m'

# Helper function for checks
check_pass() {
    local msg="$1"
    echo -e "${GREEN}✓${NC} $msg"
    ((CHECKS_PASSED++))
}

check_fail() {
    local msg="$1"
    echo -e "${RED}✗${NC} $msg"
    ((CHECKS_FAILED++))
}

check_warn() {
    local msg="$1"
    echo -e "${YELLOW}⚠${NC} $msg"
}

# ============================================================================
# 1. GIT STATE
# ============================================================================

echo "[1] Git State"
echo "---"

CURRENT_BRANCH=$(git branch --show-current 2>/dev/null || echo "ERROR")
CURRENT_COMMIT=$(git log --oneline -1 2>/dev/null | awk '{print $1}' || echo "ERROR")
COMMIT_MSG=$(git log --oneline -1 2>/dev/null | cut -d' ' -f2- || echo "")

if [ "$CURRENT_BRANCH" = "ERROR" ]; then
    check_fail "Not in a git repository"
else
    check_pass "Git repository: YES"
    check_pass "Current branch: $CURRENT_BRANCH"
    check_pass "Current commit: $CURRENT_COMMIT"
    [ -n "$COMMIT_MSG" ] && check_pass "Message: $COMMIT_MSG"
fi

echo ""

# ============================================================================
# 2. PACKAGE MANAGER
# ============================================================================

echo "[2] Package Manager"
echo "---"

if command -v npm &> /dev/null; then
    NPM_VERSION=$(npm --version)
    check_pass "npm installed: v$NPM_VERSION"
else
    check_fail "npm not found in PATH"
fi

if command -v node &> /dev/null; then
    NODE_VERSION=$(node --version)
    check_pass "Node.js installed: $NODE_VERSION"
else
    check_fail "Node.js not found in PATH"
fi

if command -v python3 &> /dev/null; then
    PY_VERSION=$(python3 --version)
    check_pass "Python3 installed: $PY_VERSION"
else
    check_fail "Python3 not found in PATH"
fi

echo ""

# ============================================================================
# 3. PROJECT DEPENDENCIES
# ============================================================================

echo "[3] Project Dependencies"
echo "---"

if [ -f "package.json" ]; then
    check_pass "package.json found"
else
    check_fail "package.json not found (wrong directory?)"
fi

if [ -f "pyproject.toml" ] || [ -f "requirements.txt" ] || [ -d "src" ]; then
    check_pass "Python project structure found"
else
    check_warn "Python project files not found"
fi

echo ""

# ============================================================================
# 4. TESTING INFRASTRUCTURE
# ============================================================================

echo "[4] Testing Infrastructure"
echo "---"

if [ -d "tests" ]; then
    check_pass "tests/ directory found"
    TEST_COUNT=$(find tests -name "*.spec.ts" 2>/dev/null | wc -l)
    [ "$TEST_COUNT" -gt 0 ] && check_pass "Test files found: $TEST_COUNT"
else
    check_fail "tests/ directory not found"
fi

if command -v npx &> /dev/null; then
    check_pass "npx available (npm package runner)"

    # Check if Playwright is installed
    if npm list @playwright/test &> /dev/null 2>&1; then
        PW_VERSION=$(npm list @playwright/test 2>/dev/null | grep "@playwright/test" | head -1 | awk '{print $2}' || echo "unknown")
        check_pass "Playwright installed: $PW_VERSION"
    else
        check_warn "Playwright not installed (run: npm install)"
    fi
else
    check_fail "npx not available"
fi

echo ""

# ============================================================================
# 5. PORT AVAILABILITY
# ============================================================================

echo "[5] Port Availability"
echo "---"

# Check if ports are available
PORT_8000_FREE=true
PORT_8080_FREE=true

if command -v lsof &> /dev/null; then
    if lsof -Pi :8000 -sTCP:LISTEN -t &> /dev/null; then
        PORT_8000_FREE=false
        check_warn "Port 8000 is in use (server may already be running)"
    else
        check_pass "Port 8000 is available"
    fi

    if lsof -Pi :8080 -sTCP:LISTEN -t &> /dev/null; then
        PORT_8080_FREE=false
        check_warn "Port 8080 is in use (server may already be running)"
    else
        check_pass "Port 8080 is available"
    fi
else
    check_warn "lsof not available (cannot check ports)"
fi

echo ""

# ============================================================================
# 6. SCRIPTS
# ============================================================================

echo "[6] Infrastructure Scripts"
echo "---"

REQUIRED_SCRIPTS=(
    "scripts/dev_reset.sh"
    "scripts/verify_env.sh"
    "scripts/run_visible_test.sh"
)

for script in "${REQUIRED_SCRIPTS[@]}"; do
    if [ -f "$script" ]; then
        check_pass "$script exists"
    else
        check_warn "$script not found (create with Phase 2 setup)"
    fi
done

echo ""

# ============================================================================
# 7. CONFIGURATION FILES
# ============================================================================

echo "[7] Configuration Files"
echo "---"

if [ -f "playwright.config.ts" ]; then
    check_pass "playwright.config.ts found"

    # Check for visible testing config
    if grep -q "headless: false" playwright.config.ts; then
        check_pass "Visible testing enabled (headless: false)"
    else
        check_warn "headless: false not found in playwright.config.ts"
    fi

    if grep -q "slowMo:" playwright.config.ts; then
        check_pass "slowMo configured"
    else
        check_warn "slowMo not found in playwright.config.ts"
    fi
else
    check_fail "playwright.config.ts not found"
fi

if [ -f "CLAUDE.md" ]; then
    check_pass "CLAUDE.md (project rules) exists"
else
    check_warn "CLAUDE.md not found (create with Phase 1 setup)"
fi

if [ -f "AGENTS.md" ]; then
    check_pass "AGENTS.md (agent restrictions) exists"
else
    check_warn "AGENTS.md not found (create with Phase 1 setup)"
fi

echo ""

# ============================================================================
# SUMMARY
# ============================================================================

echo "================================================"
echo "Summary"
echo "================================================"
echo ""
echo -e "Checks passed: ${GREEN}$CHECKS_PASSED${NC}"
echo -e "Checks failed: ${RED}$CHECKS_FAILED${NC}"
echo ""

if [ $CHECKS_FAILED -eq 0 ]; then
    echo -e "${GREEN}✓ Environment is ready for testing${NC}"
    echo ""
    echo "Next steps:"
    echo "  1. Start servers in visible terminals:"
    echo "     Terminal 1: python -m uvicorn src.api.main:app --host 0.0.0.0 --port 8000"
    echo "     Terminal 2: python3 -m http.server 8080 --directory frontend"
    echo ""
    echo "  2. Run a visible test:"
    echo "     bash scripts/run_visible_test.sh tests/e2e/test-name.spec.ts"
    echo ""
    exit 0
else
    echo -e "${RED}✗ Environment check failed${NC}"
    echo ""
    echo "Failures above need attention before testing."
    echo "Install missing dependencies or create missing files."
    echo ""
    exit 1
fi
