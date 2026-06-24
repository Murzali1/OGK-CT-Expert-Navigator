# E2E Testing with Playwright — SPRINT 6 Documentation

## Overview

Automated browser E2E testing eliminates manual console testing and enables continuous validation of multi-track diagnostic workflows.

## Quick Start

### Prerequisites
- Node.js 16+ (for Playwright)
- Python 3.8+ (for FastAPI backend)
- uvicorn installed: `pip install uvicorn`

### Installation
```bash
# Install Playwright and dependencies
npm install

# Chromium browser already installed (see package-lock.json)
npx playwright install --with-deps chromium
```

### Running Tests

#### Development (visible browser, watch mode)
```bash
npm run test:e2e:headed
```

#### CI/CD (headless, parallel workers)
```bash
npm run test:e2e
```

#### Debug mode (step-through debugging)
```bash
npm run test:e2e:debug
```

#### UI mode (interactive test explorer)
```bash
npm run test:e2e:ui
```

## Test Architecture

### Files
- **tests/e2e/helpers.ts** — Utility functions for common interactions (click region, select pattern, answer question, etc.)
- **tests/e2e/multitrack-isolation.spec.ts** — Main test suite for multi-track diagnostic workflows
- **playwright.config.ts** — Configuration (servers, browser, reporting)

### Key Test Scenarios

#### 1. Multi-Track Isolation (`multitrack-isolation.spec.ts`)
**Purpose:** Verify that adding a second finding doesn't contaminate questions from Track 1

**Flow:**
1. Select right_lower → honeycombing → subpleural
2. Answer traction/reticulation/architectural_distortion = YES
3. Add Another Finding
4. Select left_upper → ground_glass → central
5. Assert: Next question does NOT ask about Track 1 findings (traction, reticulation, bilateral, diffuse)
6. Assert: Next question SHOULD ask about Track 2-appropriate features (consolidation, nodule, cavity, etc.)
7. Generate report and verify both findings are separate (no mixed characteristics)

#### 2. Smoke Tests
- Application loads and initializes
- Pattern selection flow works
- Report generation produces valid output

#### 3. Console/Network Error Capture
- Detects console.error() calls
- Catches HTTP 400+ responses
- Fails test on critical errors

## Data-TestID Attributes (for E2E Element Selection)

### Lung Regions
```
data-testid="region-right-lower"
data-testid="region-left-lower"
data-testid="region-right-upper"
data-testid="region-left-upper"
```

### Patterns
```
data-testid="pattern-honeycombing"
data-testid="pattern-ground-glass"
data-testid="pattern-consolidation"
data-testid="pattern-reticulation"
data-testid="pattern-traction"
data-testid="pattern-nodules"
data-testid="pattern-cavity"
data-testid="pattern-pleural-thickening"
data-testid="pattern-pleural-effusion"
data-testid="pattern-centrilobular"
```

### Distributions
```
data-testid="distribution-subpleural"
data-testid="distribution-central"
data-testid="distribution-peribronchovascular"
data-testid="distribution-centrilobular"
data-testid="distribution-diffuse"
data-testid="distribution-uncertain"
```

### Answers
```
data-testid="answer-yes"      (for yes/no questions)
data-testid="answer-no"       (for yes/no questions)
data-testid="answer-VALUE"    (for feature-specific answers)
```

### Controls
```
data-testid="add-another-finding"    (SPRINT 6: Add new finding)
data-testid="mark-finding-complete"  (SPRINT 6: Complete and generate)
data-testid="generate-report"
data-testid="reset-workflow"
```

### Debug/Report
```
data-testid="current-question"       (Current question display)
data-testid="active-finding-id"      (Currently active finding ID)
data-testid="structured-findings-count" (Total findings in workflow)
data-testid="report-modal"           (Report display modal)
data-testid="report-impression"      (Full report content)
```

## Troubleshooting

### Tests hang or timeout
- Ensure backend is running: `uvicorn src.api.main:app --port 8000`
- Ensure frontend server is running: `python3 -m http.server 8080 --directory frontend`
- Check `playwright.config.ts` webServer timeout settings

### "No element found" errors
- Verify data-testid attribute exists in index.html or app.js
- Use `test:e2e:headed` to visually debug element locations
- Check browser DevTools console for rendering errors

### Report content validation fails
- Verify Russian clinical language is properly formatted
- Check that characteristics aren't mixed between tracks
- Look for forbidden text: "требуется дополнительная оплата", "nan", "error"

### Network/API errors
- Verify backend is responding: `curl http://localhost:8000/health`
- Check backend logs for validation errors
- Verify request payload in browser console before API call

## CI/CD Integration

### GitHub Actions Example
```yaml
- name: Install dependencies
  run: npm install

- name: Start backend
  run: uvicorn src.api.main:app --port 8000 &

- name: Start frontend
  run: python3 -m http.server 8080 --directory frontend &

- name: Wait for servers
  run: sleep 3

- name: Run E2E tests
  run: npm run test:e2e

- name: Upload results
  if: always()
  uses: actions/upload-artifact@v3
  with:
    name: playwright-report
    path: playwright-report/
    retention-days: 30
```

## Reports & Artifacts

After running tests:
- **HTML Report:** `playwright-report/index.html` — Visual test results
- **Trace Files:** `test-results/` — Detailed step traces with screenshots
- **Console Logs:** Check stdout/stderr during test run

## SPRINT 6 Implementation Status

✅ Playwright installed and configured
✅ data-testid attributes added to frontend (HTML + dynamically generated elements)
✅ E2E test suite created (multitrack-isolation.spec.ts)
✅ Helper utilities implemented (helpers.ts)
✅ Console error capture configured
✅ NPM scripts added for development and CI

## Next Steps

1. Run tests locally: `npm run test:e2e:headed`
2. Verify multi-track isolation test passes
3. Integrate into CI/CD pipeline
4. Add additional test scenarios for edge cases (location changes, edge patterns, etc.)

## User Feedback Loop

**No more manual console testing.** Each code change should be validated by E2E tests:
- Before modifying diagnostic logic → run tests
- After multi-finding changes → run multitrack-isolation test
- Before deployment → full test suite

This reduces clinical time spent on manual testing and enables faster iteration.
