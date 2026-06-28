# Agents for OGK CT Expert Navigator

This document lists specialized agents available for delegation in OGK development.

## Available Agents

Currently, OGK uses Claude Code's built-in agents. For this clinical project, agent tasks are minimal and strictly governed:

- **General-purpose Claude** (default) — Code inspection, infrastructure changes, test setup
- **Code-reviewer** — Review pull requests and code quality (infrastructure only, not clinical)
- **Tester** — Run test suites (only with visible Chromium, no headless)

## Agent Restrictions

**CRITICAL: No Agent can:**
- Modify clinical question logic
- Change diagnostic algorithms
- Alter patient workflow
- Debug clinical features without Chief approval
- Claim test PASS without visible browser evidence
- Start hidden background servers

**Agents must:**
- Print git branch + commit before any action
- Verify visible servers running before tests
- Use only headless: false for Playwright
- Capture full test artifacts (video, screenshot, trace)
- Escalate clinical bugs to Chief immediately

## When to Use Agents

| Task | Agent | Constraints |
|------|-------|-----------|
| Review code changes | code-reviewer | Infrastructure only |
| Run test suite | tester | Visible Chromium only |
| Research problem | general-purpose | Read-only, no modifications |
| Plan work | Default Claude | Infrastructure scope only |

## When NOT to Use Agents

- **NEVER delegate clinical logic decisions** — Chief approval required
- **NEVER delegate baseline/branch selection** — Must be explicit in prompt
- **NEVER delegate "find and fix the bug"** — Must be "find the bug, escalate"
- **NEVER delegate server management** — Doctor starts servers visibly

## Approval Gates

These actions require explicit Chief/Doctor approval before any agent proceeds:

1. Modifying question_engine.py (question sequencing)
2. Modifying syndrome_engine.py (pattern logic)
3. Modifying differential_engine.py (diagnosis logic)
4. Modifying report_engine.py (clinical text generation)
5. Modifying any clinical data files (patterns/*.json, rules/*.json)
6. Changing test to hide clinical bugs
7. Modifying frontend medical workflow

## Communication Protocol

When delegating to agents:
1. **Be explicit about scope** — "Infrastructure only" or "Code review, no clinical changes"
2. **Provide context** — Branch name, baseline commit, what you're testing
3. **Set constraints** — "No headless, must show browser", "No background servers"
4. **Request evidence** — "Show git status before proceeding", "Save test artifacts"

## No Autonomous Decisions on Clinical Matters

Agents are tools, not decision-makers. For clinical decisions:
- Agent: "Analysis suggests X"
- Doctor: Approves or rejects X
- Agent: Implements approved decision

Never: Agent decides clinical direction independently.

---

For more, see CLAUDE.md and project-rules.md
