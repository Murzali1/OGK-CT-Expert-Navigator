/**
 * Clinical QA Ground Glass Runner - Real browser execution with snapshot capture.
 *
 * Executes first 5 ground glass test cases via real Playwright browser.
 * Captures full UI state after each step as JSON snapshot.
 * Saves snapshots for agent evaluation.
 */

import { test, expect, Page } from '@playwright/test';
import * as fs from 'fs';
import * as path from 'path';
import * as yaml from 'js-yaml';

// Configuration
const BASE_URL = 'http://localhost:8080';
const SNAPSHOTS_DIR = path.join(process.cwd(), 'clinical_qa', 'snapshots');
const CASES_FILE = path.join(process.cwd(), 'clinical_qa', 'cases', 'ground_glass_5_minimal.yaml');
const MAX_CASES_FIRST_RUN = 5;

interface TestCase {
  id: string;
  name: string;
  pattern: string;
  characteristics: Record<string, any>;
  expected_diagnosis: string[];
  forbidden_diagnosis: string[];
  min_questions?: number;
  max_questions?: number;
}

interface UISnapshot {
  case_id: string;
  step: number;
  timestamp: string;
  active_finding_id: string;
  structured_findings_count: number;
  current_question_text: string;
  current_question_target_feature: string;
  answer_buttons_text: string[];
  answer_buttons_visible: boolean;
  visible_report_text: string;
  completion_card_visible: boolean;
  completion_card_text?: string;
  console_errors: string[];
  network_errors: string[];
  page_errors: string[];
  http_status: number;
  url: string;
}

// Load test cases from YAML
function loadTestCases(): TestCase[] {
  const yamlContent = fs.readFileSync(CASES_FILE, 'utf-8');
  const data = yaml.load(yamlContent) as { cases: TestCase[] };
  return data.cases.slice(0, MAX_CASES_FIRST_RUN);
}

// Ensure snapshots directory exists
function ensureSnapshotsDir() {
  if (!fs.existsSync(SNAPSHOTS_DIR)) {
    fs.mkdirSync(SNAPSHOTS_DIR, { recursive: true });
  }
}

// Capture full UI state as snapshot
async function captureSnapshot(
  page: Page,
  caseId: string,
  stepNum: number
): Promise<UISnapshot> {
  // INSTRUMENTATION HELPER
  const probe = (label: string) => {
    console.log(`[SNAPSHOT PROBE] ${caseId} ${label} closed=${page.isClosed()} url=${page.isClosed() ? 'CLOSED' : page.url()}`);
    if (page.isClosed()) {
      console.error(`PAGE CLOSED INSIDE captureSnapshot AT: ${label}`);
      return true;
    }
    return false;
  };

  const consoleErrors: string[] = [];
  const pageErrors: string[] = [];
  const networkErrors: string[] = [];

  // Capture console errors
  page.on('console', msg => {
    if (msg.type() === 'error') {
      consoleErrors.push(msg.text());
    }
  });

  // Capture page errors
  page.on('pageerror', error => {
    pageErrors.push(error.message);
  });

  // Capture network errors
  page.on('response', response => {
    if (response.status() >= 400) {
      networkErrors.push(`${response.status()} ${response.url()}`);
    }
  });

  // PROBE 1: Before questionElement locator
  if (probe('1-before-question-locator')) return { case_id: caseId, step: stepNum, error: 'PAGE_CLOSED_AT_1' } as any;

  // Extract current question
  const questionElement = await page.locator('[data-testid="current-question"]').first();

  // PROBE 2: After questionElement locator before textContent
  if (probe('2-after-question-locator-before-textContent')) return { case_id: caseId, step: stepNum, error: 'PAGE_CLOSED_AT_2' } as any;

  const questionText = await questionElement.textContent().catch(() => '');

  // PROBE 3: After questionElement.textContent()
  if (probe('3-after-question-textContent')) return { case_id: caseId, step: stepNum, error: 'PAGE_CLOSED_AT_3' } as any;

  // Extract target feature from debug info
  // PROBE 4: Before page.evaluate for target feature
  if (probe('4-before-evaluate-target-feature')) return { case_id: caseId, step: stepNum, error: 'PAGE_CLOSED_AT_4' } as any;

  const targetFeature = await page.evaluate(() => {
    const elem = document.querySelector('[data-target-feature]');
    return elem?.getAttribute('data-target-feature') || '';
  }).catch(() => '');

  // PROBE 5: After page.evaluate for target feature
  if (probe('5-after-evaluate-target-feature')) return { case_id: caseId, step: stepNum, error: 'PAGE_CLOSED_AT_5' } as any;

  // Extract answer buttons
  // PROBE 6: Before page.locator for answer buttons
  if (probe('6-before-answer-buttons-locator')) return { case_id: caseId, step: stepNum, error: 'PAGE_CLOSED_AT_6' } as any;

  const answerButtons = await page.locator('button:has-text("Есть"), button:has-text("Нет"), button:has-text("Сомневаюсь"), button:has-text("Basic"), button:has-text("Bilateral"), button:has-text("Diffuse")').all();

  // PROBE 7: After page.locator.all() for answer buttons
  if (probe('7-after-answer-buttons-locator')) return { case_id: caseId, step: stepNum, error: 'PAGE_CLOSED_AT_7' } as any;

  const answerTexts: string[] = [];
  for (const btn of answerButtons) {
    const text = await btn.textContent();
    if (text) answerTexts.push(text.trim());
  }

  // PROBE 8: After answer buttons textContent extraction
  if (probe('8-after-answer-buttons-textContent')) return { case_id: caseId, step: stepNum, error: 'PAGE_CLOSED_AT_8' } as any;

  // Check completion card - SAFE: check count() before accessing
  // PROBE 9: Before completion card count check
  if (probe('9-before-completion-card-count')) return { case_id: caseId, step: stepNum, error: 'PAGE_CLOSED_AT_9' } as any;

  const completionCardCount = await page.locator('[data-testid="completion-card"]').count();

  // PROBE 10: After completion card count check
  if (probe('10-after-completion-card-count')) return { case_id: caseId, step: stepNum, error: 'PAGE_CLOSED_AT_10' } as any;

  let completionVisible = false;
  let completionText = '';

  if (completionCardCount > 0) {
    const completionCard = await page.locator('[data-testid="completion-card"]').first();

    // PROBE 11: After completion card locator before isVisible
    if (probe('11-after-completion-card-locator-before-isVisible')) return { case_id: caseId, step: stepNum, error: 'PAGE_CLOSED_AT_11' } as any;

    completionVisible = await completionCard.isVisible().catch(() => false);

    // PROBE 12: After completionCard.isVisible()
    if (probe('12-after-completion-card-isVisible')) return { case_id: caseId, step: stepNum, error: 'PAGE_CLOSED_AT_12' } as any;

    completionText = completionVisible ? await completionCard.textContent().catch(() => '') : '';
  }

  // PROBE 12b: After completion card handling (safe)
  if (probe('12b-after-completion-card-safe')) return { case_id: caseId, step: stepNum, error: 'PAGE_CLOSED_AT_12b' } as any;

  // Extract visible report - SAFE: check count() before accessing
  // PROBE 13: Before report section count check
  if (probe('13-before-report-section-count')) return { case_id: caseId, step: stepNum, error: 'PAGE_CLOSED_AT_13' } as any;

  const reportSectionCount = await page.locator('[data-testid="report-section"]').count();

  // PROBE 14: After report section count check
  if (probe('14-after-report-section-count')) return { case_id: caseId, step: stepNum, error: 'PAGE_CLOSED_AT_14' } as any;

  let reportText = '';

  if (reportSectionCount > 0) {
    const reportElement = await page.locator('[data-testid="report-section"]').first();

    // PROBE 15: After report element locator before textContent
    if (probe('15-after-report-locator-before-textContent')) return { case_id: caseId, step: stepNum, error: 'PAGE_CLOSED_AT_15' } as any;

    reportText = await reportElement.textContent().catch(() => '');

    // PROBE 16: After report element textContent
    if (probe('16-after-report-textContent')) return { case_id: caseId, step: stepNum, error: 'PAGE_CLOSED_AT_16' } as any;
  } else {
    // PROBE 16-alt: report-section doesn't exist yet, skipping
    if (probe('16-alt-no-report-section')) return { case_id: caseId, step: stepNum, error: 'PAGE_CLOSED_AT_16_ALT' } as any;
  }

  // PROBE 17: After report handling (safe)
  if (probe('17-after-report-safe')) return { case_id: caseId, step: stepNum, error: 'PAGE_CLOSED_AT_17' } as any;

  // Get structured findings count
  // PROBE 18: Before page.evaluate for findings count
  if (probe('18-before-evaluate-findings-count')) return { case_id: caseId, step: stepNum, error: 'PAGE_CLOSED_AT_18' } as any;

  const findingsCount = await page.evaluate(() => {
    const findings = document.querySelectorAll('[data-testid^="structured-finding-"]');
    return findings.length;
  }).catch(() => 0);

  // PROBE 19: After page.evaluate for findings count
  if (probe('19-after-evaluate-findings-count')) return { case_id: caseId, step: stepNum, error: 'PAGE_CLOSED_AT_19' } as any;

  // Get active finding ID
  // PROBE 20: Before page.evaluate for active finding ID
  if (probe('20-before-evaluate-active-finding-id')) return { case_id: caseId, step: stepNum, error: 'PAGE_CLOSED_AT_20' } as any;

  const activeFindingId = await page.evaluate(() => {
    const elem = document.querySelector('[data-active-finding-id]');
    return elem?.getAttribute('data-active-finding-id') || '';
  }).catch(() => '');

  // PROBE 21: After page.evaluate for active finding ID
  if (probe('21-after-evaluate-active-finding-id')) return { case_id: caseId, step: stepNum, error: 'PAGE_CLOSED_AT_21' } as any;

  // Get HTTP status from page's response
  let httpStatus = 200;
  // Do not reload page inside captureSnapshot.
  // The page is already loaded by executeCase().
  // Reloading here resets workflow state and breaks Doctor Emulator.

  // PROBE 20: Before snapshot object creation
  if (probe('20-before-snapshot-object-creation')) return { case_id: caseId, step: stepNum, error: 'PAGE_CLOSED_AT_20' } as any;

  const snapshot: UISnapshot = {
    case_id: caseId,
    step: stepNum,
    timestamp: new Date().toISOString(),
    active_finding_id: activeFindingId,
    structured_findings_count: findingsCount,
    current_question_text: questionText?.trim() || '',
    current_question_target_feature: targetFeature,
    answer_buttons_text: answerTexts,
    answer_buttons_visible: answerTexts.length > 0,
    visible_report_text: reportText?.trim() || '',
    completion_card_visible: completionVisible,
    completion_card_text: completionText?.trim(),
    console_errors: consoleErrors,
    network_errors: networkErrors,
    page_errors: pageErrors,
    http_status: httpStatus,
    url: page.url(),
  };

  // PROBE 21: Before returning snapshot
  if (probe('21-before-return-snapshot')) return { case_id: caseId, step: stepNum, error: 'PAGE_CLOSED_AT_21' } as any;

  return snapshot;
}

// Save snapshot to JSON file
function saveSnapshot(snapshot: UISnapshot) {
  const filename = `${snapshot.case_id}_step_${snapshot.step}.json`;
  const filepath = path.join(SNAPSHOTS_DIR, filename);
  fs.writeFileSync(filepath, JSON.stringify(snapshot, null, 2), 'utf-8');
  console.log(`✓ Snapshot saved: ${filename}`);
}

// Execute single test case
async function executeCase(page: Page, testCase: TestCase): Promise<boolean> {
  console.log(`\n========== CASE ${testCase.id}: ${testCase.name} ==========`);

  let stepNum = 0;
  let questions = 0;
  const maxQuestions = testCase.max_questions || 6;

  // DIAGNOSTIC HOOKS
  page.on('close', () => console.log(`[PAGE CLOSED] ${testCase.id}`));
  page.on('crash', () => console.log(`[PAGE CRASH] ${testCase.id}`));
  page.on('pageerror', e => console.log(`[PAGE ERROR] ${testCase.id} ${e.message}`));
  page.on('console', msg => console.log(`[CONSOLE] ${testCase.id} ${msg.type()} ${msg.text()}`));
  page.on('requestfailed', req => console.log(`[REQUEST FAILED] ${testCase.id} ${req.url()} ${req.failure()?.errorText}`));
  page.on('response', res => {
    if (res.status() >= 400) console.log(`[HTTP ERROR] ${testCase.id} ${res.status()} ${res.url()}`);
  });

  try {
    // Step 1: Navigate to app (or wait if already loaded)
    console.log(`[Step ${++stepNum}] Navigating to ${BASE_URL}`);

    // Check if page is already loaded
    if (page.url() === 'about:blank') {
      await page.goto(BASE_URL, { waitUntil: 'networkidle' });
    }

    console.log(`[AFTER GOTO] ${testCase.id} closed=${page.isClosed()} url=${page.url()}`);

    // Make sure page is ready
    console.log(`[INSTRUCTION 1] Before page.waitForTimeout(500)`);
    console.log(`  page.isClosed()=${page.isClosed()}, url=${page.url()}`);

    await page.waitForTimeout(500);

    console.log(`[INSTRUCTION 2] After page.waitForTimeout(500)`);
    console.log(`  page.isClosed()=${page.isClosed()}, url=${page.isClosed() ? 'CLOSED' : page.url()}`);

    // DIAGNOSTIC: Check if page is closed before proceeding
    if (page.isClosed()) {
      console.error(`✗ PAGE CLOSED AFTER GOTO+WAIT - ${testCase.id}`);
      return false;
    }

    console.log(`[INSTRUCTION 3] Before captureSnapshot()`);
    console.log(`  page.isClosed()=${page.isClosed()}, url=${page.url()}`);

    let snapshot = await captureSnapshot(page, testCase.id, stepNum);

    console.log(`[INSTRUCTION 4] After captureSnapshot()`);
    console.log(`  page.isClosed()=${page.isClosed()}, url=${page.isClosed() ? 'CLOSED' : page.url()}`);

    saveSnapshot(snapshot);

    console.log(`[INSTRUCTION 5] After saveSnapshot()`);
    console.log(`  page.isClosed()=${page.isClosed()}, url=${page.isClosed() ? 'CLOSED' : page.url()}`);

    // Check for initial errors
    if (snapshot.http_status >= 400) {
      console.error(`✗ HTTP ${snapshot.http_status} on initial load`);
      return false;
    }
    if (snapshot.page_errors.length > 0) {
      console.error(`✗ Page errors on load: ${snapshot.page_errors.join(', ')}`);
      return false;
    }

    // Step 2: Click location (from characteristics)
    const location = testCase.characteristics.location || 'left_lower';
    console.log(`[Step ${++stepNum}] Clicking location: ${location}`);

    console.log(`[INSTRUCTION 6] Before page.locator() and isVisible()`);
    console.log(`  page.isClosed()=${page.isClosed()}, url=${page.isClosed() ? 'CLOSED' : page.url()}`);

    const locationButton = page.locator(`[data-testid="region-${location}"]`);

    console.log(`[INSTRUCTION 7] After page.locator() before isVisible()`);
    console.log(`  page.isClosed()=${page.isClosed()}, url=${page.isClosed() ? 'CLOSED' : page.url()}`);

    const isVisible = await locationButton.isVisible();

    console.log(`[INSTRUCTION 8] After locationButton.isVisible()`);
    console.log(`  page.isClosed()=${page.isClosed()}, url=${page.isClosed() ? 'CLOSED' : page.url()}, isVisible=${isVisible}`);

    if (!isVisible) {
      console.error(`✗ Location button not found: ${location}`);
      return false;
    }

    console.log(`[INSTRUCTION 9] Before locationButton.click()`);
    console.log(`  page.isClosed()=${page.isClosed()}`);

    await locationButton.click();

    console.log(`[INSTRUCTION 10] After locationButton.click() before waitForTimeout`);
    console.log(`  page.isClosed()=${page.isClosed()}`);

    await page.waitForTimeout(500);

    console.log(`[INSTRUCTION 11] After waitForTimeout()`);
    console.log(`  page.isClosed()=${page.isClosed()}`);

    snapshot = await captureSnapshot(page, testCase.id, stepNum);
    saveSnapshot(snapshot);

    // Step 3: Click pattern (ground_glass)
    console.log(`[Step ${++stepNum}] Clicking pattern: ${testCase.pattern}`);

    const patternButton = page.locator(`[data-testid="pattern-${testCase.pattern}"]`);
    if (!await patternButton.isVisible()) {
      console.error(`✗ Pattern button not found: ${testCase.pattern}`);
      return false;
    }
    await patternButton.click();
    await page.waitForTimeout(500);

    snapshot = await captureSnapshot(page, testCase.id, stepNum);
    saveSnapshot(snapshot);

    // Step 4: Click distribution/extent (if specified)
    const distribution = testCase.characteristics.distribution || 'subpleural';
    if (distribution) {
      console.log(`[Step ${++stepNum}] Clicking distribution: ${distribution}`);

      const distButton = page.locator(`[data-testid="distribution-${distribution}"]`);
      if (await distButton.isVisible()) {
        await distButton.click();
        await page.waitForTimeout(500);

        snapshot = await captureSnapshot(page, testCase.id, stepNum);
        saveSnapshot(snapshot);
      }
    }

    // Step 5+: Answer questions
    console.log(`[Step ${++stepNum}] Starting question answering loop (max ${maxQuestions})`);

    while (questions < maxQuestions) {
      questions++;

      // Check for completion card (early termination)
      if (snapshot.completion_card_visible) {
        console.log(`✓ Completion card appeared after ${questions} questions`);
        snapshot = await captureSnapshot(page, testCase.id, stepNum);
        saveSnapshot(snapshot);
        break;
      }

      // Check for report (workflow complete)
      if (snapshot.visible_report_text.length > 100) {
        console.log(`✓ Report generated after ${questions} questions`);
        snapshot = await captureSnapshot(page, testCase.id, stepNum);
        saveSnapshot(snapshot);
        break;
      }

      // Check current question exists
      if (!snapshot.current_question_text || snapshot.answer_buttons_text.length === 0) {
        console.warn(`⚠ No question found at step ${stepNum}, questions answered: ${questions}`);
        break;
      }

      console.log(`  [Q${questions}] ${snapshot.current_question_text.substring(0, 60)}...`);
      console.log(`       Options: ${snapshot.answer_buttons_text.join(', ')}`);

      // Click first available answer button
      const answerButtons = await page.locator('button').all();
      let clicked = false;

      for (const btn of answerButtons) {
        const btnText = await btn.textContent();
        if (btnText && (btnText.includes('Есть') || btnText.includes('Present'))) {
          await btn.click();
          clicked = true;
          console.log(`  [Q${questions}] ✓ Clicked: ${btnText.trim()}`);
          break;
        }
      }

      if (!clicked) {
        console.warn(`⚠ Could not find answer button to click`);
        break;
      }

      await page.waitForTimeout(500);
      stepNum++;

      // Capture after answer
      snapshot = await captureSnapshot(page, testCase.id, stepNum);
      saveSnapshot(snapshot);

      // Check for errors after answer
      if (snapshot.http_status >= 400) {
        console.error(`✗ HTTP ${snapshot.http_status} after answer`);
        return false;
      }
      if (snapshot.console_errors.length > 0) {
        console.error(`✗ Console errors: ${snapshot.console_errors.join(', ')}`);
        return false;
      }
    }

    console.log(`✓ Case ${testCase.id} completed: ${questions} questions, ${stepNum} steps`);
    return true;
  } catch (error) {
    console.error(`✗ Case ${testCase.id} failed with error:`, error);
    return false;
  }
}

// Main test
test.describe('Clinical QA: Ground Glass Real Browser Execution', () => {
  let casesExecuted = 0;
  let casesPassed = 0;

  test.beforeAll(() => {
    ensureSnapshotsDir();
  });

  test(`Execute first ${MAX_CASES_FIRST_RUN} ground glass cases`, async ({ browser }) => {
    const testCases = loadTestCases();
    console.log(`\n${'='.repeat(70)}`);
    console.log(`CLINICAL QA GROUND GLASS RUNNER - FIRST ${MAX_CASES_FIRST_RUN} CASES`);
    console.log(`${'='.repeat(70)}\n`);

    for (const testCase of testCases) {
      casesExecuted++;
      // Each case gets a fresh browser context to prevent state leakage
      const context = await browser.newContext();
      const page = await context.newPage();
      try {
        const passed = await executeCase(page, testCase);
        if (passed) {
          casesPassed++;
        }
      } finally {
        await context.close();
      }
    }

    // Summary
    console.log(`\n${'='.repeat(70)}`);
    console.log(`SUMMARY: ${casesPassed}/${casesExecuted} cases passed`);
    console.log(`Snapshots saved to: ${SNAPSHOTS_DIR}`);
    console.log(`${'='.repeat(70)}\n`);

    // Assert at least some cases passed
    expect(casesPassed).toBeGreaterThan(0);
  });
});
