/**
 * SPRINT 13A: Honeycombing Pilot Clinical Validation
 * 10 pilot scenarios with full workflow testing and agent validation
 */

import { test } from '@playwright/test';
import * as fs from 'fs';
import * as path from 'path';

const BASE_URL = 'http://localhost:8080';
const EVIDENCE_DIR = path.join(process.cwd(), 'clinical_qa', 'evidence', 'honeycombing');
const SCREENSHOTS_DIR = path.join(process.cwd(), 'clinical_qa', 'screenshots', 'honeycombing');
const REPORTS_DIR = path.join(process.cwd(), 'clinical_qa', 'reports');

[EVIDENCE_DIR, SCREENSHOTS_DIR, REPORTS_DIR].forEach(dir => {
  if (!fs.existsSync(dir)) fs.mkdirSync(dir, { recursive: true });
});

// Honeycombing pilot cases (FIXED: valid zones + distributions)
const PILOT_CASES = [
  { id: 'H001', location: 'left-lower', pattern: 'honeycombing', distribution: 'subpleural', track: 1 },
  { id: 'H002', location: 'right-lower', pattern: 'honeycombing', distribution: 'subpleural', track: 1 },
  { id: 'H003', location: 'left-lower', pattern: 'honeycombing', distribution: 'diffuse', track: 2 },
  { id: 'H004', location: 'right-lower', pattern: 'honeycombing', distribution: 'central', track: 1 },
  { id: 'H005', location: 'right-upper', pattern: 'honeycombing', distribution: 'subpleural', track: 2 },
  { id: 'H006', location: 'left-lower', pattern: 'honeycombing', distribution: 'diffuse', track: 1 },
  { id: 'H007', location: 'right-lower', pattern: 'honeycombing', distribution: 'centrilobular', track: 1 },
  { id: 'H008', location: 'left-lower', pattern: 'honeycombing', distribution: 'diffuse', track: 2 },
  { id: 'H009', location: 'left-lower', pattern: 'honeycombing', distribution: 'peribronchovascular', track: 1 },
  { id: 'H010', location: 'right-lower', pattern: 'honeycombing', distribution: 'diffuse', track: 1 },
];

test.describe('SPRINT 13A: Honeycombing Pilot Validation', () => {
  const results: any[] = [];
  const startTime = Date.now();

  test.beforeAll(() => {
    console.log('\n' + '='.repeat(80));
    console.log('SPRINT 13A: HONEYCOMBING PILOT CLINICAL VALIDATION');
    console.log('Total pilot cases: ' + PILOT_CASES.length);
    console.log('Mode: Headed Chromium with real browser interaction');
    console.log('='.repeat(80) + '\n');
  });

  PILOT_CASES.forEach((testCase, idx) => {
    test(`[${testCase.track}] ${testCase.id}: ${testCase.location}`,
      { timeout: 300000 },
      async ({ page }) => {

        const caseStartTime = Date.now();
        const evidence = {
          case_id: testCase.id,
          case_num: idx + 1,
          total_cases: PILOT_CASES.length,
          status: 'PASS',
          questions: 0,
          diagnosis: '',
          report_valid: false,
          forbidden_questions_found: [],
          repairs: 0,
          execution_time: 0,
        };

        try {
          console.log(`\n[${idx + 1}/10] ${testCase.id} Starting`);

          // Navigate
          await page.goto(BASE_URL, { waitUntil: 'networkidle' });
          await page.waitForTimeout(1000);

          // Click location
          const locSelector = `[data-testid="region-${testCase.location}"]`;
          const locBtn = page.locator(locSelector);
          if (!await locBtn.isVisible({ timeout: 5000 }).catch(() => false)) {
            throw new Error(`Location not found: ${locSelector}`);
          }
          await locBtn.click();
          await page.waitForTimeout(1000);
          console.log(`  ✓ Location clicked: ${testCase.location}`);

          // Click pattern
          const patSelector = `[data-testid="pattern-${testCase.pattern}"]`;
          const patBtn = page.locator(patSelector);
          if (!await patBtn.isVisible({ timeout: 5000 }).catch(() => false)) {
            throw new Error(`Pattern not found: ${patSelector}`);
          }
          await patBtn.click();
          await page.waitForTimeout(1000);
          console.log(`  ✓ Pattern clicked: ${testCase.pattern}`);

          // Click distribution
          const distSelector = `[data-testid="distribution-${testCase.distribution}"]`;
          const distBtn = page.locator(distSelector);
          if (!await distBtn.isVisible({ timeout: 5000 }).catch(() => false)) {
            throw new Error(`Distribution not found: ${distSelector}`);
          }
          await distBtn.click();
          await page.waitForTimeout(1500);
          console.log(`  ✓ Distribution clicked: ${testCase.distribution}`);

          // Answer questions (4-6 optimal)
          let q = 0;
          const forbiddenEarlyQuestions = ['consolidation', 'air_bronchogram', 'tree_in_bud', 'halo_sign'];
          
          while (q < 6) {
            const questionVisible = await page.locator('[data-testid="current-question"]').first().isVisible({ timeout: 2000 }).catch(() => false);
            if (!questionVisible) break;

            // Get question text to check for forbidden early questions
            const questionText = await page.locator('[data-testid="current-question"]').first().textContent().catch(() => '');
            const isForbidden = forbiddenEarlyQuestions.some(fq => questionText?.toLowerCase().includes(fq));
            
            if (isForbidden && q < 2) {
              evidence.forbidden_questions_found.push(questionText?.substring(0, 50) || 'Unknown');
              throw new Error(`FAIL_CRITICAL: Forbidden early question detected`);
            }

            const answerBtn = page.locator('button:has-text("Есть")').first();
            if (!await answerBtn.isVisible({ timeout: 2000 }).catch(() => false)) break;

            await answerBtn.click();
            await page.waitForTimeout(1000);
            q++;
            console.log(`  Q${q}: Answered`);

            // Check for completion card
            const card = await page.locator('[data-testid="completion-card"]').first().isVisible({ timeout: 1000 }).catch(() => false);
            if (card) break;
          }

          evidence.questions = q;
          console.log(`  ✓ Questions: ${q}`);

          // Completion card
          const card = page.locator('[data-testid="completion-card"]').first();
          if (!await card.isVisible({ timeout: 5000 }).catch(() => false)) {
            throw new Error('Completion card not visible');
          }

          // Mark complete
          const marked = await page.evaluate(() => {
            const btn = document.getElementById('markCompleteBtn');
            if (btn) { btn.click(); return true; }
            return false;
          });
          if (!marked) throw new Error('Mark Complete not found');
          await page.waitForTimeout(1500);

          // Generate report
          const genBtn = page.locator('[data-testid="generate-report"]');
          if (!await genBtn.isVisible({ timeout: 3000 }).catch(() => false)) {
            throw new Error('Generate Report button not visible');
          }
          await genBtn.click();
          await page.waitForTimeout(2000);

          // Verify report
          const modal = page.locator('[data-testid="report-modal"]');
          if (!await modal.isVisible({ timeout: 5000 }).catch(() => false)) {
            throw new Error('Report modal not open');
          }

          const reportText = await page.locator('#reportContent').textContent().catch(() => '');
          const hasContent = (reportText?.length || 0) > 100;
          const noPlaceholder = !reportText?.includes('Report will appear here');
          const hasMedical = reportText?.toLowerCase().includes('уип') || reportText?.toLowerCase().includes('кт');

          // Check for forbidden words in report
          const forbiddenTerms = ['honeycombing', 'traction_bronchiectasis', 'reticulation'];
          const hasForbiddenTerms = forbiddenTerms.some(term => reportText?.toLowerCase().includes(term));

          if (hasForbiddenTerms) {
            throw new Error('FAIL_CRITICAL: Forbidden technical terms found in report');
          }

          evidence.report_valid = hasContent && noPlaceholder && hasMedical && !hasForbiddenTerms;

          if (hasContent) {
            const diagMatch = reportText?.match(/ДИАГНОЗ[:)\s]+([\w\s]+)/i);
            if (diagMatch) evidence.diagnosis = diagMatch[1].trim().substring(0, 40);
          }

          // Screenshot
          const screenshot = await page.screenshot();
          const screenshotFile = path.join(SCREENSHOTS_DIR, `${testCase.id}_final.png`);
          fs.writeFileSync(screenshotFile, screenshot);

          console.log(`✓ [${testCase.id}] PASS\n`);

        } catch (error: any) {
          evidence.status = error.message.includes('FAIL_CRITICAL') ? 'FAIL_CRITICAL' : 'FAIL';
          console.error(`✗ [${testCase.id}] FAIL: ${error.message}`);
        }

        evidence.execution_time = Date.now() - caseStartTime;
        const evFile = path.join(EVIDENCE_DIR, `${testCase.id}_evidence.json`);
        fs.writeFileSync(evFile, JSON.stringify(evidence, null, 2));
        results.push(evidence);

        if (evidence.status !== 'PASS') {
          throw new Error(`Case failed: ${testCase.id}`);
        }
      }
    );
  });

  test.afterAll(async () => {
    const totalTime = Date.now() - startTime;
    const passed = results.filter((r: any) => r.status === 'PASS').length;
    const failed = results.filter((r: any) => r.status === 'FAIL').length;
    const critical = results.filter((r: any) => r.status === 'FAIL_CRITICAL').length;
    const avgQuestions = (results.reduce((sum: number, r: any) => sum + r.questions, 0) / results.length).toFixed(1);

    let reportContent = `# SPRINT 13A: Honeycombing Pilot Validation Report

Generated: ${new Date().toISOString()}

## PILOT METRICS
- Total Cases: ${results.length}
- Passed: ${passed}/${results.length}
- Failed: ${failed}/${results.length}
- Critical Defects: ${critical}/${results.length}
- Success Rate: ${((passed / results.length) * 100).toFixed(1)}%
- Avg Questions/Case: ${avgQuestions}
- Execution Time: ${(totalTime / 60000).toFixed(1)} minutes

## PILOT SUCCESS CRITERIA
[${passed >= 9 ? 'PASS' : 'FAIL'}] PASS >= 9/10 (Actual: ${passed}/10)
[${critical === 0 ? 'PASS' : 'FAIL'}] Critical Defects = 0 (Actual: ${critical})
[${parseFloat(avgQuestions) <= 6 ? 'PASS' : 'FAIL'}] Avg Questions <= 6 (Actual: ${avgQuestions})

## CASE RESULTS
${results.map(r => `- ${r.case_id}: ${r.status} (Q:${r.questions})`).join('\n')}

## VERDICT
HONEYCOMBING PILOT: ${passed >= 9 && critical === 0 ? 'READY FOR FULL 50-CASE SUITE' : 'REQUIRES FIXES'}
`;

    const reportPath = path.join(REPORTS_DIR, 'HONEYCOMBING_PILOT_REPORT.md');
    fs.writeFileSync(reportPath, reportContent);

    console.log('\n' + '='.repeat(80));
    console.log('SPRINT 13A PILOT COMPLETE');
    console.log(`Passed: ${passed}/${results.length}`);
    console.log(`Critical: ${critical}`);
    console.log('='.repeat(80) + '\n');
  });
});
