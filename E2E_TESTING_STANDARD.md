# E2E Testing Standard — Medical Imaging Diagnostic System

**Effective:** 2026-06-24  
**Scope:** ALL features and bug fixes  
**Status:** MANDATORY

---

## Core Principle

> **NO FEATURE IS COMPLETE WITHOUT STRICT E2E TEST**

Doctor must never manually click UI to detect technical bugs.  
System must detect regressions autonomously.  
Every future Sprint must first create failing E2E test, then implement fix, then prove test passes.

---

## Strict E2E Test Requirements

### Test MUST FAIL on ANY of these conditions:

```javascript
// 1. Browser console errors
page.on('console', msg => {
  if (msg.type() === 'error') {
    throw new Error(`[CONSOLE ERROR] ${msg.text()}`);
  }
});

// 2. Page errors (uncaught exceptions)
page.on('pageerror', error => {
  throw new Error(`[PAGE ERROR] ${error.message}`);
});

// 3. Network errors (status >= 400)
page.on('response', response => {
  if (response.status() >= 400) {
    throw new Error(`[NETWORK ERROR] ${response.status()} ${response.url()}`);
  }
});

// 4. Visible "API Error" text anywhere on page
const errorVisible = await page.locator('text=API Error').isVisible().catch(() => false);
if (errorVisible) {
  throw new Error('[VISIBLE ERROR] "API Error" displayed on page');
}

// 5. Missing expected UI element
await expect(expectedElement).toBeVisible({ timeout: 5000 });

// 6. Missing question when expected
if (data.next_question === null && !data.completion_offered) {
  throw new Error('[WORKFLOW ERROR] Expected next_question but got null');
}

// 7. Missing completion card when expected
if (shouldShowCompletion && !completionCard.isVisible()) {
  throw new Error('[COMPLETION ERROR] Expected completion card but not visible');
}

// 8. Unexpected workflow reset
if (previousFindingCount !== currentFindingCount) {
  throw new Error('[RESET ERROR] Workflow unexpectedly reset finding list');
}
```

### Test MUST VALIDATE:

- ✅ HTTP status code (200 expected, abort on ≥400)
- ✅ No console errors
- ✅ No page errors  
- ✅ No "API Error" visible anywhere
- ✅ Response contains expected data
- ✅ UI elements render and are clickable
- ✅ Questions ask correctly
- ✅ Completion cards show when expected
- ✅ Navigation flow works (no unexpected resets)
- ✅ Multi-finding isolation preserved
- ✅ Location/pattern/characteristics tracked

---

## Test Structure Template

```typescript
import { test, expect, Page } from '@playwright/test';

test.describe('[SPRINT N] Feature Name', () => {
  
  test('feature does exactly X with Y inputs', async ({ page }) => {
    // 1. SETUP: Navigate and establish baseline
    await navigateTo(page);
    
    // 2. PRECONDITION ASSERTIONS: Verify clean state
    const errorInitial = await checkForErrors(page);
    expect(errorInitial).toBe(false);
    
    // 3. ACTION: Do the thing
    await page.locator('[data-testid="button-X"]').click();
    await page.waitForTimeout(500);
    
    // 4. IMMEDIATE SAFETY CHECKS
    await checkForConsolErrors(page);
    await checkForPageErrors(page);
    await checkForNetworkErrors(page);
    await checkForVisibleAPIError(page);
    
    // 5. RESPONSE VALIDATION
    const response = await page.evaluate(() => {
      return (window as any).__lastApiResponse;
    });
    expect(response.status).toBe('success');
    expect(response.data).toBeDefined();
    
    // 6. UI STATE VALIDATION
    await expect(page.locator('[data-testid="expected-element"]')).toBeVisible();
    const text = await page.textContent('[data-testid="expected-element"]');
    expect(text).toContain('expected text');
    
    // 7. WORKFLOW STATE VALIDATION
    const findings = await page.locator('[data-testid="finding-item"]').count();
    expect(findings).toBeGreaterThanOrEqual(1);
    
    // 8. INTERACTION VALIDATION
    const nextQuestion = await page.locator('[data-testid="current-question"]').isVisible();
    expect(nextQuestion).toBe(true);
    
    // 9. POST-ACTION SAFETY CHECKS (repeat 4)
    await checkForConsolErrors(page);
    await checkForPageErrors(page);
    await checkForNetworkErrors(page);
    await checkForVisibleAPIError(page);
  });
});

// Helper: Universal error detection
async function checkForConsolErrors(page: Page) {
  let consoleError = false;
  page.on('console', msg => {
    if (msg.type() === 'error') {
      console.error(`[CONSOLE ERROR] ${msg.text()}`);
      consoleError = true;
    }
  });
  expect(consoleError).toBe(false);
}

async function checkForPageErrors(page: Page) {
  let pageError = false;
  page.on('pageerror', error => {
    console.error(`[PAGE ERROR] ${error.message}`);
    pageError = true;
  });
  expect(pageError).toBe(false);
}

async function checkForNetworkErrors(page: Page) {
  let networkError = false;
  page.on('response', response => {
    if (response.status() >= 400) {
      console.error(`[NETWORK ERROR] ${response.status()} ${response.url()}`);
      networkError = true;
    }
  });
  expect(networkError).toBe(false);
}

async function checkForVisibleAPIError(page: Page) {
  const errorVisible = await page.locator('text=API Error').isVisible().catch(() => false);
  expect(errorVisible).toBe(false);
}
```

---

## Failing Test Requirements

### Every feature must start with a FAILING E2E test

```
1. Write E2E test for feature
   - Test describes expected behavior
   - Test fails because feature doesn't exist yet
   
2. Implement feature
   - Code only what test requires
   - No extra features, no gold-plating
   
3. Verify test passes
   - Run E2E tests
   - Verify all error checks pass
   - Zero console errors
   - Zero page errors
   - Zero network errors
   
4. Run full suite
   - pytest tests/ -q
   - npm run test:e2e
   - Zero regressions
```

### Commit must reference test

```
feat: implement feature X

Implements feature X as required by test_feature_x_works.

Verification:
- E2E test: PASS
- Unit tests: 446/477 passing (31 pre-existing)
- No console errors
- No page errors
- No network errors
```

---

## Error Detection Levels

### LEVEL 1: Silent Failures (❌ FORBIDDEN)
```javascript
// BAD: Exception caught and swallowed
try {
  await api.call();
} catch (e) {
  console.log('error happened');  // ❌ Test still passes!
}
```

### LEVEL 2: Logged But Passes (❌ FORBIDDEN)
```javascript
// BAD: Error logged but test passes
if (error) {
  logger.error(error);  // ❌ Test sees success
}
// Test continues and passes
```

### LEVEL 3: Detected and Fails (✅ REQUIRED)
```javascript
// GOOD: Error detected, test fails immediately
if (error) {
  throw new Error(`[API ERROR] ${error.message}`);
  // Test fails, doctor sees it
}
```

---

## Multi-Track Workflow E2E Validation

```typescript
test('multi-track workflow preserves finding isolation', async ({ page }) => {
  // TRACK 1: Add honeycombing
  await selectLocation('right_lower');
  await selectPattern('honeycombing');
  await selectDistribution('subpleural');
  
  // Verify Track 1 questions
  let track1Questions = [];
  for (let i = 0; i < 3; i++) {
    const q = await page.textContent('[data-testid="current-question"]');
    track1Questions.push(q);
    await page.locator('[data-testid="answer-yes"]').click();
    await page.waitForTimeout(300);
  }
  
  // TRACK 2: Add ground glass
  await page.locator('[data-testid="add-another-finding"]').click();
  await selectLocation('left_upper');
  await selectPattern('ground_glass');
  await selectDistribution('central');
  
  // ISOLATION CHECK: Track 2 questions should NOT contain Track 1 patterns
  const forbiddenTerms = track1Questions.map(q => q.toLowerCase());
  let track2Questions = [];
  for (let i = 0; i < 3; i++) {
    const q = await page.textContent('[data-testid="current-question"]');
    track2Questions.push(q);
    
    // FAIL if Track 1 term appears in Track 2
    const qLower = q.toLowerCase();
    for (const forbidden of forbiddenTerms) {
      if (qLower.includes(forbidden)) {
        throw new Error(`[ISOLATION FAILURE] Track 2 contains Track 1 term: ${forbidden}`);
      }
    }
    
    await page.locator('[data-testid="answer-yes"]').click();
    await page.waitForTimeout(300);
  }
  
  // SAFETY CHECKS
  await checkForConsolErrors(page);
  await checkForPageErrors(page);
  await checkForNetworkErrors(page);
  await checkForVisibleAPIError(page);
});
```

---

## Completion Card E2E Validation

```typescript
test('completion card shows when finding is sufficient', async ({ page }) => {
  // Setup
  await selectLocation('left_upper');
  await selectPattern('ground_glass');
  
  // Answer minimum characteristics
  for (let i = 0; i < 2; i++) {
    const hasCard = await page.locator('[data-testid="completion-card"]').isVisible().catch(() => false);
    if (hasCard) break;
    
    await page.locator('[data-testid="answer-yes"]').click();
    await page.waitForTimeout(300);
  }
  
  // VALIDATION: Card must exist and be visible
  await expect(page.locator('[data-testid="completion-card"]')).toBeVisible();
  
  // VALIDATION: Card must have all required elements
  await expect(page.locator('[data-testid="completion-title"]')).toBeVisible();
  await expect(page.locator('[data-testid="completion-confidence"]')).toBeVisible();
  await expect(page.locator('[data-testid="completion-btn-complete"]')).toBeVisible();
  await expect(page.locator('[data-testid="completion-btn-continue"]')).toBeVisible();
  await expect(page.locator('[data-testid="completion-btn-add"]')).toBeVisible();
  
  // INTERACTION: Click Continue
  await page.locator('[data-testid="completion-btn-continue"]').click();
  await page.waitForTimeout(300);
  
  // VALIDATION: Card must be gone
  const cardVisible = await page.locator('[data-testid="completion-card"]').isVisible().catch(() => false);
  expect(cardVisible).toBe(false);
  
  // VALIDATION: Workflow must continue (questions or completion)
  const hasQuestion = await page.locator('[data-testid="current-question"]').isVisible().catch(() => false);
  const hasCompletion = await page.locator('[data-testid="completion-card"]').isVisible().catch(() => false);
  expect(hasQuestion || hasCompletion).toBe(true);
  
  // SAFETY CHECKS
  await checkForConsolErrors(page);
  await checkForPageErrors(page);
  await checkForNetworkErrors(page);
  await checkForVisibleAPIError(page);
});
```

---

## Regression Detection Automation

```typescript
// Global test setup
test.beforeEach(async ({ page }) => {
  // Capture baseline state
  const errors = [];
  const pageErrors = [];
  const networkErrors = [];
  
  page.on('console', msg => {
    if (msg.type() === 'error') errors.push(msg.text());
  });
  
  page.on('pageerror', error => {
    pageErrors.push(error.message);
  });
  
  page.on('response', response => {
    if (response.status() >= 400) {
      networkErrors.push(`${response.status()} ${response.url()}`);
    }
  });
  
  // Store for assertion
  (page as any).__errors = errors;
  (page as any).__pageErrors = pageErrors;
  (page as any).__networkErrors = networkErrors;
});

test.afterEach(async ({ page }) => {
  // Assert zero errors for EVERY test
  const errors = (page as any).__errors || [];
  const pageErrors = (page as any).__pageErrors || [];
  const networkErrors = (page as any).__networkErrors || [];
  
  if (errors.length > 0) {
    throw new Error(`[CONSOLE ERRORS] ${errors.join('\n')}`);
  }
  if (pageErrors.length > 0) {
    throw new Error(`[PAGE ERRORS] ${pageErrors.join('\n')}`);
  }
  if (networkErrors.length > 0) {
    throw new Error(`[NETWORK ERRORS] ${networkErrors.join('\n')}`);
  }
});
```

---

## Acceptance Criteria Checklist

Every feature MUST have a test that validates ALL of these:

- [ ] HTTP status code is 200 (not 4xx or 5xx)
- [ ] No errors in browser console
- [ ] No uncaught page errors
- [ ] No "API Error" visible on page
- [ ] Expected UI elements render
- [ ] Expected questions ask
- [ ] Expected completion cards show
- [ ] Navigation doesn't reset unexpectedly
- [ ] Multi-track findings isolated
- [ ] Location context preserved
- [ ] Pattern correctly identified
- [ ] Characteristics tracked
- [ ] Report generated successfully
- [ ] No swallowed exceptions

---

## Example: Recent Fix (Multi-Track HTTP 500)

### Test BEFORE fix (should FAIL):
```typescript
test('multi-track honeycombing + ground_glass generates report', async ({ page }) => {
  // Select finding 1: honeycombing right_lower subpleural
  // Select finding 2: ground_glass left_upper peribronchovascular
  
  // THIS WOULD FAIL WITH HTTP 500:
  await checkForPageErrors(page);  // ✅ Detects HTTP 500
  await checkForNetworkErrors(page);  // ✅ Detects HTTP 500
  await checkForVisibleAPIError(page);  // ✅ Detects "API Error"
  
  // Test fails immediately → developer sees bug
});
```

### After fix:
```
✅ Test passes
✅ No page errors
✅ No network errors
✅ No visible API error
✅ Report generated
✅ Multi-track report shows both findings
```

---

## Going Forward

**Every PR must include:**

1. ✅ E2E test (initially failing)
2. ✅ Implementation
3. ✅ E2E test now passing
4. ✅ Full test suite: `pytest + npm run test:e2e`
5. ✅ No console errors
6. ✅ No page errors
7. ✅ No network errors

**No exceptions. No compromises.**

---

**Approved by:** Medical Imaging System Team  
**Effective:** 2026-06-24  
**Enforcement:** MANDATORY for all future work
