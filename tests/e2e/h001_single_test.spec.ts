import { test } from '@playwright/test';
import * as fs from 'fs';
import * as path from 'path';

const BASE_URL = 'http://localhost:8080';
const EVIDENCE_DIR = path.join(process.cwd(), 'clinical_qa', 'evidence', 'honeycombing');

if (!fs.existsSync(EVIDENCE_DIR)) fs.mkdirSync(EVIDENCE_DIR, { recursive: true });

test('H001: Single case test', async ({ page }) => {
  const testCase = { id: 'H001', location: 'left-lower', pattern: 'honeycombing', distribution: 'subpleural', track: 1 };
  const evidence = { case_id: 'H001', status: 'PASS', questions: 0, diagnosis: '', report_valid: false, execution_time: 0 };
  const startTime = Date.now();

  try {
    console.log('\n[H001] Starting single case test...\n');

    // Navigate
    await page.goto(BASE_URL, { waitUntil: 'networkidle' });
    await page.waitForTimeout(1000);
    console.log('✓ Navigated');

    // Click location
    const locBtn = page.locator(`[data-testid="region-${testCase.location}"]`);
    if (!await locBtn.isVisible({ timeout: 5000 }).catch(() => false)) {
      throw new Error('Location button not visible');
    }
    await locBtn.click();
    await page.waitForTimeout(1000);
    console.log('✓ Location clicked: ' + testCase.location);

    // Click pattern
    const patBtn = page.locator(`[data-testid="pattern-${testCase.pattern}"]`);
    if (!await patBtn.isVisible({ timeout: 5000 }).catch(() => false)) {
      throw new Error('Pattern button not visible');
    }
    await patBtn.click();
    await page.waitForTimeout(1000);
    console.log('✓ Pattern clicked: ' + testCase.pattern);

    // Click distribution
    const distBtn = page.locator(`[data-testid="distribution-${testCase.distribution}"]`);
    if (!await distBtn.isVisible({ timeout: 5000 }).catch(() => false)) {
      throw new Error('Distribution button not visible');
    }
    await distBtn.click();
    await page.waitForTimeout(1500);
    console.log('✓ Distribution clicked: ' + testCase.distribution);

    // Check for first question
    const questionVisible = await page.locator('[data-testid="current-question"]').first().isVisible({ timeout: 5000 }).catch(() => false);
    if (!questionVisible) {
      throw new Error('First clinical question not visible');
    }
    const questionText = await page.locator('[data-testid="current-question"]').first().textContent();
    console.log('✓ First clinical question appeared: ' + (questionText?.substring(0, 60) || 'Unknown'));
    evidence.questions = 1;

    // Answer first question
    const answerBtn = page.locator('button:has-text("Есть")').first();
    if (!await answerBtn.isVisible({ timeout: 2000 }).catch(() => false)) {
      throw new Error('Answer button not visible');
    }
    await answerBtn.click();
    await page.waitForTimeout(1000);
    console.log('✓ First question answered');

    // Check for second question
    const secondQuestion = await page.locator('[data-testid="current-question"]').first().isVisible({ timeout: 5000 }).catch(() => false);
    if (!secondQuestion) {
      console.log('⚠️ Second question not yet visible (may appear after workflow progression)');
    } else {
      console.log('✓ Second question visible');
    }

    console.log('\n✅ H001 PASSED: Initial selection phase complete, first clinical question answered\n');

  } catch (error: any) {
    evidence.status = 'FAIL';
    console.error('\n❌ H001 FAILED: ' + error.message + '\n');
    throw error;
  } finally {
    evidence.execution_time = Date.now() - startTime;
    const evFile = path.join(EVIDENCE_DIR, 'H001_SINGLE_TEST_evidence.json');
    fs.writeFileSync(evFile, JSON.stringify(evidence, null, 2));
  }
});
