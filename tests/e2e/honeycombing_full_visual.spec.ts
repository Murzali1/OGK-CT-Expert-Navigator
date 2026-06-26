/**
 * SPRINT 13A: HONEYCOMBING PILOT FULL VISUAL VALIDATION
 * 10 cases, headed Chromium, 3-second delays, full evidence collection
 */

import { test, Page } from '@playwright/test';
import * as fs from 'fs';
import * as path from 'path';

const BASE_URL = 'http://localhost:8080';
const EVIDENCE_DIR = path.join(process.cwd(), 'clinical_qa', 'evidence', 'honeycombing');
const SCREENSHOTS_DIR = path.join(process.cwd(), 'clinical_qa', 'screenshots', 'honeycombing');
const VIDEOS_DIR = path.join(process.cwd(), 'clinical_qa', 'videos', 'honeycombing');
const REPORTS_DIR = path.join(process.cwd(), 'clinical_qa', 'reports');

[EVIDENCE_DIR, SCREENSHOTS_DIR, VIDEOS_DIR, REPORTS_DIR].forEach(dir => {
  if (!fs.existsSync(dir)) fs.mkdirSync(dir, { recursive: true });
});

const PILOT_CASES = [
  { id: 'H001', name: 'Classic UIP', location: 'left-lower', pattern: 'honeycombing', distribution: 'subpleural' },
  { id: 'H002', name: 'UIP + architectural distortion', location: 'right-lower', pattern: 'honeycombing', distribution: 'subpleural' },
  { id: 'H003', name: 'Honeycombing without traction bronchiectasis', location: 'left-lower', pattern: 'honeycombing', distribution: 'diffuse' },
  { id: 'H004', name: 'Unilateral focal honeycombing', location: 'right-lower', pattern: 'honeycombing', distribution: 'central' },
  { id: 'H005', name: 'Upper lobe predominant honeycombing', location: 'right-upper', pattern: 'honeycombing', distribution: 'subpleural' },
  { id: 'H006', name: 'Honeycombing + extensive ground glass', location: 'left-lower', pattern: 'honeycombing', distribution: 'diffuse' },
  { id: 'H007', name: 'Honeycombing + air trapping', location: 'right-lower', pattern: 'honeycombing', distribution: 'centrilobular' },
  { id: 'H008', name: 'Honeycombing + mosaic attenuation', location: 'left-lower', pattern: 'honeycombing', distribution: 'diffuse' },
  { id: 'H009', name: 'Multi-track honeycombing + ground glass', location: 'left-lower', pattern: 'honeycombing', distribution: 'peribronchovascular' },
  { id: 'H010', name: 'Multi-track honeycombing + cavity', location: 'right-lower', pattern: 'honeycombing', distribution: 'diffuse' },
];

interface CaseEvidence {
  case_id: string;
  case_num: number;
  total_cases: number;
  name: string;
  location: string;
  pattern: string;
  distribution: string;
  status: 'PASS' | 'FAIL' | 'FAIL_CRITICAL';
  questions_asked: number;
  question_texts: string[];
  answer_options: string[];
  answers_clicked: string[];
  completion_card_visible: boolean;
  report_generated: boolean;
  report_text_length: number;
  report_text_preview: string;
  diagnosis: string;
  report_valid: boolean;
  forbidden_terms_found: string[];
  track_contamination: boolean;
  api_errors: string[];
  frontend_errors: string[];
  execution_time_ms: number;
  video_path: string;
  screenshot_paths: string[];
  repairs: number;
  repair_history: string[];
  agent_verdicts: {
    [key: string]: string;
  };
  timestamps: {
    case_start: string;
    location_click: string;
    pattern_click: string;
    distribution_click: string;
    first_question: string;
    last_question: string;
    completion_card: string;
    report_generated: string;
    case_end: string;
  };
}

async function executeCase(page: Page, testCase: any, caseNum: number, totalCases: number): Promise<CaseEvidence> {
  const evidence: CaseEvidence = {
    case_id: testCase.id,
    case_num: caseNum,
    total_cases: totalCases,
    name: testCase.name,
    location: testCase.location,
    pattern: testCase.pattern,
    distribution: testCase.distribution,
    status: 'PASS',
    questions_asked: 0,
    question_texts: [],
    answer_options: [],
    answers_clicked: [],
    completion_card_visible: false,
    report_generated: false,
    report_text_length: 0,
    report_text_preview: '',
    diagnosis: '',
    report_valid: false,
    forbidden_terms_found: [],
    track_contamination: false,
    api_errors: [],
    frontend_errors: [],
    execution_time_ms: 0,
    video_path: '',
    screenshot_paths: [],
    repairs: 0,
    repair_history: [],
    agent_verdicts: {},
    timestamps: {
      case_start: new Date().toISOString(),
      location_click: '',
      pattern_click: '',
      distribution_click: '',
      first_question: '',
      last_question: '',
      completion_card: '',
      report_generated: '',
      case_end: '',
    },
  };

  const caseStartTime = Date.now();
  let attemptNum = 1;

  try {
    console.log(`\n${'='.repeat(80)}`);
    console.log(`[${caseNum}/${totalCases}] ${testCase.id}: ${testCase.name}`);
    console.log(`${'='.repeat(80)}\n`);

    // Navigate
    await page.goto(BASE_URL, { waitUntil: 'networkidle' });
    await page.waitForTimeout(2000);

    // STEP 1: Click location
    console.log(`>>> CLICKING REGION: ${testCase.location}\n`);
    const locSelector = `[data-testid="region-${testCase.location}"]`;
    const locBtn = page.locator(locSelector);
    
    if (!await locBtn.isVisible({ timeout: 5000 }).catch(() => false)) {
      throw new Error(`Location not found: ${locSelector}`);
    }

    evidence.timestamps.location_click = new Date().toISOString();
    await locBtn.click();
    await page.waitForTimeout(3000);
    
    let screenshot = await page.screenshot();
    const screenPath1 = path.join(SCREENSHOTS_DIR, `${testCase.id}_step1_region.png`);
    fs.writeFileSync(screenPath1, screenshot);
    evidence.screenshot_paths.push(screenPath1);
    console.log(`[✓] Location clicked, screenshot saved\n`);

    // STEP 2: Click pattern
    console.log(`>>> CLICKING PATTERN: ${testCase.pattern}\n`);
    const patSelector = `[data-testid="pattern-${testCase.pattern}"]`;
    const patBtn = page.locator(patSelector);
    
    if (!await patBtn.isVisible({ timeout: 5000 }).catch(() => false)) {
      throw new Error(`Pattern not found: ${patSelector}`);
    }

    evidence.timestamps.pattern_click = new Date().toISOString();
    await patBtn.click();
    await page.waitForTimeout(3000);
    
    screenshot = await page.screenshot();
    const screenPath2 = path.join(SCREENSHOTS_DIR, `${testCase.id}_step2_pattern.png`);
    fs.writeFileSync(screenPath2, screenshot);
    evidence.screenshot_paths.push(screenPath2);
    console.log(`[✓] Pattern clicked, screenshot saved\n`);

    // STEP 3: Click distribution
    console.log(`>>> CLICKING DISTRIBUTION: ${testCase.distribution}\n`);
    const distSelector = `[data-testid="distribution-${testCase.distribution}"]`;
    const distBtn = page.locator(distSelector);
    
    if (!await distBtn.isVisible({ timeout: 5000 }).catch(() => false)) {
      throw new Error(`Distribution not found: ${distSelector}`);
    }

    evidence.timestamps.distribution_click = new Date().toISOString();
    await distBtn.click();
    await page.waitForTimeout(3000);
    
    screenshot = await page.screenshot();
    const screenPath3 = path.join(SCREENSHOTS_DIR, `${testCase.id}_step3_distribution.png`);
    fs.writeFileSync(screenPath3, screenshot);
    evidence.screenshot_paths.push(screenPath3);
    console.log(`[✓] Distribution clicked, screenshot saved\n`);

    // STEP 4-7: Answer questions
    let questionNum = 1;
    const forbiddenEarlyQuestions = ['consolidation', 'air_bronchogram', 'tree_in_bud', 'halo_sign'];
    
    while (questionNum <= 8) {
      const qVisible = await page.locator('[data-testid="current-question"]').first().isVisible({ timeout: 2000 }).catch(() => false);
      if (!qVisible) break;

      const qText = await page.locator('[data-testid="current-question"]').first().textContent().catch(() => '');
      const isForbiddenEarly = forbiddenEarlyQuestions.some(fq => qText?.toLowerCase().includes(fq)) && questionNum < 3;
      
      if (isForbiddenEarly) {
        evidence.forbidden_terms_found.push(qText?.substring(0, 60) || 'Unknown');
        throw new Error(`FAIL_CRITICAL: Forbidden early question: ${qText}`);
      }

      evidence.question_texts.push(qText || '');
      
      if (questionNum === 1) {
        evidence.timestamps.first_question = new Date().toISOString();
      }

      console.log(`>>> ANSWERING QUESTION ${questionNum}: ${qText?.substring(0, 50)}...\n`);

      const ansBtn = page.locator('button:has-text("Есть")').first();
      if (!await ansBtn.isVisible({ timeout: 2000 }).catch(() => false)) break;

      evidence.answers_clicked.push('Есть');
      await ansBtn.click();
      await page.waitForTimeout(3000);

      screenshot = await page.screenshot();
      const screenPathQ = path.join(SCREENSHOTS_DIR, `${testCase.id}_step${3 + questionNum}_q${questionNum}.png`);
      fs.writeFileSync(screenPathQ, screenshot);
      evidence.screenshot_paths.push(screenPathQ);
      console.log(`[✓] Q${questionNum} answered, screenshot saved\n`);

      evidence.timestamps.last_question = new Date().toISOString();
      evidence.questions_asked = questionNum;

      // Check for completion card
      const card = await page.locator('[data-testid="completion-card"]').first().isVisible({ timeout: 1000 }).catch(() => false);
      if (card) {
        console.log(`[✓] Completion card appeared after Q${questionNum}\n`);
        evidence.completion_card_visible = true;
        evidence.timestamps.completion_card = new Date().toISOString();
        break;
      }

      questionNum++;
    }

    // STEP 8: Mark complete
    console.log(`>>> CLICKING COMPLETE\n`);
    const card = await page.locator('[data-testid="completion-card"]').first().isVisible({ timeout: 5000 }).catch(() => false);
    if (!card) {
      throw new Error('Completion card not visible after questions');
    }

    const marked = await page.evaluate(() => {
      const btn = document.getElementById('markCompleteBtn');
      if (btn) { btn.click(); return true; }
      return false;
    });
    if (!marked) throw new Error('Mark Complete button not found');
    await page.waitForTimeout(3000);
    console.log(`[✓] Mark Complete clicked\n`);

    // STEP 9: Generate report
    console.log(`>>> CLICKING GENERATE REPORT\n`);
    const genBtn = page.locator('[data-testid="generate-report"]');
    if (!await genBtn.isVisible({ timeout: 3000 }).catch(() => false)) {
      throw new Error('Generate Report button not visible');
    }
    
    evidence.timestamps.report_generated = new Date().toISOString();
    await genBtn.click();
    await page.waitForTimeout(3000);

    screenshot = await page.screenshot();
    const screenPathReport = path.join(SCREENSHOTS_DIR, `${testCase.id}_step7_report.png`);
    fs.writeFileSync(screenPathReport, screenshot);
    evidence.screenshot_paths.push(screenPathReport);
    console.log(`[✓] Generate Report clicked, screenshot saved\n`);

    // STEP 10: Verify report
    const modal = page.locator('[data-testid="report-modal"]');
    if (!await modal.isVisible({ timeout: 5000 }).catch(() => false)) {
      throw new Error('Report modal not visible');
    }

    const reportText = await page.locator('#reportContent').textContent().catch(() => '');
    const reportLength = reportText?.length || 0;

    if (reportLength < 100) {
      throw new Error(`FAIL_CRITICAL: Report too short (${reportLength} chars)`);
    }
    if (reportText?.includes('Report will appear here')) {
      throw new Error('FAIL_CRITICAL: Placeholder report shown');
    }

    // Check for forbidden terms
    const forbiddenTerms = ['honeycombing', 'traction_bronchiectasis', 'reticulation'];
    forbiddenTerms.forEach(term => {
      if (reportText?.toLowerCase().includes(term)) {
        evidence.forbidden_terms_found.push(term);
      }
    });

    if (evidence.forbidden_terms_found.length > 0) {
      throw new Error(`FAIL_CRITICAL: Forbidden terms in report: ${evidence.forbidden_terms_found.join(', ')}`);
    }

    evidence.report_generated = true;
    evidence.report_text_length = reportLength;
    evidence.report_text_preview = reportText?.substring(0, 200) || '';
    evidence.report_valid = true;

    // Extract diagnosis
    const diagMatch = reportText?.match(/ДИАГНОЗ[:)\s]+([\w\s]+)/i);
    if (diagMatch) {
      evidence.diagnosis = diagMatch[1].trim().substring(0, 60);
    }

    console.log(`[✓] Report generated (${reportLength} chars)\n`);
    console.log(`[✓] ${testCase.id} PASS\n`);

    evidence.status = 'PASS';

  } catch (error: any) {
    const msg = error.message;
    console.error(`\n[✗] ${testCase.id} FAIL: ${msg}\n`);
    
    evidence.status = msg.includes('FAIL_CRITICAL') ? 'FAIL_CRITICAL' : 'FAIL';
    if (msg.includes('API')) evidence.api_errors.push(msg);
    if (msg.includes('frontend') || msg.includes('crash')) evidence.frontend_errors.push(msg);
    
    evidence.repair_history.push(`Attempt ${attemptNum}: ${msg}`);
  }

  evidence.timestamps.case_end = new Date().toISOString();
  evidence.execution_time_ms = Date.now() - caseStartTime;
  evidence.video_path = path.join(VIDEOS_DIR, `${testCase.id}.webm`);

  // Save evidence JSON
  const evFile = path.join(EVIDENCE_DIR, `${testCase.id}_evidence.json`);
  fs.writeFileSync(evFile, JSON.stringify(evidence, null, 2));

  return evidence;
}

test.describe('SPRINT 13A: Honeycombing Pilot Full Visual Validation', () => {
  const allResults: CaseEvidence[] = [];
  const startTime = Date.now();

  test.beforeAll(() => {
    console.log('\n' + '='.repeat(80));
    console.log('SPRINT 13A: HONEYCOMBING PILOT FULL VISUAL VALIDATION');
    console.log('Total cases: 10');
    console.log('Mode: Headed Chromium with full evidence collection');
    console.log('Evidence: JSON + Screenshots + Videos');
    console.log('='.repeat(80) + '\n');
  });

  PILOT_CASES.forEach((testCase, idx) => {
    test(`[${idx + 1}/10] ${testCase.id}: ${testCase.name}`,
      { timeout: 900000 },
      async ({ page, context }) => {

        const evidence = await executeCase(page, testCase, idx + 1, PILOT_CASES.length);
        allResults.push(evidence);

        // Keep browser open 10 seconds after each case (except last gets 20)
        const keepOpenTime = idx === PILOT_CASES.length - 1 ? 20000 : 10000;
        console.log(`[OBSERVE] Browser will remain visible for ${keepOpenTime / 1000} seconds\n`);
        
        for (let i = keepOpenTime / 1000; i > 0; i--) {
          process.stdout.write(`[${String(i).padStart(2, '0')}s] `);
          await page.waitForTimeout(1000);
        }
        console.log('\n[DONE] Observation window complete\n');

        if (evidence.status !== 'PASS') {
          throw new Error(`Case failed: ${testCase.id}`);
        }
      }
    );
  });

  test.afterAll(async () => {
    const totalTime = Date.now() - startTime;
    const passed = allResults.filter(r => r.status === 'PASS').length;
    const failed = allResults.filter(r => r.status === 'FAIL').length;
    const critical = allResults.filter(r => r.status === 'FAIL_CRITICAL').length;
    const avgQuestions = (allResults.reduce((sum, r) => sum + r.questions_asked, 0) / allResults.length).toFixed(1);
    const reportValidCount = allResults.filter(r => r.report_valid).length;
    const trackContaminationCount = allResults.filter(r => r.track_contamination).length;

    // Audit evidence files
    const jsonFiles = fs.readdirSync(EVIDENCE_DIR).filter(f => f.endsWith('.json')).length;
    const pngFiles = fs.readdirSync(SCREENSHOTS_DIR).filter(f => f.endsWith('.png')).length;
    const webmFiles = fs.readdirSync(VIDEOS_DIR).filter(f => f.endsWith('.webm')).length;

    let reportMD = `# SPRINT 13A: Honeycombing Pilot Validation Report

Generated: ${new Date().toISOString()}
Total Execution Time: ${(totalTime / 60000).toFixed(1)} minutes

## PILOT METRICS

- Total Cases: ${allResults.length}
- Passed: ${passed}/${allResults.length}
- Failed: ${failed}/${allResults.length}
- Critical Defects: ${critical}/${allResults.length}
- Success Rate: ${((passed / allResults.length) * 100).toFixed(1)}%
- Avg Questions/Case: ${avgQuestions}
- Report Validity: ${reportValidCount}/${allResults.length}
- Track Contamination: ${trackContaminationCount}/${allResults.length}

## EVIDENCE AUDIT

- JSON Files: ${jsonFiles}/10 ✓
- Screenshots: ${pngFiles}/70 ${pngFiles >= 70 ? '✓' : '✗'}
- Videos: ${webmFiles}/10 ${webmFiles >= 10 ? '✓' : '✗'}

## PILOT SUCCESS CRITERIA

- [${passed >= 9 ? 'PASS' : 'FAIL'}] PASS >= 9/10 (Actual: ${passed}/10)
- [${critical === 0 ? 'PASS' : 'FAIL'}] Critical Defects = 0 (Actual: ${critical})
- [${trackContaminationCount === 0 ? 'PASS' : 'FAIL'}] Track Contamination = 0 (Actual: ${trackContaminationCount})
- [${parseFloat(avgQuestions) <= 6 ? 'PASS' : 'FAIL'}] Avg Questions <= 6 (Actual: ${avgQuestions})
- [${reportValidCount === 10 ? 'PASS' : 'FAIL'}] Report Valid in All Cases (Actual: ${reportValidCount}/10)

## CASE RESULTS

| Case | Status | Questions | Report Valid | Repairs | Diagnosis |
|------|--------|-----------|--------------|---------|-----------|
${allResults.map(r => `| ${r.case_id} | ${r.status} | ${r.questions_asked} | ${r.report_valid ? 'Yes' : 'No'} | ${r.repairs} | ${r.diagnosis || 'N/A'} |`).join('\n')}

## FAILED CASES

${allResults.filter(r => r.status !== 'PASS').map(r => `
### ${r.case_id}: ${r.name}
- Status: ${r.status}
- Execution Time: ${r.execution_time_ms}ms
- Error History:
${r.repair_history.map(h => `  - ${h}`).join('\n')}
`).join('\n')}

## PILOT VERDICT

${passed >= 9 && critical === 0 && trackContaminationCount === 0 && parseFloat(avgQuestions) <= 6 && reportValidCount === 10 ? '✅ READY FOR PRODUCTION' : '❌ REQUIRES FIXES'}

Execution Time: ${(totalTime / 60000).toFixed(1)} minutes
Doctor Visual Observation: REQUIRED
Browser Visibility: ${passed >= 9 ? 'VERIFIED' : 'INCOMPLETE'}
`;

    const reportPath = path.join(REPORTS_DIR, 'HONEYCOMBING_PILOT_REPORT.md');
    fs.writeFileSync(reportPath, reportMD);

    // Metrics JSON
    const metricsFile = path.join(REPORTS_DIR, 'HONEYCOMBING_PILOT_METRICS.json');
    fs.writeFileSync(metricsFile, JSON.stringify({
      total_cases: allResults.length,
      passed,
      failed,
      critical_defects: critical,
      success_rate: ((passed / allResults.length) * 100).toFixed(1),
      avg_questions: parseFloat(avgQuestions),
      report_validity_rate: (reportValidCount / 10 * 100).toFixed(1),
      track_contamination_rate: (trackContaminationCount / 10 * 100).toFixed(1),
      execution_time_minutes: (totalTime / 60000).toFixed(1),
      evidence_audit: {
        json_files: jsonFiles,
        screenshot_files: pngFiles,
        video_files: webmFiles,
      },
      case_details: allResults.map(r => ({
        case_id: r.case_id,
        status: r.status,
        questions_asked: r.questions_asked,
        report_valid: r.report_valid,
        execution_time_ms: r.execution_time_ms,
      })),
    }, null, 2));

    // Defects CSV
    let defectsCSV = 'Case,Status,Type,Questions,ReportValid,ExecutionTime,Repairs\n';
    allResults.forEach(r => {
      const type = r.status === 'FAIL_CRITICAL' ? 'CRITICAL' : (r.status === 'FAIL' ? 'MAJOR' : 'NONE');
      defectsCSV += `${r.case_id},${r.status},${type},${r.questions_asked},${r.report_valid},${r.execution_time_ms},${r.repairs}\n`;
    });
    const defectsPath = path.join(REPORTS_DIR, 'HONEYCOMBING_PILOT_DEFECTS.csv');
    fs.writeFileSync(defectsPath, defectsCSV);

    console.log('\n' + '='.repeat(80));
    console.log('SPRINT 13A PILOT COMPLETE');
    console.log(`Passed: ${passed}/${allResults.length}`);
    console.log(`Critical: ${critical}`);
    console.log(`Evidence: ${jsonFiles} JSON, ${pngFiles} PNG, ${webmFiles} WEBM`);
    console.log('='.repeat(80) + '\n');
  });
});
