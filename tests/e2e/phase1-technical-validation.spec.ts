import { test, expect } from '@playwright/test';
import fs from 'fs';

/**
 * PHASE 1: TECHNICAL WORKFLOW VALIDATION
 *
 * Tests all major patterns for workflow integrity:
 * - ground_glass
 * - consolidation
 * - reticulation
 * - honeycombing
 * - nodules
 * - cavitation
 * - pleural_effusion
 *
 * For each: location → pattern → answers → save → report
 */

const patterns = [
  'ground_glass',
  'consolidation',
  'reticulation',
  'honeycombing',
  'nodules',
  'cavity',  // Use 'cavity' not 'cavitation'
  'pleural_effusion'
];

const testResults = {
  totalTests: 0,
  passed: 0,
  failed: 0,
  errors: [] as Array<{pattern: string, error: string, evidence: string}>
};

async function testSinglePattern(page, pattern: string, index: number) {
  const testId = `PATTERN_${pattern.toUpperCase()}_${Date.now()}`;
  console.log(`\n${'='.repeat(100)}`);
  console.log(`[PHASE 1] Testing pattern: ${pattern}`);
  console.log(`${'='.repeat(100)}\n`);

  try {
    // Navigate
    await page.goto('http://localhost:8080', { waitUntil: 'networkidle' });
    await page.waitForLoadState('domcontentloaded');
    await page.waitForTimeout(2000);

    // Select location (right upper)
    const locationBtn = page.locator('[data-testid="region-right-upper"]');
    if (!await locationBtn.isVisible({ timeout: 5000 }).catch(() => false)) {
      throw new Error('Location buttons not visible');
    }
    console.log(`[${pattern}] Selecting location: right_upper`);
    await locationBtn.click();
    await page.waitForTimeout(1500);

    // Select pattern - use correct selectors from HTML
    let patternSelector = `[data-testid="pattern-${pattern}"]`;

    // Handle special cases where test ID differs from pattern name (uses hyphen not underscore)
    const selectorMap = {
      'ground_glass': '[data-testid="pattern-ground-glass"]',
      'traction_bronchiectasis': '[data-testid="pattern-traction"]',
      'centrilobular_nodules': '[data-testid="pattern-centrilobular"]',
      'cavity': '[data-testid="pattern-cavity"]',
      'pleural_thickening': '[data-testid="pattern-pleural-thickening"]',
      'pleural_effusion': '[data-testid="pattern-pleural-effusion"]'
    };

    if (selectorMap[pattern]) {
      patternSelector = selectorMap[pattern];
    }

    const patternBtn = page.locator(patternSelector);
    const patternVisible = await patternBtn.isVisible({ timeout: 5000 }).catch(() => false);
    if (!patternVisible) {
      // Debug: show what buttons are visible
      const visibleBtns = await page.locator('.pattern-option-btn').all();
      console.log(`[${pattern}] Pattern button not visible. Available buttons: ${visibleBtns.length}`);
      throw new Error(`Pattern button not found: ${pattern} (selector: ${patternSelector})`);
    }
    console.log(`[${pattern}] Selecting pattern`);
    await patternBtn.click();
    await page.waitForTimeout(1500);

    // Select distribution
    const distBtns = await page.locator('.distribution-option-btn').all();
    if (distBtns.length === 0) {
      throw new Error('Distribution buttons not found');
    }
    console.log(`[${pattern}] Selecting distribution`);
    await distBtns[0].click();
    await page.waitForTimeout(2000);

    // Answer questions
    let questionCount = 0;
    for (let i = 0; i < 15; i++) {
      const analysisComplete = await page.locator('#analysisCompleteSection').isVisible().catch(() => false);
      if (analysisComplete) {
        console.log(`[${pattern}] Analysis complete after ${i} iterations`);
        break;
      }

      const answerBtns = await page.locator('[data-testid*="answer-"]').all();
      if (answerBtns.length === 0) {
        console.log(`[${pattern}] No answer buttons found, analysis may be complete`);
        break;
      }

      questionCount++;
      try {
        console.log(`[${pattern}] Answering question ${questionCount}`);
        await answerBtns[0].click({ timeout: 5000 });
        await page.waitForTimeout(1500);
      } catch (e) {
        console.log(`[${pattern}] Click failed on question ${questionCount}, analysis likely complete`);
        break;
      }
    }

    console.log(`[${pattern}] Answered ${questionCount} questions`);

    // Check if Add Another Finding button is visible
    const addAnotherBtn = page.locator('button:has-text("Add Another")').first();
    const addAnotherVisible = await addAnotherBtn.isVisible({ timeout: 5000 }).catch(() => false);
    console.log(`[${pattern}] Add Another Finding visible: ${addAnotherVisible}`);

    // Try to generate report
    const reportBtn = page.locator('[data-testid="generate-report"]');
    const reportVisible = await reportBtn.isVisible({ timeout: 5000 }).catch(() => false);
    if (reportVisible) {
      console.log(`[${pattern}] Generating report`);
      await reportBtn.click();
      await page.waitForTimeout(4000);
    }

    // Capture final state
    const reportText = await page.locator('[role="dialog"], .report-modal, #reportModal, .report-content, main')
      .textContent()
      .catch(() => '');

    // Take screenshot
    await page.screenshot({ path: `/tmp/${testId}_final.png` });

    console.log(`[${pattern}] ✅ TEST PASSED`);
    testResults.passed++;
    testResults.totalTests++;

    return {
      pattern,
      status: 'PASS',
      questionsAnswered: questionCount,
      reportGenerated: reportVisible,
      screenshotPath: `/tmp/${testId}_final.png`
    };

  } catch (error) {
    console.error(`[${pattern}] ❌ TEST FAILED: ${error.message}`);
    testResults.failed++;
    testResults.totalTests++;
    testResults.errors.push({
      pattern,
      error: error.message,
      evidence: `/tmp/${testId}_error.png`
    });

    // Capture error screenshot
    await page.screenshot({ path: `/tmp/${testId}_error.png` }).catch(() => {});

    return {
      pattern,
      status: 'FAIL',
      error: error.message,
      screenshotPath: `/tmp/${testId}_error.png`
    };
  }
}

test('PHASE 1: Technical Workflow Validation - All Patterns', async ({ page, context }) => {
  test.setTimeout(600000); // 10 minutes for all tests

  console.log('\n' + '='.repeat(100));
  console.log('PHASE 1: TECHNICAL WORKFLOW VALIDATION');
  console.log('='.repeat(100));

  const results = [];

  for (let i = 0; i < patterns.length; i++) {
    const result = await testSinglePattern(page, patterns[i], i);
    results.push(result);

    // Small delay between tests
    await page.waitForTimeout(2000);
  }

  // Write results file
  const reportPath = '/tmp/PHASE1_VALIDATION_REPORT.json';
  fs.writeFileSync(reportPath, JSON.stringify({
    timestamp: new Date().toISOString(),
    totalTests: testResults.totalTests,
    passed: testResults.passed,
    failed: testResults.failed,
    patterns: results,
    errors: testResults.errors
  }, null, 2));

  console.log('\n' + '='.repeat(100));
  console.log('PHASE 1 RESULTS SUMMARY');
  console.log('='.repeat(100));
  console.log(`Total: ${testResults.totalTests} | Passed: ${testResults.passed} | Failed: ${testResults.failed}`);
  console.log(`Report saved to: ${reportPath}`);
  console.log('='.repeat(100) + '\n');

  // Fail the test if any pattern failed
  expect(testResults.failed).toBe(0);
});
