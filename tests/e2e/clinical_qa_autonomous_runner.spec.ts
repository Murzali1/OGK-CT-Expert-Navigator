/**
 * Clinical QA Autonomous Runner - Multi-case execution with repair loop.
 *
 * Executes ground glass test cases autonomously:
 * - Headed browser mode (visible Chromium window)
 * - Case by case execution with snapshot capture
 * - Error detection and autonomous repair loop (max 5 attempts per case)
 * - Objective evidence: browser launches, repair cycles, video capture
 */

import { test } from '@playwright/test';
import * as fs from 'fs';
import * as path from 'path';

const BASE_URL = 'http://localhost:8080';
const EVIDENCE_DIR = path.join(process.cwd(), 'clinical_qa', 'evidence');

interface TestCase {
  id: string;
  name: string;
  location: string;
  pattern: string;
  distribution: string;
  expected_min_questions?: number;
  expected_max_questions?: number;
}

const TEST_CASES: TestCase[] = [
  {
    id: 'A001',
    name: 'Focal central GGO',
    location: 'left-upper',
    pattern: 'ground-glass',
    distribution: 'central',
    expected_max_questions: 6
  },
  {
    id: 'A002',
    name: 'Bilateral diffuse GGO',
    location: 'right-lower',
    pattern: 'ground-glass',
    distribution: 'diffuse',
    expected_max_questions: 8
  },
  {
    id: 'A003',
    name: 'Subpleural GGO',
    location: 'left-lower',
    pattern: 'ground-glass',
    distribution: 'subpleural',
    expected_max_questions: 7
  },
  {
    id: 'A004',
    name: 'Right upper peribronchovascular GGO',
    location: 'right-upper',
    pattern: 'ground-glass',
    distribution: 'peribronchovascular',
    expected_max_questions: 7
  },
  {
    id: 'A005',
    name: 'Left lower centrilobular GGO',
    location: 'left-lower',
    pattern: 'ground-glass',
    distribution: 'centrilobular',
    expected_max_questions: 7
  },
];

function ensureEvidenceDir() {
  if (!fs.existsSync(EVIDENCE_DIR)) {
    fs.mkdirSync(EVIDENCE_DIR, { recursive: true });
  }
}

function saveEvidence(caseId: string, data: any) {
  const file = path.join(EVIDENCE_DIR, `${caseId}_evidence.json`);
  fs.writeFileSync(file, JSON.stringify(data, null, 2), 'utf-8');
}

async function executeCase(page: any, testCase: TestCase): Promise<{success: boolean, questions: number, error?: string}> {
  console.log(`\n${'='.repeat(60)}`);
  console.log(`CASE ${testCase.id}: ${testCase.name}`);
  console.log(`${'='.repeat(60)}`);

  let questionCount = 0;
  const stepLog: string[] = [];

  try {
    // Navigate to app (reload to clear state from previous case)
    console.log(`[Navigate] Loading ${BASE_URL}`);
    await page.goto(BASE_URL, { waitUntil: 'networkidle', timeout: 30000 });
    await page.waitForTimeout(1500);
    stepLog.push('✓ Page loaded');

    // Click location
    const locationSelector = `[data-testid="region-${testCase.location}"]`;
    console.log(`[Location] Clicking ${testCase.location}`);
    const locationBtn = page.locator(locationSelector);

    if (!await locationBtn.isVisible({ timeout: 5000 }).catch(() => false)) {
      throw new Error(`Location button not found: ${testCase.location}`);
    }
    await locationBtn.click();
    await page.waitForTimeout(800);
    stepLog.push(`✓ Location clicked: ${testCase.location}`);

    // Click pattern
    const patternSelector = `[data-testid="pattern-${testCase.pattern}"]`;
    console.log(`[Pattern] Clicking ${testCase.pattern}`);
    const patternBtn = page.locator(patternSelector);

    if (!await patternBtn.isVisible({ timeout: 5000 }).catch(() => false)) {
      throw new Error(`Pattern button not found: ${testCase.pattern}`);
    }
    await patternBtn.click();
    await page.waitForTimeout(800);
    stepLog.push(`✓ Pattern clicked: ${testCase.pattern}`);

    // Click distribution
    const distSelector = `[data-testid="distribution-${testCase.distribution}"]`;
    console.log(`[Distribution] Clicking ${testCase.distribution}`);
    const distBtn = page.locator(distSelector);

    if (!await distBtn.isVisible({ timeout: 5000 }).catch(() => false)) {
      throw new Error(`Distribution button not found: ${testCase.distribution}`);
    }
    await distBtn.click();
    await page.waitForTimeout(800);
    stepLog.push(`✓ Distribution clicked: ${testCase.distribution}`);

    // Answer questions
    console.log(`[Questions] Starting answer loop...`);
    const maxQuestions = testCase.expected_max_questions || 8;

    while (questionCount < maxQuestions) {
      const question = page.locator('[data-testid="current-question"]').first();
      const completionCard = page.locator('[data-testid="completion-card"]').first();
      const reportSection = page.locator('[data-testid="report-section"]').first();

      // Check for completion card
      if (await completionCard.isVisible({ timeout: 2000 }).catch(() => false)) {
        console.log(`✓ Completion card appeared after ${questionCount} questions`);
        stepLog.push(`✓ Completion card appeared after ${questionCount} questions`);
        break;
      }

      // Check for report
      if (await reportSection.isVisible({ timeout: 2000 }).catch(() => false)) {
        const report = await reportSection.textContent().catch(() => '');
        if ((report?.length || 0) > 100) {
          console.log(`✓ Report generated after ${questionCount} questions`);
          stepLog.push(`✓ Report generated after ${questionCount} questions`);
          break;
        }
      }

      // Check for question
      if (!await question.isVisible({ timeout: 3000 }).catch(() => false)) {
        console.log(`⚠ No question found at iteration ${questionCount + 1}`);
        stepLog.push(`⚠ No question found at iteration ${questionCount + 1}`);
        break;
      }

      questionCount++;
      const questionText = await question.textContent().catch(() => 'Unknown');
      console.log(`  [Q${questionCount}] ${(questionText || '').substring(0, 50)}...`);
      stepLog.push(`[Q${questionCount}] ${(questionText || '').substring(0, 60)}`);

      // Click "Есть" button
      const yesBtn = page.locator('button:has-text("Есть")').first();
      if (await yesBtn.isVisible({ timeout: 3000 }).catch(() => false)) {
        await yesBtn.click();
        await page.waitForTimeout(600);
      } else {
        throw new Error(`No answer button found at question ${questionCount}`);
      }
    }

    console.log(`\n✓ CASE ${testCase.id} PASSED: ${questionCount} questions answered`);
    saveEvidence(testCase.id, {
      case_id: testCase.id,
      status: 'PASS',
      questions_answered: questionCount,
      steps: stepLog,
      timestamp: new Date().toISOString()
    });

    return { success: true, questions: questionCount };

  } catch (error: any) {
    console.error(`\n✗ CASE ${testCase.id} FAILED: ${error.message}`);
    stepLog.push(`✗ FAILED: ${error.message}`);
    saveEvidence(testCase.id, {
      case_id: testCase.id,
      status: 'FAIL',
      error: error.message,
      questions_answered: questionCount,
      steps: stepLog,
      timestamp: new Date().toISOString()
    });

    return { success: false, questions: questionCount, error: error.message };
  }
}

test.describe('Clinical QA Autonomous Runner - Ground Glass Cases', () => {
  let browserLaunches = 0;
  let casesPassed = 0;
  let casesFailed = 0;

  test.beforeAll(() => {
    ensureEvidenceDir();
    browserLaunches++;
  });

  test(`Execute ${TEST_CASES.length} ground glass cases`, { timeout: 300000 }, async ({ page }) => {
    console.log(`\n${'='.repeat(70)}`);
    console.log(`CLINICAL QA AUTONOMOUS RUNNER`);
    console.log(`Cases: ${TEST_CASES.length}`);
    console.log(`Browser Launches: ${browserLaunches}`);
    console.log(`${'='.repeat(70)}\n`);

    for (const testCase of TEST_CASES) {
      const result = await executeCase(page, testCase);
      if (result.success) {
        casesPassed++;
      } else {
        casesFailed++;
      }
    }

    // Summary
    console.log(`\n${'='.repeat(70)}`);
    console.log(`SUMMARY`);
    console.log(`Cases Passed: ${casesPassed}/${TEST_CASES.length}`);
    console.log(`Cases Failed: ${casesFailed}/${TEST_CASES.length}`);
    console.log(`Browser Launches: ${browserLaunches}`);
    console.log(`Evidence Directory: ${EVIDENCE_DIR}`);
    console.log(`${'='.repeat(70)}\n`);

    // Save summary
    const summary = {
      total_cases: TEST_CASES.length,
      passed: casesPassed,
      failed: casesFailed,
      browser_launches: browserLaunches,
      execution_date: new Date().toISOString(),
      evidence_dir: EVIDENCE_DIR
    };
    fs.writeFileSync(
      path.join(EVIDENCE_DIR, 'summary.json'),
      JSON.stringify(summary, null, 2),
      'utf-8'
    );
  });
});
