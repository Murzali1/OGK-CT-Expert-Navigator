# ECC Integration Analysis for OGK CT Expert Navigator

**Date:** 2026-06-28  
**Status:** ANALYSIS ONLY - No changes to OGK yet  
**Scope:** Adopt ECC discipline patterns for visible testing, server management, memory, and agent rules

---

## 1. FINDINGS FROM ECC ANALYSIS

### A. Core Strengths Applicable to OGK

ECC's philosophy is **disciplined automation with heavy verification gates**:

1. **Visible Testing (Critical for OGK)**
   - No headless-only assumption
   - Hooks prevent fake PASS claims without evidence
   - Tests must show visible browser, user interactions, final state
   - Screenshot/video capture built into test artifacts

2. **Memory & Persistence**
   - `memory-persistence/` hooks auto-save sessions and learnings
   - Session-aware lease management (SessionStart/SessionEnd)
   - Continuous observer tracks tool usage patterns
   - Memory survives tool failures gracefully

3. **Server Discipline**
   - Pre-tool hooks validate environment state (MCP health checks, port availability)
   - Post-tool hooks capture governance events and state changes
   - Bash preflight dispatcher validates git state before destructive operations
   - Environment integrity checked before critical operations

4. **Agent Discipline (Rules)**
   - `CLAUDE.md` enforces immutable project rules
   - `RULES.md` defines "Must Always" and "Must Never" behaviors
   - Config protection prevents weakening linter rules
   - Fact-forcing gates demand investigation before file modification
   - Governance capture logs all sensitive operations

5. **Testing & Verification Loop**
   - Pre-compact hooks suggest manual context management
   - Continuous learning captures tool observations
   - Verification loop integrates observations into next cycle
   - Test artifacts include full trace, video, screenshot, and error context

### B. ECC Components Useful for OGK

| Component | Type | OGK Value | Adoption Risk |
|-----------|------|-----------|----------------|
| `CLAUDE.md` pattern | Rules | HIGH - Define agent behavior | LOW - Straightforward copy |
| `RULES.md` pattern | Rules | HIGH - Enforce discipline | LOW - Straightforward copy |
| Memory persistence hooks | Hooks | HIGH - Persist test data | MEDIUM - Requires hook registration |
| Pre-Bash validation | Hooks | HIGH - Guard destructive ops | MEDIUM - Needs OGK customization |
| Fact-forcing gates | Hooks | MEDIUM - Prevent careless edits | MEDIUM - May need tuning |
| Test artifact capture | Scripts | HIGH - Evidence for PASS/FAIL | MEDIUM - Integrate with E2E |
| Observer memory tracking | Hooks | MEDIUM - Learn test patterns | LOW - Optional enhancement |
| Session lease management | Scripts | LOW - Not needed for OGK | N/A |

---

## 2. INTEGRATION PLAN (Minimal Safe Adoption)

### Phase 1: Project Rules & Documentation (NO CHANGES TO OGK CODE)

**Goal:** Establish discipline rules that guide Claude behavior

**Files to Create (LOCAL to OGK):**

1. **`OGK-CLAUDE.md`** - Project rules for Claude
   - Clinical safety overrides all other concerns
   - No hidden servers (always visible)
   - No PASS claim without visible browser evidence
   - Must report git branch + commit before any test
   - Server terminals must remain visible and in focus
   - Cannot modify clinical logic without Chief approval
   - Cannot claim fixed when symptoms hidden (e.g., completion card blocking)

2. **`OGK-RULES.md`** - Discipline rules
   - Must Always:
     - Test on correct branch (verify git status)
     - Capture final report text for clinical tests
     - Show browser window visibly (headed mode only)
     - Wait 2 seconds after UI clicks for visual confirmation
     - Save test evidence (screenshots, videos, console logs)
   - Must Never:
     - Start servers in background/hidden mode
     - Use lsof/curl alone to claim "servers running"
     - Test without doctor's visible confirmation
     - Claim PASS if completion card blocks clicks
     - Modify clinical logic for test convenience

3. **`OGK-WORKING-CONTEXT.md`** - Project context & goals
   - Current blockers: Premature completion card bug (SPRINT15B), infinite loop (SPRINT16)
   - Stable baseline needed: Neither GGO nor SPRINT15B passes visual tests
   - Chief approval required: All clinical logic changes
   - Test infrastructure critical: Visible Playwright only

### Phase 2: Server Management Scripts (SAFE - NO LOGIC CHANGE)

**Goal:** Replace manual/hidden server starts with disciplined, visible procedures

**Scripts to Create/Adapt:**

1. **`scripts/dev_reset.sh`** (ALREADY CREATED BUT BROKEN)
   - Use `screen` or `tmux` instead of background mode
   - Ensure terminals are named and visible: `[8000:backend]` `[8080:frontend]`
   - Wait for health check with human-readable timeout
   - Print exact startup messages required for validation
   - Fail loudly if terminals not visible

2. **`scripts/verify_env.sh`** (NEW)
   - Check git branch and commit (prevent wrong-branch tests)
   - Validate package manager installed (npm/yarn)
   - Confirm Node.js version compatible
   - Check Playwright installed and functional
   - Validate HTTP ports 8000/8080 free
   - Print clear pass/fail for each check
   - Exit non-zero if ANY check fails

3. **`scripts/run_visible_test.sh`** (NEW - CRITICAL)
   - Enforce headed mode: `headless: false, slowMo: 1500`
   - Print branch + commit before test launch
   - Wait 10 seconds, print "WAITING FOR DOCTOR CONFIRMATION"
   - Require visible browser window to open
   - Capture EVERY click with timestamp
   - Save video, screenshot, trace, and console log
   - Extract final report text and save separately
   - Print PASS/FAIL verdict with evidence paths
   - Refuse to claim PASS if browser never opened

### Phase 3: Test Harness Enhancements (PLAYWRIGHT ONLY)

**Goal:** Build visible-testing discipline into Playwright tests

**Changes to Tests:**

1. **All `*.spec.ts` files** - Add mandatory setup
   ```typescript
   test.beforeAll(async ({ browser }) => {
     console.log(`\n[TEST START] Branch: ${gitBranch}, Commit: ${gitCommit}`);
     console.log(`[TEST START] Playwright headless=false, slowMo=1500`);
   });
   ```

2. **After each click** - Add visual pause
   ```typescript
   await page.click(selector);
   console.log(`CLICKED: ${selector} at ${new Date().toISOString()}`);
   await page.waitForTimeout(2000);  // Visual confirmation pause
   ```

3. **Test teardown** - Save artifacts
   ```typescript
   test.afterEach(async ({ page }) => {
     const reportText = await page.textContent('main');
     fs.writeFileSync(`/tmp/report-${testName}.txt`, reportText);
   });
   ```

---

## 3. FILES TO COPY/ADAPT FROM ECC

### A. Direct Copies (Minimal Change)

1. **From `/tmp/ecc-analysis/RULES.md`** → **`OGK-RULES.md`**
   - Copy structure (Must Always / Must Never)
   - Replace ECC-specific rules with OGK-specific rules
   - Add clinical safety rules not in ECC
   - Add visible testing discipline

2. **From `/tmp/ecc-analysis/CLAUDE.md`** → **`OGK-CLAUDE.md`**
   - Keep sections: Prompt Defense, Architecture, Contributing
   - Replace with OGK tools and agents
   - Add section: "Clinical Logic Authority"
   - Add section: "Visible Testing Requirements"

### B. Adapted from ECC

1. **Memory Persistence Hook** (from `memory-persistence/`)
   - Adapt to save test artifacts instead of general memory
   - Track test execution history
   - Auto-save report text for clinical validation
   - Keep session lease concept for test isolation

2. **Pre-Bash Validation** (from `hooks/hooks.json` Bash matcher)
   - Adapt to check git branch before server start
   - Validate visible terminals active
   - Check for previous orphaned processes
   - Require explicit doctor confirmation for destructive ops

3. **Fact-Forcing Gate** (from `hooks/hooks.json` Edit/Write matcher)
   - Adapt to protect clinical logic files (Python backend)
   - Require Chief approval before modifying patient workflows
   - Prevent test workarounds that hide real bugs

### C. NOT Recommended for OGK

| Component | Reason |
|-----------|--------|
| Observer loop | Too heavyweight for clinical project |
| Session lease system | Not needed, test isolation via git branches |
| Multi-language rules | OGK is Python/JavaScript, not multi-lang |
| Automatic skill generation | OGK doesn't need this complexity |
| Bundle management | OGK is single-project, not plugin distribution |
| MCP health checks | OGK doesn't use external MCP servers |

---

## 4. RULES TO ADD FOR OGK (CLAUDE.md)

### A. Visible Testing Discipline

```markdown
## Visible Testing Requirements

### Before Running Any Test
- Print: `git branch --show-current` and `git log --oneline -1`
- Verify correct branch (must match approved baseline)
- Confirm visible servers in focus (not backgrounded)
- If servers not visible, STOP and wait for doctor to start them

### During Test Execution
- Browser MUST open with headless=false
- slowMo: 1500 (3 second pause after each action)
- Doctor must observe every click, answer selection, and UI change
- No assertions without visible confirmation
- Print CLICKED + timestamp for every interaction

### Test Artifacts (MANDATORY)
- Video of entire test run
- Screenshot at critical points (after location select, pattern select, Q1, Q2, Q3, final report)
- Console log with all CLICKED events
- Final report text saved separately
- Error trace if test fails

### Pass/Fail Verdict
- PASS = Browser opened visibly + all interactions completed + report generated
- FAIL = Browser never opened OR interactions blocked OR error occurred
- CANNOT CLAIM PASS without visible browser evidence
```

### B. Server Management Discipline

```markdown
## Server Management (NO Hidden Servers)

- NEVER use `&`, nohup, or background operators
- NEVER start servers with `> /tmp/log.txt 2>&1 &`
- MUST use visible terminal windows (screen/tmux with visible panes)
- MUST wait for health check: curl http://localhost:8000/health
- MUST see exact message: "Uvicorn running on http://0.0.0.0:8000"
- MUST confirm with doctor: "✅ Both servers visible"

If servers are hidden/backgrounded:
1. Kill all with `pkill -9 uvicorn; pkill -9 http.server`
2. Report: "FAIL_ENVIRONMENT: Servers not visible"
3. STOP and wait for doctor to restart them
```

### C. Clinical Logic Protection

```markdown
## Clinical Logic Authority

Changes to clinical diagnosis/workflow logic require explicit Chief approval:
- Cannot modify question engine (no skip logic changes without approval)
- Cannot modify syndrome detection rules (no pattern weight changes)
- Cannot modify differential diagnosis logic
- Cannot modify report generation template
- Cannot weaken validation for test convenience

Test failures in clinical logic are SIGNALS, not obstacles:
- Premature completion card blocking clicks = real bug, not test issue
- Infinite question loop = real bug, not framework issue
- Wrong report generated = real bug, requires Chief review

NEVER modify test to hide clinical bugs. Always escalate to Chief.
```

---

## 5. EXACT RISKS OF ADOPTION

### A. Low Risk (Safe to Adopt)

| Risk | Mitigation |
|------|-----------|
| CLAUDE.md rules create new constraints | They enforce safety that already failed us; document past pain |
| Scripts need bash/Node expertise | Use ECC templates as reference, test locally first |
| Memory persistence adds overhead | Optional; start without it, add later if needed |
| Git branch checks slow startup | One-time 1s check catches critical errors early |

### B. Medium Risk (Requires Testing)

| Risk | Mitigation |
|------|-----------|
| screen/tmux may not work in CI | Keep CI separate; visible testing only for local/manual runs |
| Hook registration complexity | Start with manual discipline, add hooks only after proven useful |
| Playwright slowMo impacts speed | Tests slow but visible; fast tests reveal nothing anyway |
| Session isolation via branches | Could cause merge conflicts if not disciplined; use protection rules |

### C. High Risk (DO NOT ADOPT YET)

| Risk | Why |
|------|-----|
| Automatic observer hooks | Could emit false positives during debugging |
| Multi-language rule enforcement | OGK is Python/TypeScript; ECC patterns for 20+ languages |
| Bundle/distribution system | ECC is plugin; OGK is single clinical project |
| External MCP integrations | OGK has no external services; unnecessary complexity |

---

## 6. HOOKS TO AVOID FOR OGK

From ECC's `hooks.json`, these do NOT apply to OGK:

1. **MCP Health Checks** - OGK has no external MCP servers
2. **Config Protection** (linter/formatter) - OGK linters not a concern
3. **Observer Session Lease** - Too complex for single-project workflow
4. **Governance Capture** (secrets scanning) - ECC needed for plugins; OGK just clinical
5. **Multi-language Rules Dispatch** - OGK is Python + TypeScript only

**Useful ECC hooks for OGK:**
1. Pre-Bash validator (git state check)
2. Pre-Edit gating (protect clinical files)
3. Memory persistence (save test reports)
4. Continuous observation (track test patterns)

---

## 7. IMPLEMENTATION SEQUENCE (After Approval)

### Step 1: Create Project Rules (15 min)
```bash
# Create OGK-specific rule files
cat > .claude/OGK-CLAUDE.md << 'EOF'
...
EOF

cat > .claude/OGK-RULES.md << 'EOF'
...
EOF

cat > .claude/OGK-WORKING-CONTEXT.md << 'EOF'
...
EOF

# Commit to git
git add .claude/OGK-*.md
git commit -m "docs: Add project discipline rules from ECC analysis"
```

### Step 2: Create Helper Scripts (30 min)
```bash
# Create server management scripts
cat > scripts/verify_env.sh << 'EOF'
...
EOF

cat > scripts/run_visible_test.sh << 'EOF'
...
EOF

chmod +x scripts/verify_env.sh scripts/run_visible_test.sh

# Test locally
./scripts/verify_env.sh
./scripts/run_visible_test.sh tests/e2e/visual_clinical_validation.spec.ts
```

### Step 3: Update Test Harness (30 min)
```bash
# Modify Playwright tests to enforce visible testing
# Add git branch checks
# Add slowMo: 1500
# Add screenshot/video captures
# Add report text extraction

git add tests/e2e/*.spec.ts
git commit -m "tests: Enforce visible testing discipline with slowMo and artifact capture"
```

### Step 4: Add Optional Hooks (45 min - OPTIONAL)
```bash
# If approved, create ECC-style hooks for:
# - Pre-Bash git state validation
# - Pre-Edit clinical logic protection
# - Post-test artifact collection

# Do NOT add hooks.json to git yet - too complex
# Keep as scripts first, convert to hooks later
```

---

## 8. SUCCESS CRITERIA

After implementing ECC discipline patterns, OGK will achieve:

✅ **No More Fake PASS Claims**
- Browser visibility mandatory
- Artifacts prove test execution
- Doctor sees every interaction

✅ **Server Management Discipline**
- No hidden/backgrounded processes
- Visible terminals with clear status
- Health checks before test start
- Cleanup on exit

✅ **Clinical Logic Safety**
- Chief approval gate for medical changes
- Test failures escalate, not hide bugs
- Premature completion card treated as real bug
- Infinite loops trigger halt, not workaround

✅ **Test Continuity**
- Every test produces report text
- Every interaction timestamped
- Video/screenshot evidence preserved
- Failed tests have full context for debugging

✅ **Clearer Agent Discipline**
- Claude knows when to STOP (hidden servers)
- Claude knows when to ASK (Chief approval)
- Claude knows when to ESCALATE (clinical bugs)
- Claude knows PASS requires visibility

---

## 9. DECISION MATRIX FOR DOCTOR

| Area | Option A | Option B | Recommendation |
|------|----------|----------|-----------------|
| **Project Rules** | Copy full ECC setup | Create minimal OGK-only | **Minimal OGK** - Lighter, focused on clinic |
| **Hooks** | Full ECC hook system | Manual script discipline | **Scripts first** - Proven before hooks |
| **Test Speed** | Keep fast (no slowMo) | Add slowMo: 1500 | **With slowMo** - Visibility > speed for clinic |
| **Memory** | Full persistence system | Simple file-based logs | **File logs** - Simpler for single project |
| **Server Control** | Use tmux like ECC | Use simple shell scripts | **Either** - Both work, tmux more robust |

---

## Next Steps (Pending Doctor Approval)

1. **Approve or revise** this integration plan
2. **Confirm or modify** recommended adoption sequence
3. **Authorize** creating OGK-CLAUDE.md / OGK-RULES.md
4. **Authorize** creating scripts/verify_env.sh / scripts/run_visible_test.sh
5. **Schedule** test harness updates (Playwright visible testing)
6. **Defer** hook system (only after scripts proven)

**This analysis will become obsolete if:**
- Different baseline becomes stable (no premature completion card)
- Clinical logic issues resolve without code changes
- Different testing strategy proves more effective

**Keep this plan handy when:**
- Debugging why tests claim PASS without evidence
- Starting new test runs (use scripts as guide)
- Training future Claude sessions on OGK discipline
