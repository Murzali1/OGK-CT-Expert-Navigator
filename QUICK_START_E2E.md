# E2E Testing — Quick Start (5 minutes)

## Installation (one-time)
```bash
npm install
npx playwright install chromium
```

## Run Tests

### See the browser run the tests (RECOMMENDED FOR DEBUGGING)
```bash
npm run test:e2e:headed
```

### Run tests headless (CI/fast mode)
```bash
npm run test:e2e
```

### Debug a specific test
```bash
npm run test:e2e:debug
```

### View interactive test explorer
```bash
npm run test:e2e:ui
```

## What Gets Tested

✅ **Multitrack Isolation** — Verifies that adding a second finding doesn't contaminate the questions asked about the first finding.

✅ **Console/Network Errors** — Detects if any console errors or API failures occurred.

✅ **Smoke Tests** — Basic checks that the app loads and buttons work.

## Key Test Files

- **`tests/e2e/setup.spec.ts`** — Verifies setup (frontend, backend, data-testid elements)
- **`tests/e2e/multitrack-isolation.spec.ts`** — Main test for multi-track workflows
- **`tests/e2e/helpers.ts`** — Utility functions (internally used)

## Expected Output

```
✓ setup.spec.ts (3 tests) — PASSED
✓ multitrack-isolation.spec.ts (5 tests) — PASSED

Report: playwright-report/index.html
```

## If Tests Fail

1. **Check backend is running:** `curl http://localhost:8000/health`
2. **Check frontend loads:** Open `http://localhost:8080` in browser
3. **Check network errors:** Look in test output for "Network error" or "500"
4. **Use headed mode for debugging:** `npm run test:e2e:headed` to see what's happening

## No More Manual Testing

**BEFORE:** Doctor manually clicks browser, reads console for errors  
**AFTER:** `npm run test:e2e` validates entire workflow automatically

## Next Steps

1. Run: `npm run test:e2e:headed`
2. Watch the browser automate the workflow
3. Check `playwright-report/index.html` for detailed results
4. Add `npm run test:e2e` to your CI/CD pipeline

---

For more details, see:
- `E2E_TESTING.md` — Complete reference guide
- `SPRINT_6_E2E_HARNESS_IMPLEMENTATION.md` — Implementation details
