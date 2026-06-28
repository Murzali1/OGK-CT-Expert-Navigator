# Autonomous Clinical Validation Framework

**Status:** Production Ready  
**Last Updated:** 2026-06-28  
**Authority:** CLAUDE.md § Mandatory Visible Testing Discipline

---

## Quick Start

**Doctor executes once:**

```bash
bash scripts/run_autonomous_validation.sh
```

**That's it.** No manual server setup, no monitoring, no false reports.

---

## What This Script Does

### 1. Autonomous Environment Setup
- Kills old backend/frontend processes
- Starts fresh servers (backend on :8000, frontend on :8080)
- Waits for health checks (30-second timeout per service)
- Runs smoke test to verify `/analyze` endpoint works
- Generates environment report: `logs/environment_report.txt`

**Exit if environment fails.** No tests run without proof of infrastructure health.

### 2. Validates Environment Health
- Curl backend health endpoint: `http://127.0.0.1:8000/health`
- Curl frontend HTTP response: `http://127.0.0.1:8080`
- Checks backend log for crash markers (Traceback, shutdown, etc.)

**Exit if validation fails.** Environment breakage detected → STOP before tests.

### 3. Configures Playwright for Visible Testing
```
Headless:        false       (browser visible on screen)
SlowMo:          1500ms      (1.5 second pause per action)
Screenshots:     on          (captured automatically)
Video:           on          (full test recording in .webm)
Trace:           on          (detailed execution timeline)
```

Per CLAUDE.md mandatory rule: **Doctor must see every click.**

### 4. Runs Core Validation Tests
Key tests (multitrack, regression, clinical):

```
✓ a001_single_diagnostic.spec.ts
  → Single finding diagnostic workflow

✓ phase2-multitrack-simple.spec.ts
  → Add Another Finding: ground_glass → honeycombing

✓ multitrack-isolation.spec.ts
  → No cross-contamination between findings

✓ diagnostic-phase2-fresh-load.spec.ts
  → Fresh page load → complete workflow

✓ final-regression-multitrack.spec.ts
  → End-to-end multitrack regression
```

Each test runs with **visible browser** (headless: false).

### 5. Collects All Artifacts
For each test:
- **HTML report:** `validation_results/<test>/report.html`
- **Video recording:** `validation_results/<test>/artifacts/*.webm`
- **Screenshots:** `validation_results/<test>/artifacts/*.png`
- **Trace files:** `validation_results/<test>/artifacts/*.json`

Doctor can **replay every moment** of test execution.

### 6. Generates Validation Summary
**File:** `VALIDATION_SUMMARY.md`

Contains:
- Test results table (PASS/FAIL with failure type)
- Metrics (pass rate %, total/passed/failed)
- Links to all artifacts
- Full environment report
- Final verdict: `TECHNICAL_VALIDATION_PASS` or `TECHNICAL_VALIDATION_FAIL`

### 7. Reports Final Verdict

```
════════════════════════════════════════════════════════════════
TOTAL TESTS:     5
PASSED:          5
FAILED:          0

TECHNICAL_VALIDATION_PASS ✅
════════════════════════════════════════════════════════════════
```

---

## Execution Flow

```
┌─────────────────────────────────────────────┐
│ SECTION 1: Setup directories, logs          │
└────────────────────┬────────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────────┐
│ SECTION 2: Run auto_test_manager.sh         │
│  • Kill old processes                       │
│  • Start backend (uvicorn)                  │
│  • Start frontend (http.server)             │
│  • Verify health (curl checks)              │
│  • Run smoke test (/analyze)                │
│  • Check for crashes                        │
└────────────────────┬────────────────────────┘
                     │
              Did it pass?
              ┌────┴────┐
              │         │
             YES        NO
              │         │
              ▼         ▼
            OK    EXIT (FAIL_*)
              │
              ▼
┌─────────────────────────────────────────────┐
│ SECTION 3: Verify environment health        │
│  • Check backend /health endpoint           │
│  • Check frontend HTTP 200                  │
└────────────────────┬────────────────────────┘
                     │
              All checks pass?
              ┌────┴────┐
              │         │
             YES        NO
              │         │
              ▼         ▼
            OK    EXIT (FAIL)
              │
              ▼
┌─────────────────────────────────────────────┐
│ SECTION 4: Configure Playwright             │
│  • Set headless=false (visible)             │
│  • Set slowMo=1500ms (1.5 second pauses)    │
│  • Enable screenshots, video, trace         │
│  • Set base URL to localhost:8080           │
└────────────────────┬────────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────────┐
│ SECTION 5: Identify validation tests        │
│  • Locate *.spec.ts files                   │
│  • Check file existence                     │
│  • Build test list                          │
└────────────────────┬────────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────────┐
│ SECTION 6: Run validation tests             │
│                                             │
│  For each test:                             │
│    1. Execute: npx playwright test <file>  │
│    2. Capture: videos, traces, screenshots │
│    3. Save: results to validation_results/ │
│    4. Record: PASS or FAIL in array        │
│       - If FAIL: classify failure type     │
│                                             │
│  Doctor watches browser execute each test   │
└────────────────────┬────────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────────┐
│ SECTION 7: Generate validation summary      │
│  • Build results table (PASS/FAIL/type)    │
│  • Calculate metrics (pass %, counts)      │
│  • Include artifact links                  │
│  • Append environment report               │
│  • Write VALIDATION_SUMMARY.md             │
└────────────────────┬────────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────────┐
│ SECTION 8: Report final verdict             │
│                                             │
│  If FAILED_TESTS == 0:                     │
│    Print: TECHNICAL_VALIDATION_PASS ✅    │
│    Exit:  0                                │
│                                             │
│  Else:                                      │
│    Print: TECHNICAL_VALIDATION_FAIL ❌    │
│    Exit:  1                                │
└─────────────────────────────────────────────┘
```

---

## Environment Variables (Optional)

Override defaults by setting before running:

```bash
# Run with custom test base URL
export PLAYWRIGHT_TEST_BASE_URL="http://staging.example.com"
bash scripts/run_autonomous_validation.sh

# All environment variables:
PLAYWRIGHT_TEST_BASE_URL="http://localhost:8080"
PLAYWRIGHT_HEADLESS="false"
PLAYWRIGHT_SLOWMO="1500"
PLAYWRIGHT_SCREENSHOT="on"
PLAYWRIGHT_VIDEO="on"
PLAYWRIGHT_TRACE="on"
```

---

## After Running: Review Results

### 1. Read summary
```bash
cat VALIDATION_SUMMARY.md
```

### 2. Open HTML reports
```bash
# Each test has an HTML report
open validation_results/a001_single_diagnostic/report.html
open validation_results/phase2-multitrack-simple/report.html
open validation_results/multitrack-isolation/report.html
# ... etc
```

### 3. Watch video recordings
```bash
# Each test records full execution
open validation_results/a001_single_diagnostic/artifacts/test-1.webm
open validation_results/phase2-multitrack-simple/artifacts/test-1.webm
# ... etc
```

### 4. Check logs
```bash
# Full backend startup log
cat logs/backend.log | tail -100

# Full frontend startup log
cat logs/frontend.log | tail -100

# Environment report
cat logs/environment_report.txt
```

---

## Failure Classification

When a test fails, the script classifies the failure:

| Type | Meaning | Evidence |
|------|---------|----------|
| `TIMEOUT` | Test waited too long for response | Check video for what was blocking |
| `ASSERTION` | Test assertion failed (expected != actual) | Check HTML report for details |
| `ELEMENT_NOT_FOUND` | Playwright couldn't find expected UI element | Check screenshots for UI state |
| `NAVIGATION` | Page didn't navigate as expected | Check trace for navigation history |
| `UNKNOWN` | Couldn't determine failure type | Review HTML report and video |

**All evidence is captured in artifacts.** Doctor can replay the exact moment of failure.

---

## Exit Codes

```
0 = TECHNICAL_VALIDATION_PASS
    All tests passed. Environment stable. Artifacts ready for review.

1 = TECHNICAL_VALIDATION_FAIL
    One or more tests failed. See VALIDATION_SUMMARY.md for details.
```

---

## Mandatory Rules (CLAUDE.md Compliance)

### ✅ Visible Testing Discipline

- [x] Servers run in **visible terminal windows** (no `&`, no `nohup`)
- [x] Playwright runs with **headless: false** (browser visible on screen)
- [x] SlowMo set to **1500ms** (1.5 second pause per action—Doctor sees every click)
- [x] Screenshots captured automatically
- [x] Video recordings saved for replay
- [x] **No PASS without visible proof** (all artifacts generated)

### ✅ Server Management (NO Hidden Servers)

- [x] Backend started with health checks (verified via curl)
- [x] Frontend started with health checks (verified via curl)
- [x] Environment report generated proving startup success
- [x] If servers crash during tests, detected via health monitor
- [x] All startup logs visible in `logs/` directory

### ✅ Clinical Logic Authority

- [x] Tests verify workflow, not internals
- [x] If clinical bug found, **not ignored** (see Findings in report)
- [x] Failures escalate, not masked
- [x] Video proof of every click

---

## Troubleshooting

### "Environment manager failed"
**Cause:** Backend or frontend server startup issue  
**Fix:** Check logs:
```bash
tail -50 logs/backend.log
tail -50 logs/frontend.log
```

### "PLAYWRIGHT_HEADLESS not working"
**Note:** The script forces `headless: false` regardless of environment variables  
**Reason:** CLAUDE.md mandatory rule—visible browser required  
**Workaround:** None needed; visible mode is enforced

### "Video files are huge"
**Expected behavior:** Full test recordings at 1500ms slowMo per action  
**Size:** Usually 50-200MB per test  
**Storage:** All artifacts in `validation_results/` (cleanup script available on request)

### "No browser opened in tests"
**Cause:** Playwright installation issue or Chrome not found  
**Fix:**
```bash
npx playwright install
# Verify:
npx playwright --version
```

---

## Under the Hood: Key Files

```
scripts/
├── auto_test_manager.sh         ← Autonomous environment setup
└── run_autonomous_validation.sh ← Main validation orchestrator (THIS)

tests/e2e/
├── a001_single_diagnostic.spec.ts
├── phase2-multitrack-simple.spec.ts
├── multitrack-isolation.spec.ts
├── diagnostic-phase2-fresh-load.spec.ts
└── final-regression-multitrack.spec.ts

logs/                           ← Server logs and environment report
├── backend.log
├── frontend.log
└── environment_report.txt

validation_results/             ← Test artifacts (generated after run)
├── a001_single_diagnostic/
│   ├── report.html
│   └── artifacts/
├── phase2-multitrack-simple/
│   ├── report.html
│   └── artifacts/
└── [other tests...]

VALIDATION_SUMMARY.md           ← Final report (generated after run)
```

---

## Summary

**For Doctor:**
1. Run once: `bash scripts/run_autonomous_validation.sh`
2. Watch browser execute tests (visible, slow, screenshotted)
3. Review: `cat VALIDATION_SUMMARY.md`
4. Verify: Open `validation_results/*/report.html`
5. Replay: Watch `validation_results/*/artifacts/*.webm`

**That's all. No manual infrastructure. No hidden servers. No false reports.**

**Every click is visible. Every artifact is saved. Every failure is classified.**

---

## Related Documentation

- [CLAUDE.md](CLAUDE.md) — Project rules (visible testing mandatory)
- [scripts/auto_test_manager.sh](scripts/auto_test_manager.sh) — Environment orchestrator
- [VALIDATION_SUMMARY.md](VALIDATION_SUMMARY.md) — Generated after each run
