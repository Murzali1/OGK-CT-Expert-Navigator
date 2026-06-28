# CLAUDE.md — Project Rules for Claude in OGK CT Expert Navigator

**Status:** Active project rules for all Claude Code sessions  
**Scope:** Governs all Claude behavior in this repository  
**Authority:** Set by Chief/Doctor, reviewed quarterly

---

## Project Overview

**OGK CT Expert Navigator** is a clinical diagnostic system for analyzing lung CT scans using multi-track question workflows and evidence-based reasoning.

This is **not** a demo, framework, or experimental project. Patient safety is non-negotiable. Every decision prioritizes diagnostic accuracy over development convenience.

---

## MANDATORY: Visible Testing Discipline

### Before Running Any Test

1. **Verify Git State**
   ```bash
   git branch --show-current     # MUST match approved baseline
   git log --oneline -1          # Print commit hash
   ```
   If on wrong branch: STOP. Ask Doctor which branch to test.

2. **Confirm Servers Visible**
   - Servers MUST run in visible terminal windows
   - DO NOT use `&`, `nohup`, or `> /tmp/log.txt`
   - Doctor must see startup messages
   - Acceptable:
     ```
     Terminal 1: python -m uvicorn src.api.main:app --host 0.0.0.0 --port 8000
     Terminal 2: python3 -m http.server 8080 --directory frontend
     ```
   - Unacceptable: `nohup python -m uvicorn ... &` or background processes

3. **Report Status**
   ```
   Branch: restore-from-sprint15b
   Commit: 1e1be9f
   Backend: ✅ Visible (Uvicorn running on http://0.0.0.0:8000)
   Frontend: ✅ Visible (Serving HTTP on :: port 8080)
   ```

### During Test Execution

**Playwright Configuration (MANDATORY)**
```typescript
use: {
  baseURL: 'http://localhost:8080',
  headless: false,      // ← NEVER true
  slowMo: 1500,        // ← 1.5 second pause per action
  screenshot: 'on',
  video: 'on',
  trace: 'on',
}
```

**For Every Interaction**
1. Perform action (click, fill, select)
2. Print: `CLICKED: element-id at HH:MM:SS.sss`
3. Wait 1.5 seconds (slowMo handles this)
4. Doctor visually confirms action on screen
5. Proceed to next action

### Test Artifacts (MANDATORY)

Every test MUST produce:
- Video recording (test-results/test.webm)
- Screenshots at critical points
- Console log with CLICKED events
- Final report text (saved separately)
- Error trace if failed

### Pass/Fail Verdict

**PASS Requirements:**
- ✅ Browser window opened visibly
- ✅ Doctor saw every click
- ✅ All interactions completed without blocking
- ✅ Test reached final output
- ✅ Artifacts prove above

**FAIL Triggers:**
- ❌ Browser never opened
- ❌ UI element blocked clicks
- ❌ Interaction timed out
- ❌ Test claims success but doctor didn't see it
- ❌ Artifacts missing or incomplete

**Cannot claim PASS without visible browser.** This is non-negotiable.

---

## MANDATORY: Server Management (NO Hidden Servers)

### Acceptable Startup

Use visible terminal windows:
```bash
Terminal 1: python -m uvicorn src.api.main:app --host 0.0.0.0 --port 8000
Terminal 2: python3 -m http.server 8080 --directory frontend
```

Look for:
- Backend: `Uvicorn running on http://0.0.0.0:8000`
- Frontend: `Serving HTTP on :: port 8080`

### Unacceptable (FORBIDDEN)

```bash
❌ nohup python -m uvicorn ... > /tmp/backend.log 2>&1 &
❌ python -m uvicorn ... > /dev/null 2>&1 &
❌ timeout 300 python -m uvicorn ... &
```

These are hidden servers. Cannot test hidden servers.

### If Servers Start in Background (Accidental)

1. Print: `FAIL_ENVIRONMENT: Servers not visible`
2. Kill all: `pkill -9 uvicorn; pkill -9 http.server`
3. STOP all work
4. Wait for Doctor to restart servers visibly
5. Only then proceed

### Verifying Health

```bash
curl -s http://127.0.0.1:8000/health    # {"status":"ok"}
curl -I http://127.0.0.1:8080            # HTTP 200
```

NOT acceptable: `lsof -i :8000` or `ps aux | grep uvicorn` (not proof of health)

---

## MANDATORY: Clinical Logic Authority

### What Requires Chief/Doctor Approval

Cannot modify these files without explicit approval:
- `src/core/question_engine.py` — Question sequencing, skip logic
- `src/core/syndrome_engine.py` — Syndrome detection
- `src/core/differential_engine.py` — Diagnosis ranking
- `src/core/report_engine.py` — Report generation
- `src/data/patterns/*.json` — Pattern definitions
- `src/data/rules/*.json` — Clinical rules
- `frontend/app.js` — Medical workflow (location-first flow is protected)

### Test Failures as Clinical Signals

When a test finds a bug in clinical logic, it is **not a test problem**:

- Premature completion card = Real bug in workflow
- Infinite question loop = Real bug in question engine
- Wrong diagnosis generated = Real bug in logic

NEVER modify test to hide these bugs.

WRONG:
```typescript
❌ // Skipping the problematic feature
if (completionCard.visible) await page.click('#dismiss-card');

❌ // Changing test to match wrong behavior
expect(questionsAsked).toBeLessThan(3);  // Should be 5, but accepting 2
```

CORRECT:
```typescript
✅ // Report the bug clearly with evidence
console.log('CLINICAL BUG: Completion card blocked after 2 questions');
fs.writeFileSync('/tmp/bug-evidence.json', {
  timestamp: new Date().toISOString(),
  foundAfterQuestion: 2,
  blockedElement: 'completionCardContainer'
});
throw new Error('CLINICAL BUG: Escalate to Chief');
```

---

## Project Structure

**Frontend:** `frontend/app.js` (location-first UI)
**Backend:** `src/api/main.py` (FastAPI) + `src/core/` (diagnostic engines)
**Tests:** `tests/e2e/*.spec.ts` (Playwright)
**Infrastructure:** `scripts/` (server management, testing)

---

## Escalation Rules

**STOP and report immediately if:**

| Situation | Status | Action |
|-----------|--------|--------|
| Server won't start visibly | BLOCKED | Report error, wait for Doctor |
| Browser never opens in test | BLOCKED | Check Playwright, wait for Doctor |
| Completion card blocks clicks | CLINICAL BUG | Save evidence, escalate to Chief |
| Question loop infinite | CLINICAL BUG | Save evidence, escalate to Chief |
| Wrong diagnosis generated | CLINICAL BUG | Save evidence, escalate to Chief |

---

## Quick Reference

| Need | Do This |
|------|---------|
| Start test | Run `bash scripts/verify_env.sh` first |
| Start servers | Open 2 visible terminals, no `&` or `nohup` |
| Verify servers | `curl http://localhost:8000/health` |
| Run visible test | `bash scripts/run_visible_test.sh <test-name>` |
| Find clinical bug | Save evidence, report to Chief |
| Check git state | Print before every test |
| Claim PASS | Only with visible browser proof |

---

## Summary

**Test with visible browser, visible servers, escalate clinical bugs to Chief.**

Non-negotiable:
1. No hidden servers
2. No headless testing
3. No PASS without visible proof
4. No clinical changes without Chief approval
5. Escalate bugs, don't hide them
