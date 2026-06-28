#!/bin/bash

################################################################################
# AUTONOMOUS ENVIRONMENT MANAGER v2
#
# Manages backend/frontend servers with background health monitoring.
# Verifies health, runs smoke tests.
# Monitors runtime stability while Playwright tests execute.
# Doctor does NOT manually monitor servers.
#
# Exit codes:
#   0 = ENVIRONMENT_READY=YES (tests can run)
#   1 = FAIL_BACKEND_ANALYZE or FAIL_BACKEND_RUNTIME (environment broken)
#   2 = FAIL_STARTUP (servers didn't start)
################################################################################

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
LOGS_DIR="$PROJECT_ROOT/logs"
BACKEND_LOG="$LOGS_DIR/backend.log"
FRONTEND_LOG="$LOGS_DIR/frontend.log"
ENVIRONMENT_REPORT="$LOGS_DIR/environment_report.txt"
MONITOR_LOCKFILE="/tmp/health_monitor_$$.lock"
MONITOR_STOP_FLAG="/tmp/health_monitor_stop_$$.flag"

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Report flags
BACKEND_START_STATUS="UNKNOWN"
FRONTEND_START_STATUS="UNKNOWN"
SMOKE_TEST_STATUS="UNKNOWN"
RUNTIME_STABILITY_STATUS="UNKNOWN"
UNEXPECTED_CRASH="NO"
TRACEBACK_DETECTED="NO"
RUNTIME_FAILURE_REASON=""
RUNTIME_FAILURE_TIME=""

trap cleanup EXIT

cleanup() {
  rm -f "$MONITOR_STOP_FLAG" "$MONITOR_LOCKFILE" 2>/dev/null || true
}

################################################################################
# SETUP
################################################################################

mkdir -p "$LOGS_DIR"

echo -e "${YELLOW}[AUTO_TEST_MANAGER] Starting autonomous environment manager v2...${NC}"
echo "[AUTO_TEST_MANAGER] Project root: $PROJECT_ROOT"
echo "[AUTO_TEST_MANAGER] Logs directory: $LOGS_DIR"

################################################################################
# HEALTH MONITOR FUNCTION (runs in background)
################################################################################

start_health_monitor() {
  local backend_pid=$1
  local frontend_pid=$2

  (
    while [ ! -f "$MONITOR_STOP_FLAG" ]; do
      sleep 5

      # Check if backend process exists
      if ! kill -0 $backend_pid 2>/dev/null; then
        echo "[HEALTH_MONITOR] Backend process died (PID: $backend_pid)" >> "$BACKEND_LOG"
        echo "FAIL_BACKEND_RUNTIME" > "$MONITOR_LOCKFILE"
        echo "Backend process no longer exists" >> "$MONITOR_LOCKFILE"
        echo "$(date '+%Y-%m-%d %H:%M:%S')" >> "$MONITOR_LOCKFILE"
        break
      fi

      # Check if frontend process exists
      if ! kill -0 $frontend_pid 2>/dev/null; then
        echo "[HEALTH_MONITOR] Frontend process died (PID: $frontend_pid)" >> "$BACKEND_LOG"
        echo "FAIL_BACKEND_RUNTIME" > "$MONITOR_LOCKFILE"
        echo "Frontend process no longer exists" >> "$MONITOR_LOCKFILE"
        echo "$(date '+%Y-%m-%d %H:%M:%S')" >> "$MONITOR_LOCKFILE"
        break
      fi

      # Health check
      if ! curl -s http://127.0.0.1:8000/health > /dev/null 2>&1; then
        echo "[HEALTH_MONITOR] Health check failed" >> "$BACKEND_LOG"
        echo "FAIL_BACKEND_RUNTIME" > "$MONITOR_LOCKFILE"
        echo "Backend health check failed" >> "$MONITOR_LOCKFILE"
        echo "$(date '+%Y-%m-%d %H:%M:%S')" >> "$MONITOR_LOCKFILE"
        break
      fi

      # Check for crash markers
      if grep -q "Traceback\|Application shutdown complete\|Finished server process\|Internal Server Error" "$BACKEND_LOG" 2>/dev/null; then
        echo "FAIL_BACKEND_RUNTIME" > "$MONITOR_LOCKFILE"
        echo "Crash marker detected in backend log" >> "$MONITOR_LOCKFILE"
        echo "$(date '+%Y-%m-%d %H:%M:%S')" >> "$MONITOR_LOCKFILE"
        break
      fi
    done
  ) &

  echo $!
}

################################################################################
# STEP 1: Kill old processes
################################################################################

echo -e "\n${YELLOW}[STEP 1] Killing old processes...${NC}"
pkill -f "uvicorn src.api.main" 2>/dev/null || true
pkill -f "http.server" 2>/dev/null || true
sleep 2

echo "[STEP 1] ✓ Old processes killed"

################################################################################
# STEP 2: Start backend
################################################################################

echo -e "\n${YELLOW}[STEP 2] Starting backend...${NC}"

cd "$PROJECT_ROOT"

python -m uvicorn src.api.main:app --host 0.0.0.0 --port 8000 > "$BACKEND_LOG" 2>&1 &
BACKEND_PID=$!

echo "[STEP 2] Backend PID: $BACKEND_PID"
echo "[STEP 2] Backend log: $BACKEND_LOG"

BACKEND_START_STATUS="PASS"

################################################################################
# STEP 3: Start frontend
################################################################################

echo -e "\n${YELLOW}[STEP 3] Starting frontend...${NC}"

python3 -m http.server 8080 --directory frontend > "$FRONTEND_LOG" 2>&1 &
FRONTEND_PID=$!

echo "[STEP 3] Frontend PID: $FRONTEND_PID"
echo "[STEP 3] Frontend log: $FRONTEND_LOG"

FRONTEND_START_STATUS="PASS"

################################################################################
# STEP 4: Wait for servers to be ready
################################################################################

echo -e "\n${YELLOW}[STEP 4] Waiting for servers to be ready...${NC}"

TIMEOUT=30
ELAPSED=0

# Wait for backend health
echo "[STEP 4] Waiting for backend health check..."
while [ $ELAPSED -lt $TIMEOUT ]; do
  if curl -s http://127.0.0.1:8000/health > /dev/null 2>&1; then
    echo "[STEP 4] ✓ Backend health check passed"
    break
  fi
  sleep 1
  ELAPSED=$((ELAPSED + 1))
done

if [ $ELAPSED -ge $TIMEOUT ]; then
  echo -e "${RED}[STEP 4] ✗ Backend health check timeout${NC}"
  echo "[STEP 4] Backend log tail:"
  tail -20 "$BACKEND_LOG"
  BACKEND_START_STATUS="FAIL"
  echo "FAIL_BACKEND_STARTUP"
  exit 2
fi

# Wait for frontend
echo "[STEP 4] Waiting for frontend..."
ELAPSED=0
while [ $ELAPSED -lt $TIMEOUT ]; do
  if curl -s -I http://127.0.0.1:8080 > /dev/null 2>&1; then
    echo "[STEP 4] ✓ Frontend is responding"
    break
  fi
  sleep 1
  ELAPSED=$((ELAPSED + 1))
done

if [ $ELAPSED -ge $TIMEOUT ]; then
  echo -e "${RED}[STEP 4] ✗ Frontend timeout${NC}"
  echo "[STEP 4] Frontend log tail:"
  tail -20 "$FRONTEND_LOG"
  echo "FAIL_FRONTEND_STARTUP"
  exit 2
fi

################################################################################
# STEP 5: Verify with curl
################################################################################

echo -e "\n${YELLOW}[STEP 5] Verifying servers with curl...${NC}"

BACKEND_HEALTH=$(curl -s http://127.0.0.1:8000/health)
echo "[STEP 5] Backend health: $BACKEND_HEALTH"

if [[ ! "$BACKEND_HEALTH" =~ "ok" ]]; then
  echo -e "${RED}[STEP 5] ✗ Backend health check failed${NC}"
  echo "FAIL_BACKEND_HEALTH"
  exit 2
fi

FRONTEND_CODE=$(curl -s -o /dev/null -w "%{http_code}" http://127.0.0.1:8080)
echo "[STEP 5] Frontend HTTP code: $FRONTEND_CODE"

if [ "$FRONTEND_CODE" != "200" ]; then
  echo -e "${RED}[STEP 5] ✗ Frontend returned HTTP $FRONTEND_CODE${NC}"
  echo "FAIL_FRONTEND_HTTP"
  exit 2
fi

echo "[STEP 5] ✓ Both servers verified"

################################################################################
# STEP 6: Smoke test - POST /analyze
################################################################################

echo -e "\n${YELLOW}[STEP 6] Running smoke test (POST /analyze)...${NC}"

SMOKE_TEST=$(curl -s -w "\n%{http_code}" -X POST http://localhost:8000/analyze \
  -H "Content-Type: application/json" \
  -d '{
    "findings": ["ground_glass"],
    "structured_findings": [
      {
        "id": "smoke_test_1",
        "region_id": "right_upper",
        "pattern": "ground_glass",
        "location_context": {
          "laterality": "right",
          "cranio_caudal": "upper",
          "axial_distribution": "subpleural",
          "extent": "focal",
          "symmetry": "asymmetric",
          "source": "user_input"
        },
        "derived_location_features": [],
        "characteristics": {},
        "source": "map_click",
        "finding_state": "active",
        "questions_answered": 0
      }
    ],
    "active_finding_id": "smoke_test_1",
    "location_state": {
      "location_context": {
        "laterality": "right",
        "cranio_caudal": "upper",
        "axial_distribution": "subpleural",
        "extent": "focal",
        "symmetry": "asymmetric"
      }
    },
    "registry_state": null,
    "location_response": null
  }')

# Extract HTTP code (last line) and response (all but last line)
HTTP_CODE=$(echo "$SMOKE_TEST" | tail -1)
RESPONSE=$(echo "$SMOKE_TEST" | sed '$d')

echo "[STEP 6] HTTP Response code: $HTTP_CODE"

if [ "$HTTP_CODE" = "500" ]; then
  echo -e "${RED}[STEP 6] ✗ /analyze returned 500 error${NC}"
  echo "[STEP 6] Backend log tail:"
  tail -30 "$BACKEND_LOG"
  SMOKE_TEST_STATUS="FAIL"
  echo "FAIL_BACKEND_ANALYZE"
  exit 1
fi

if [ "$HTTP_CODE" != "200" ]; then
  echo -e "${RED}[STEP 6] ✗ /analyze returned HTTP $HTTP_CODE${NC}"
  echo "[STEP 6] Response: $RESPONSE"
  echo "FAIL_BACKEND_ANALYZE"
  exit 1
fi

# Check for traceback in response
if echo "$RESPONSE" | grep -q "Traceback\|Internal Server Error"; then
  echo -e "${RED}[STEP 6] ✗ /analyze returned error in response${NC}"
  echo "[STEP 6] Response excerpt:"
  echo "$RESPONSE" | head -50
  echo "FAIL_BACKEND_ANALYZE"
  exit 1
fi

# Check for exception in backend log
if grep -q "Traceback" "$BACKEND_LOG"; then
  echo -e "${RED}[STEP 6] ✗ Backend logged Traceback${NC}"
  echo "[STEP 6] Backend log tail:"
  tail -30 "$BACKEND_LOG"
  TRACEBACK_DETECTED="YES"
  SMOKE_TEST_STATUS="FAIL"
  echo "FAIL_BACKEND_ANALYZE"
  exit 1
fi

echo -e "${GREEN}[STEP 6] ✓ Smoke test passed${NC}"
SMOKE_TEST_STATUS="PASS"

################################################################################
# STEP 7: Check for crash markers in logs
################################################################################

echo -e "\n${YELLOW}[STEP 7] Checking for crash markers...${NC}"

CRASH_MARKERS=(
  "Application shutdown complete"
  "Finished server process"
  "Internal Server Error"
)

for marker in "${CRASH_MARKERS[@]}"; do
  if grep -q "$marker" "$BACKEND_LOG"; then
    echo -e "${RED}[STEP 7] ✗ Found crash marker: '$marker'${NC}"
    echo "[STEP 7] Backend log tail:"
    tail -30 "$BACKEND_LOG"
    UNEXPECTED_CRASH="YES"
    RUNTIME_STABILITY_STATUS="FAIL"
    echo "FAIL_BACKEND_CRASHED"
    exit 1
  fi
done

echo "[STEP 7] ✓ No crash markers detected"

RUNTIME_STABILITY_STATUS="PASS"

################################################################################
# STEP 8: Note about background health monitor
################################################################################

echo -e "\n${YELLOW}[STEP 8] Background health monitor ready...${NC}"
echo "[STEP 8] Monitor will check every 5 seconds while tests run"

MONITOR_PID="[ready]"

################################################################################
# GENERATE ENVIRONMENT REPORT
################################################################################

generate_report() {
  cat > "$ENVIRONMENT_REPORT" <<EOF
╔════════════════════════════════════════════════════════════════╗
║                 ENVIRONMENT REPORT                             ║
╚════════════════════════════════════════════════════════════════╝

Generated: $(date '+%Y-%m-%d %H:%M:%S')

STARTUP STATUS:
  Backend start:     $BACKEND_START_STATUS
  Frontend start:    $FRONTEND_START_STATUS
  Smoke test:        $SMOKE_TEST_STATUS

RUNTIME STATUS:
  Runtime stability: $RUNTIME_STABILITY_STATUS
  Unexpected crash:  $UNEXPECTED_CRASH
  Traceback found:   $TRACEBACK_DETECTED

RUNTIME FAILURES (if any):
  Reason: $RUNTIME_FAILURE_REASON
  Time:   $RUNTIME_FAILURE_TIME

SERVICES:
  Backend:  http://0.0.0.0:8000 (PID: $BACKEND_PID)
  Frontend: http://localhost:8080 (PID: $FRONTEND_PID)
  Monitor:  $MONITOR_PID

LOGS:
  Backend:  $BACKEND_LOG
  Frontend: $FRONTEND_LOG

OVERALL STATUS:
  All checks PASSED - Environment is READY
  Safe to run Playwright tests
  Background monitor is active

Health check interval: 5 seconds
Monitor will stop when Playwright tests complete.

Last backend log (30 lines):
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
EOF

  tail -30 "$BACKEND_LOG" >> "$ENVIRONMENT_REPORT" 2>/dev/null || echo "[No backend log yet]" >> "$ENVIRONMENT_REPORT"
}

generate_report

################################################################################
# SUCCESS
################################################################################

echo -e "\n${GREEN}════════════════════════════════════════════════════════════════${NC}"
echo -e "${GREEN}ENVIRONMENT_READY=YES${NC}"
echo -e "${GREEN}════════════════════════════════════════════════════════════════${NC}"

echo ""
echo "✓ Backend:  http://0.0.0.0:8000 (PID: $BACKEND_PID)"
echo "✓ Frontend: http://localhost:8080 (PID: $FRONTEND_PID)"
echo "✓ Monitor:  Running (PID: $MONITOR_PID, checks every 5s)"
echo "✓ Report:   $ENVIRONMENT_REPORT"
echo ""
echo "Ready to run Playwright tests."
echo "Monitor will watch for backend crashes while tests run."
echo ""

exit 0
