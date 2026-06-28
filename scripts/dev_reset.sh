#!/bin/bash

# OGK Development Server Reset
# Kills old servers and provides instructions for starting new visible ones
# Usage: bash scripts/dev_reset.sh
#
# IMPORTANT: This script does NOT start servers in background.
# It only cleans up old processes and shows you how to start visible servers.

set -e

echo ""
echo "================================================"
echo "OGK Development Server Reset"
echo "================================================"
echo ""

# Color codes
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m'

# ============================================================================
# 1. KILL OLD PROCESSES
# ============================================================================

echo "[1] Cleaning up old processes..."
echo "---"

KILLED_COUNT=0

# Kill uvicorn processes
if pgrep -f "uvicorn src.api.main:app" > /dev/null 2>&1; then
    echo "Found old uvicorn process(es), killing..."
    pkill -f "uvicorn src.api.main:app" || true
    ((KILLED_COUNT++))
fi

# Kill http.server processes
if pgrep -f "http.server 8080" > /dev/null 2>&1; then
    echo "Found old http.server process(es), killing..."
    pkill -f "http.server 8080" || true
    ((KILLED_COUNT++))
fi

# Force kill any remaining processes on ports (as last resort)
if command -v lsof &> /dev/null; then
    if lsof -Pi :8000 -sTCP:LISTEN -t &> /dev/null 2>&1; then
        echo "Force killing process on port 8000..."
        lsof -ti :8000 | xargs kill -9 2>/dev/null || true
        ((KILLED_COUNT++))
    fi

    if lsof -Pi :8080 -sTCP:LISTEN -t &> /dev/null 2>&1; then
        echo "Force killing process on port 8080..."
        lsof -ti :8080 | xargs kill -9 2>/dev/null || true
        ((KILLED_COUNT++))
    fi
fi

sleep 2

if [ $KILLED_COUNT -gt 0 ]; then
    echo -e "${GREEN}✓ Killed $KILLED_COUNT old process(es)${NC}"
else
    echo -e "${GREEN}✓ No old processes found${NC}"
fi

echo ""

# ============================================================================
# 2. VERIFY PORTS ARE FREE
# ============================================================================

echo "[2] Verifying ports are available..."
echo "---"

PORTS_READY=true

if command -v lsof &> /dev/null; then
    if lsof -Pi :8000 -sTCP:LISTEN -t &> /dev/null 2>&1; then
        echo -e "${RED}✗ Port 8000 is still in use${NC}"
        PORTS_READY=false
    else
        echo -e "${GREEN}✓ Port 8000 is free${NC}"
    fi

    if lsof -Pi :8080 -sTCP:LISTEN -t &> /dev/null 2>&1; then
        echo -e "${RED}✗ Port 8080 is still in use${NC}"
        PORTS_READY=false
    else
        echo -e "${GREEN}✓ Port 8080 is free${NC}"
    fi
else
    echo -e "${YELLOW}⚠ Cannot verify ports (lsof not available)${NC}"
fi

echo ""

if [ "$PORTS_READY" = false ]; then
    echo -e "${RED}ERROR: Ports are still in use${NC}"
    echo "Try: pkill -9 python3; sleep 2"
    exit 1
fi

# ============================================================================
# 3. PRINT STARTUP INSTRUCTIONS
# ============================================================================

echo -e "${GREEN}✓ Ready to start servers${NC}"
echo ""
echo "================================================"
echo "NEXT: Start servers in VISIBLE terminal windows"
echo "================================================"
echo ""
echo "Do NOT use background processes (&), nohup, or redirects."
echo "Servers must be visible and show startup messages."
echo ""
echo -e "${GREEN}Terminal 1: Backend${NC}"
echo "---"
echo "cd ~/Projects/OGK-CT-Expert-Navigator"
echo "python -m uvicorn src.api.main:app --host 0.0.0.0 --port 8000"
echo ""
echo "Wait for: Uvicorn running on http://0.0.0.0:8000"
echo ""
echo -e "${GREEN}Terminal 2: Frontend${NC}"
echo "---"
echo "cd ~/Projects/OGK-CT-Expert-Navigator"
echo "python3 -m http.server 8080 --directory frontend"
echo ""
echo "Wait for: Serving HTTP on :: port 8080"
echo ""
echo "================================================"
echo "After servers are running:"
echo "================================================"
echo ""
echo "Run: bash scripts/verify_env.sh"
echo "Then: bash scripts/run_visible_test.sh tests/e2e/test.spec.ts"
echo ""
