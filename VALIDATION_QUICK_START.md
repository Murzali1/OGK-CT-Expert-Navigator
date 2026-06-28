# Autonomous Validation — Quick Start Guide

**Doctor: Execute this ONE command to validate the entire system.**

---

## Execute Validation

```bash
bash scripts/run_autonomous_validation.sh
```

That's it. No manual server setup. No monitoring. No false reports.

---

## What Happens

1. **Environment starts** (auto_test_manager.sh)
   - Backend: `http://0.0.0.0:8000`
   - Frontend: `http://localhost:8080`
   - Health checks run automatically

2. **Browser opens** (visible, you can see every click)
   - Headless: **false** (window visible)
   - SlowMo: **1500ms** (1.5 second pause per action)
   - Screenshots & videos recorded automatically

3. **Tests run** (5 core validation tests)
   - Single diagnostic
   - Multitrack (Add Another Finding)
   - Multitrack isolation (no cross-contamination)
   - Fresh load
   - Regression

4. **Report generated** (VALIDATION_SUMMARY.md)
   - Test results table
   - Pass/fail metrics
   - Links to all artifacts (videos, screenshots, traces)

---

## After Running: Review Results

### Option 1: Quick Summary
```bash
cat VALIDATION_SUMMARY.md
```

### Option 2: Full HTML Reports
```bash
# Open test reports in browser
open validation_results/*/report.html
```

### Option 3: Watch Video Recordings
```bash
# Each test has full video recording
open validation_results/*/artifacts/test-*.webm
```

### Option 4: Check Server Logs
```bash
# Backend startup log
tail -100 logs/backend.log

# Frontend startup log
tail -100 logs/frontend.log

# Environment report
cat logs/environment_report.txt
```

---

## Expected Output

```
════════════════════════════════════════════════════════════════
          AUTONOMOUS CLINICAL VALIDATION RUNNER
════════════════════════════════════════════════════════════════

[SECTION 2] Running environment manager...
✓ Backend started (PID: 12345)
✓ Frontend started (PID: 12346)
✓ Health checks passed
✓ Smoke test passed

[SECTION 3] Environment health verified
✓ Backend responding
✓ Frontend responding

[SECTION 6] Running validation tests with visible browser
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Test: Single diagnostic workflow
[Browser opens, you watch it execute...]
✓ PASSED

[Browser opens for next test...]
✓ PASSED

... (5 tests total)

════════════════════════════════════════════════════════════════
TOTAL TESTS:     5
PASSED:          5
FAILED:          0

TECHNICAL_VALIDATION_PASS ✅
════════════════════════════════════════════════════════════════
```

---

## Failure?

If a test fails:

1. **Check VALIDATION_SUMMARY.md** — Which test failed? What type of failure?

2. **Open HTML report** — Detailed test execution
   ```bash
   open validation_results/[test-name]/report.html
   ```

3. **Watch video** — Replay the exact moment of failure
   ```bash
   open validation_results/[test-name]/artifacts/test-*.webm
   ```

4. **Check logs** — Backend errors?
   ```bash
   tail -50 logs/backend.log
   ```

5. **Check traces** — Detailed execution timeline
   ```bash
   # Traces saved in validation_results/[test-name]/artifacts/
   ls -la validation_results/[test-name]/artifacts/
   ```

---

## Key Files

| File | Purpose |
|------|---------|
| `scripts/run_autonomous_validation.sh` | Main entry point (YOU RUN THIS) |
| `scripts/auto_test_manager.sh` | Environment orchestrator |
| `AUTONOMOUS_VALIDATION.md` | Full documentation |
| `VALIDATION_SUMMARY.md` | Generated report (after run) |
| `logs/backend.log` | Backend server log |
| `logs/frontend.log` | Frontend server log |
| `logs/environment_report.txt` | Environment verification report |
| `validation_results/` | All test artifacts (videos, screenshots, traces) |

---

## Mandatory Compliance

This workflow follows **CLAUDE.md § Mandatory Visible Testing Discipline:**

✅ Servers run in visible terminal windows (captured in logs)
✅ Playwright runs with headless: false (browser visible)
✅ SlowMo set to 1500ms (Doctor sees every click)
✅ All test interactions recorded (video + screenshots)
✅ No PASS without visible proof (all artifacts generated)

---

## Troubleshooting

### "I see 'Environment manager failed'"
Check logs:
```bash
tail -50 logs/backend.log
tail -50 logs/frontend.log
```

### "Browser didn't open"
Verify Playwright is installed:
```bash
npx playwright install
npx playwright --version
```

### "I want to run just one test"
Use Playwright directly:
```bash
npx playwright test tests/e2e/a001_single_diagnostic.spec.ts --headed
```

### "Video files are huge"
Expected behavior. Full test recordings with 1500ms slowMo per action.
Size: ~50-200MB per test.

### "I want to skip environment setup"
Not recommended. Environmental issues are easy to miss.
But if needed, use Playwright directly:
```bash
npx playwright test tests/e2e/a001_single_diagnostic.spec.ts --headed
```

---

## That's It

```bash
bash scripts/run_autonomous_validation.sh
```

Wait for completion → Review results → Done.

No manual infrastructure. No false reports. No hidden servers.
