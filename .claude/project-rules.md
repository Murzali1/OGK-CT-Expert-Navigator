# OGK Project Rules Reference

**Quick reference for Claude Code sessions in OGK repository**

See full documentation in `CLAUDE.md` (root) and `AGENTS.md` (root)

---

## Core Rules (TL;DR)

1. **Visible servers only** — No `&`, `nohup`, or background processes
2. **Visible browser only** — headless: false, slowMo: 1500
3. **Print git branch before tests** — `git branch --show-current`
4. **No clinical logic changes** — Requires Chief approval
5. **No fake PASS** — Must have visible browser evidence
6. **Escalate bugs** — Don't hide them with test workarounds

---

## Before Any Test

```bash
# 1. Check branch
git branch --show-current
git log --oneline -1

# 2. Verify environment
bash scripts/verify_env.sh

# 3. Doctor confirms visible servers
Terminal 1: python -m uvicorn src.api.main:app --host 0.0.0.0 --port 8000
Terminal 2: python3 -m http.server 8080 --directory frontend

# 4. Run visible test
bash scripts/run_visible_test.sh tests/e2e/test-name.spec.ts
```

---

## Forbidden

```bash
❌ nohup python -m uvicorn ... > /tmp/log.txt 2>&1 &
❌ python -m uvicorn ... &
❌ headless: true
❌ slowMo: 0
❌ Modifying question_engine.py
❌ Modifying clinical logic without Chief approval
❌ Claiming PASS without visible browser
❌ Hiding clinical bugs with test workarounds
```

---

## Protected Files (Chief Approval Required)

- `src/core/question_engine.py`
- `src/core/syndrome_engine.py`
- `src/core/differential_engine.py`
- `src/core/report_engine.py`
- `src/data/patterns/*.json`
- `src/data/rules/*.json`
- `frontend/app.js` (medical workflow)

---

## Test Artifacts

Every test MUST save:
- Video (test-results/*.webm)
- Screenshots (test-results/*.png)
- Console log (CLICKED events)
- Report text (/tmp/report-*.txt)
- Error trace (if failed)

---

## Clinical Bugs (Escalate Immediately)

Not test problems:
- Premature completion card
- Infinite question loop
- Wrong diagnosis generated
- Validation bypass

When found: Save evidence → Report to Chief → Stop work

---

## Quick Checklist Before Running Tests

- [ ] Correct git branch (`git branch --show-current`)
- [ ] `bash scripts/verify_env.sh` passes
- [ ] Servers visible in terminals (not background)
- [ ] Backend prints: "Uvicorn running on http://0.0.0.0:8000"
- [ ] Frontend prints: "Serving HTTP on :: port 8080"
- [ ] Doctor confirms "✅ Both servers visible"
- [ ] Playwright config has headless: false, slowMo: 1500
- [ ] Test captures video, screenshots, console, trace

---

## Help

Full documentation:
- `CLAUDE.md` — Complete project rules
- `AGENTS.md` — Agent restrictions and approval gates
- `scripts/verify_env.sh` — Environment check
- `scripts/run_visible_test.sh` — Test runner with discipline

Questions: Ask Doctor
