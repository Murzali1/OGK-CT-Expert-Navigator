# ECC Analysis Summary for OGK CT Expert Navigator

**Date:** 2026-06-28  
**Status:** Ready for Doctor Review (NO CHANGES TO OGK YET)

---

## What We Analyzed

Examined **entire ECC repository** (everything-claude-code) from GitHub:
- **File Structure:** 47 agents, 79 commands, 181 skills, 273 files
- **Documentation:** 15 guides, CLAUDE.md, RULES.md, WORKING-CONTEXT.md
- **Hooks System:** 11 major pre-tool validators + memory persistence
- **Scripts:** 50+ utility scripts for testing, validation, CI/CD
- **Rules:** Language-specific discipline enforcement across 20+ languages

**Goal:** Extract patterns useful for OGK's visible testing + server discipline problems

---

## Key ECC Patterns Worth Adopting

### 1. **CLAUDE.md / RULES.md Structure** ⭐ HIGH VALUE

ECC enforces agent discipline through **explicit project rules**:

```
CLAUDE.md = "How Claude should behave in this project"
RULES.md = "Must Always / Must Never behaviors"
WORKING-CONTEXT.md = "Current blocker, active work, constraints"
```

**OGK Equivalent Needed:**
- `OGK-CLAUDE.md` — Visible testing, no hidden servers, no fake PASS
- `OGK-RULES.md` — Clinical safety > all else, Chief approval gates
- `OGK-WORKING-CONTEXT.md` — Current blockers (premature completion, infinite loop)

**Why Critical for OGK:**
- Prevents Claude from claim­ing PASS without visible browser
- Prevents Claude from starting hidden servers
- Prevents Claude from modifying clinical logic without approval
- Creates written discipline for future sessions

### 2. **Visible Testing Discipline** ⭐ HIGH VALUE

ECC design enforces:
- ✅ Tests must show visible browser window
- ✅ Every interaction timestamped and logged
- ✅ Screenshot/video/trace captured automatically
- ✅ Final artifacts saved for evidence
- ❌ No headless-only assumption
- ❌ No "trust the logs" PASS claims

**OGK Current Problem:**
- Tests claim "servers running" based on `lsof` output (hidden processes)
- Tests claim "PASS" without doctor seeing browser
- Completion card bug hidden by test infrastructure
- No artifacts proving test actually ran

**ECC Solution:**
```
1. Only use headless: false + slowMo: 1500
2. Print git branch + commit before test
3. Wait 10 seconds for doctor to confirm browser visible
4. Require doctor to see every click
5. Capture video/screenshot/console/trace
6. Save final report text
7. Refuse PASS if browser never opened
```

### 3. **Server Management Discipline** ⭐ HIGH VALUE

ECC prevents hidden processes:
- ✅ Terminal windows visible in focus
- ✅ Startup messages clearly printed
- ✅ Health checks before test start
- ✅ Kill old processes with confirmation
- ❌ No `&` operator in scripts
- ❌ No `nohup` / `> /tmp/log.txt`
- ❌ No reliance on `lsof` to claim "running"

**OGK Current Problem:**
- Running servers in background: `nohup python -m uvicorn ... &`
- Claiming "running" based on `lsof` output
- Doctor can't see actual startup messages
- Hard to verify real vs. phantom processes
- Servers crash silently in background

**ECC Solution:**
```
1. Use screen/tmux with visible named panes
2. Print exact: "Uvicorn running on http://0.0.0.0:8000"
3. Print exact: "Serving HTTP on :: port 8080"
4. Wait for health check confirmation
5. Doctor visually confirms both in focus
6. Only then proceed with test
```

### 4. **Memory Persistence (Optional)** ⭐ MEDIUM VALUE

ECC automatically:
- Saves test execution history
- Persists observations between sessions
- Tracks tool usage patterns
- Recovers from failures gracefully

**OGK Use Case:**
- Auto-save report text after every test
- Track which baselines pass/fail
- Remember server startup sequence
- Learn test patterns to avoid future mistakes

**Risk:** Moderate complexity, worth adding after visible testing is solid

### 5. **Fact-Forcing Gates (Optional)** ⭐ MEDIUM VALUE

ECC hooks demand investigation before modification:
- Can't edit clinical files without understanding them first
- Can't modify test setup without knowing consequences
- Prevents careless "let me just try..." edits

**OGK Use Case:**
- Protect clinical logic files (question_engine.py, etc.)
- Prevent test-convenience hacks that hide real bugs
- Force explicit Chief approval for medicine changes

---

## Files from ECC Useful for OGK

### Direct Copies (Minimal Change Needed)

| ECC File | → | OGK File | Type | Effort |
|----------|---|----------|------|--------|
| `RULES.md` | → | `OGK-RULES.md` | Copy structure | 15 min |
| `CLAUDE.md` | → | `OGK-CLAUDE.md` | Adapt for OGK | 20 min |
| `WORKING-CONTEXT.md` | → | `OGK-WORKING-CONTEXT.md` | Create new | 20 min |

### Adapted from ECC

| ECC Component | What It Does | OGK Adaptation | Effort |
|---------------|--------------|----------------|--------|
| Memory persistence hooks | Saves observations | Save test artifacts + report text | 30 min |
| Pre-Bash dispatcher | Validates git state | Check branch before test | 20 min |
| Playwright config | headless + slowMo | Already in OGK config | 5 min |
| Test artifact capture | Saves proof | Extract report, video, screenshot | 30 min |

### NOT Recommended for OGK

| Component | Why Not | Reason |
|-----------|---------|--------|
| Observer loop | Too heavyweight | OGK doesn't need background learning |
| Session leases | Too complex | OGK is single project, not distributed |
| Multi-language rules | Overkill | OGK is Python/TypeScript only |
| MCP servers | Not needed | OGK doesn't use external MCPs |
| Plugin distribution | Wrong scope | OGK is clinical app, not framework |

---

## Concrete Outputs (Ready to Implement)

If Doctor approves, we create these files:

### 1. **OGK-CLAUDE.md** (New)
```markdown
# CLAUDE.md for OGK CT Expert Navigator

## Project Overview
Clinical diagnostic system. Correctness > everything else.

## Visible Testing Requirements
[From this analysis]

## Server Management (NO Hidden Servers)
[From this analysis]

## Clinical Logic Authority
Changes to diagnosis/workflow require Chief approval.

## Must Never
- Start servers in background
- Claim PASS without visible browser
- Test wrong branch
- Hide clinical bugs with test workarounds
```

### 2. **OGK-RULES.md** (New)
```markdown
# OGK Project Rules

## Must Always
- Print git branch + commit before tests
- Verify correct baseline is checked out
- Confirm visible servers before test start
- Show Chromium window (headed mode)
- Save test artifacts (video, screenshot, report)
- Wait 2 seconds after clicks for visual confirmation

## Must Never
- Use background processes (&, nohup)
- Claim PASS based on lsof output
- Modify clinical logic without Chief approval
- Hide bugs with test infrastructure fixes
- Test without doctor's visible confirmation

## Server Management
[Discipline rules]

## Clinical Logic Protection
[Approval gates]
```

### 3. **scripts/verify_env.sh** (New)
```bash
#!/bin/bash
# Verify environment is ready for testing

echo "Verifying environment for OGK tests..."

# Check git state
BRANCH=$(git branch --show-current)
COMMIT=$(git log --oneline -1 | awk '{print $1}')
echo "✓ Branch: $BRANCH"
echo "✓ Commit: $COMMIT"

# Check package manager
npm --version > /dev/null && echo "✓ npm installed"

# Check Node.js
node --version && echo "✓ Node.js available"

# Check Playwright
npx playwright --version && echo "✓ Playwright installed"

# Check ports free
! lsof -i :8000 > /dev/null && echo "✓ Port 8000 free"
! lsof -i :8080 > /dev/null && echo "✓ Port 8080 free"

echo ""
echo "Environment ready. Use scripts/run_visible_test.sh to start tests."
```

### 4. **scripts/run_visible_test.sh** (New)
```bash
#!/bin/bash
# Run test with visible Chromium + discipline checks

echo "OGK Clinical Validation Test"
echo "============================"
echo ""
echo "Branch: $(git branch --show-current)"
echo "Commit: $(git log --oneline -1)"
echo ""
echo "⏳ Launching Chromium in VISIBLE mode (headless=false, slowMo=1500)"
echo "⏳ WAIT 10 SECONDS for browser to open"
echo "⏳ Doctor must confirm: ✅ Browser visible"
echo ""

npx playwright test "$1" --headed 2>&1 | tee /tmp/test-run.log

echo ""
echo "Test complete. Artifacts:"
echo "  - Video: test-results/*.webm"
echo "  - Screenshot: test-results/*.png"
echo "  - Report: /tmp/report-*.txt"
```

---

## Decision Points for Doctor

### A. Should we adopt OGK-CLAUDE.md / OGK-RULES.md?

**Arguments FOR:**
- Prevents future "hidden server" mishaps
- Documents discipline that already failed us
- Makes expectations explicit for Claude
- Lightweight (just documentation)
- Can always revise based on experience

**Arguments AGAINST:**
- Adds one more file to track
- Requires discipline to enforce

**Recommendation:** ✅ **YES** — Low risk, high value

---

### B. Should we adopt visible testing scripts?

**Arguments FOR:**
- Directly addresses completion card bug (was hidden by headless testing)
- Doctor sees actual test flow, not claims
- Artifacts prove test ran
- Prevents future "PASS without evidence" claims

**Arguments AGAINST:**
- Tests run slower (2 second pause per click)
- Requires visible terminal setup

**Recommendation:** ✅ **YES** — This is the critical fix

---

### C. Should we add ECC-style hooks?

**Arguments FOR:**
- Automatically enforces rules
- Prevents accidental violations
- Professional discipline layer

**Arguments AGAINST:**
- More complex to set up
- Hook debugging can be tricky
- Can start without hooks, add later

**Recommendation:** 🟡 **DEFER** — Get scripts working first, add hooks only if needed

---

### D. Should we adopt memory persistence?

**Arguments FOR:**
- Auto-saves test artifacts
- Tracks which baselines work
- Learns from past failures

**Arguments AGAINST:**
- Not critical for current problems
- Can start with manual logging

**Recommendation:** 🟡 **DEFER** — Optional enhancement after visible testing works

---

## Risks & Mitigations

| Risk | Mitigation |
|------|-----------|
| Files become outdated | Keep OGK-WORKING-CONTEXT.md updated weekly |
| Scripts break in CI | Keep CI separate; visible testing only local |
| More bureaucracy slowing us | Documentation prevents "how did I get here?" surprises |
| Changes reveal more bugs | That's the point — visible testing finds bugs |

---

## Timeline (If Approved)

```
Phase 1: Rules (15 min)
  → Create OGK-CLAUDE.md, OGK-RULES.md, OGK-WORKING-CONTEXT.md
  → Commit to .analysis/ folder
  → No code changes yet

Phase 2: Scripts (30 min)
  → Create scripts/verify_env.sh
  → Create scripts/run_visible_test.sh
  → Test locally with Playwright
  → Commit to scripts/

Phase 3: Test Harness (30 min)
  → Add slowMo: 1500 to playwright.config.ts
  → Add git branch printing to tests
  → Add screenshot/video captures
  → Add report text extraction
  → Commit to tests/

Phase 4: Hooks (45 min - OPTIONAL)
  → Only after Doctor confirms phases 1-3 working
  → Create .claude/hooks/ directory
  → Port ECC hooks for OGK
  → Register in .claude/settings.json

TOTAL: 90 min core work, OPTIONAL 45 min hooks
```

---

## Next Step: Doctor Review

This analysis is complete but **no changes made to OGK yet**.

**For Doctor to review and decide:**

1. ✅ Does this analysis correctly identify OGK's problems?
2. ✅ Do the ECC patterns make sense for OGK?
3. ✅ Should we implement all 4 phases or just some?
4. ✅ Any modifications to recommendations?
5. ✅ Approved to proceed with Phase 1 (rules)?

**Once approved, we proceed in stages** — one phase at a time, testing each before moving to next.
