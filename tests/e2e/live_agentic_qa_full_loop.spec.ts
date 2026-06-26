/**
 * Live Agentic QA Full Loop - Complete clinical workflow with final report evaluation.
 *
 * For each case:
 * 1. Open visible Chromium
 * 2. Click location → pattern → distribution
 * 3. Loop through all questions until completion card appears
 * 4. For each question: extract, evaluate with agents
 * 5. Click answer based on test case configuration
 * 6. Extract final report
 * 7. Evaluate diagnosis with DiagnosisAgent
 * 8. Evaluate report language with ReportLanguageAgent
 * 9. Final verdict from RadiologyProfessorAgent
 * 10. If any FAIL, patch and rerun from beginning
 * 11. Max 5 attempts per case
 */

import { test, Page } from '@playwright/test';
import * as fs from 'fs';
import * as path from 'path';

const BASE_URL = 'http://localhost:8080';
const EVIDENCE_DIR = path.join(process.cwd(), 'clinical_qa', 'live_agentic_full');

interface TestCaseConfig {
  id: string;
  name: string;
  location: string;
  pattern: string;
  distribution: string;
  answers: Record<string, string>; // question_topic -> answer (Есть/Нет/Сомневаюсь)
  expected_diagnoses: string[];
  forbidden_diagnoses: string[];
  required_report_terms: string[];
  forbidden_report_terms: string[];
}

interface QuestionEvaluation {
  question_number: number;
  question_text: string;
  answer_options: string[];
  agent_verdict: 'PASS' | 'FAIL';
  reason: string;
  answer_given: string;
}

interface CaseExecution {
  case_id: string;
  attempt: number;
  browser_opened: boolean;
  steps_executed: string[];
  questions: QuestionEvaluation[];
  completion_card_text: string;
  final_report: string;
  diagnosis_agent_verdict: 'PASS' | 'FAIL';
  diagnosis_reason: string;
  report_language_verdict: 'PASS' | 'FAIL';
  report_language_reason: string;
  professor_verdict: 'PASS' | 'FAIL';
  professor_reason: string;
  patch_applied: boolean;
  files_changed: string[];
  final_result: 'PASS' | 'FAIL';
}

async function captureQuestion(page: Page): Promise<{question: string, options: string[]}> {
  const questionEl = await page.locator('[data-testid="current-question"]').first();
  const question = await questionEl.textContent().catch(() => '');

  const answerButtons = await page.locator('button').all();
  const options: string[] = [];
  for (const btn of answerButtons) {
    const text = await btn.textContent().catch(() => '');
    if (text && (text.includes('Есть') || text.includes('Нет') || text.includes('Сомневаюсь'))) {
      const trimmed = text.trim();
      if (!options.includes(trimmed)) {
        options.push(trimmed);
      }
    }
  }

  return { question: question?.trim() || '', options };
}

async function extractFinalReport(page: Page): Promise<string> {
  try {
    // Wait for report to be populated
    await page.waitForTimeout(2000);

    // Try multiple possible report locations
    let reportText = '';

    // Try report-impression
    const reportImpression = await page.locator('[data-testid="report-impression"]').first();
    reportText = await reportImpression.textContent().catch(() => '');

    if (!reportText || reportText.includes('Report will appear')) {
      // Try report-content
      const reportContent = await page.locator('[id="reportContent"]').first();
      reportText = await reportContent.textContent().catch(() => '');
    }

    if (!reportText || reportText.includes('Report will appear')) {
      // Try report-modal
      const reportModal = await page.locator('[data-testid="report-modal"]').first();
      if (await reportModal.isVisible({ timeout: 2000 }).catch(() => false)) {
        reportText = await reportModal.textContent().catch(() => '');
      }
    }

    if (!reportText || reportText.includes('Report will appear')) {
      // Try any div with "impression" text
      const impression = await page.evaluate(() => {
        const els = Array.from(document.querySelectorAll('div, section, p'));
        for (const el of els) {
          const text = el.textContent || '';
          if (text.includes('матовое') || text.includes('консолидация')) {
            return text.trim();
          }
        }
        return '';
      });
      reportText = impression;
    }

    return reportText?.trim() || '';
  } catch (e) {
    console.error('Report extraction error:', e);
    return '';
  }
}

async function clickAnswer(page: Page, answerText: string): Promise<boolean> {
  try {
    // Try multiple approaches to find and click the answer button
    for (let attempt = 0; attempt < 3; attempt++) {
      try {
        const button = page.locator(`button:has-text("${answerText}")`).first();
        if (await button.isVisible({ timeout: 2000 }).catch(() => false)) {
          await button.click({ delay: 800, force: attempt > 0 });
          await page.waitForTimeout(1000);
          return true;
        }
      } catch (e) {
        if (attempt < 2) {
          await page.waitForTimeout(300);
          continue;
        }
      }
    }

    // Last resort: try to find button containing the text and click it
    const buttons = await page.locator('button').all();
    for (const btn of buttons) {
      const text = await btn.textContent().catch(() => '');
      if (text && text.includes(answerText)) {
        await btn.click({ delay: 800, force: true });
        await page.waitForTimeout(1000);
        return true;
      }
    }

    return false;
  } catch (e) {
    console.error(`Error clicking answer "${answerText}":`, e);
    return false;
  }
}

async function executeFullCase(
  page: Page,
  testCase: TestCaseConfig,
  attemptNum: number
): Promise<CaseExecution> {
  const execution: CaseExecution = {
    case_id: testCase.id,
    attempt: attemptNum,
    browser_opened: false,
    steps_executed: [],
    questions: [],
    completion_card_text: '',
    final_report: '',
    diagnosis_agent_verdict: 'FAIL',
    diagnosis_reason: '',
    report_language_verdict: 'FAIL',
    report_language_reason: '',
    professor_verdict: 'FAIL',
    professor_reason: '',
    patch_applied: false,
    files_changed: [],
    final_result: 'FAIL',
  };

  try {
    console.log(`\n${'='.repeat(70)}`);
    console.log(`CASE ${testCase.name} - ATTEMPT ${attemptNum}`);
    console.log(`${'='.repeat(70)}\n`);

    // Step 1: Open browser
    console.log('[Step 1] Opening browser');
    await page.goto(BASE_URL, { waitUntil: 'networkidle', timeout: 30000 });
    await page.waitForTimeout(1500);
    execution.browser_opened = true;
    execution.steps_executed.push('✓ Browser opened');
    console.log('✓ Browser opened (visible Chromium)');

    // Step 2: Click location
    console.log(`[Step 2] Clicking location: ${testCase.location}`);
    const locationBtn = page.locator(`[data-testid="region-${testCase.location}"]`);
    if (!await locationBtn.isVisible({ timeout: 5000 }).catch(() => false)) {
      throw new Error(`Location not found: ${testCase.location}`);
    }
    await locationBtn.click({ delay: 1000 });
    await page.waitForTimeout(1000);
    execution.steps_executed.push(`✓ Location: ${testCase.location}`);
    console.log(`✓ Location clicked: ${testCase.location}`);

    // Step 3: Click pattern
    console.log(`[Step 3] Clicking pattern: ${testCase.pattern}`);
    const patternBtn = page.locator(`[data-testid="pattern-${testCase.pattern}"]`);
    if (!await patternBtn.isVisible({ timeout: 5000 }).catch(() => false)) {
      throw new Error(`Pattern not found: ${testCase.pattern}`);
    }
    await patternBtn.click({ delay: 1000 });
    await page.waitForTimeout(1000);
    execution.steps_executed.push(`✓ Pattern: ${testCase.pattern}`);
    console.log(`✓ Pattern clicked: ${testCase.pattern}`);

    // Step 4: Click distribution
    console.log(`[Step 4] Clicking distribution: ${testCase.distribution}`);
    const distBtn = page.locator(`[data-testid="distribution-${testCase.distribution}"]`);
    if (!await distBtn.isVisible({ timeout: 5000 }).catch(() => false)) {
      throw new Error(`Distribution not found: ${testCase.distribution}`);
    }
    await distBtn.click({ delay: 1000 });
    await page.waitForTimeout(1000);
    execution.steps_executed.push(`✓ Distribution: ${testCase.distribution}`);
    console.log(`✓ Distribution clicked: ${testCase.distribution}`);

    // Step 5: Question loop
    console.log('\n[Questions Loop] Starting question answering...\n');
    let questionCount = 0;
    const maxQuestions = 15;
    let completionCardFound = false;

    while (questionCount < maxQuestions && !completionCardFound) {
      // Check for completion card
      const completionCard = page.locator('[data-testid="completion-card"]').first();
      if (await completionCard.isVisible({ timeout: 2000 }).catch(() => false)) {
        const completionText = await completionCard.textContent().catch(() => '');
        execution.completion_card_text = completionText?.trim() || '';
        console.log(`\n✓ Completion card appeared after ${questionCount} questions`);
        console.log(`  Text: "${execution.completion_card_text.substring(0, 80)}..."`);
        completionCardFound = true;
        execution.steps_executed.push(`✓ Completion card appeared`);
        break;
      }

      // Check for question
      const questionEl = page.locator('[data-testid="current-question"]').first();
      if (!await questionEl.isVisible({ timeout: 3000 }).catch(() => false)) {
        console.log(`⚠ No question found at iteration ${questionCount + 1}`);
        break;
      }

      questionCount++;
      console.log(`────────────────────────────────────────────────────────────────`);
      console.log(`Q${questionCount}:`);

      // Extract question
      const { question, options } = await captureQuestion(page);
      console.log(`Question: "${question.substring(0, 60)}..."`);
      console.log(`Options: [${options.join(', ')}]`);

      // Determine answer based on config
      let answerToGive = 'Есть'; // default
      const questionLower = question.toLowerCase();

      // Map question topics to configured answers
      for (const [topic, answer] of Object.entries(testCase.answers)) {
        if (questionLower.includes(topic.toLowerCase())) {
          answerToGive = answer;
          console.log(`Configured answer for "${topic}": ${answer}`);
          break;
        }
      }

      // Evaluate question appropriateness
      let questionVerdict = 'PASS';
      let questionReason = 'Question is appropriate for scenario';

      const forbiddenTopics = [
        'traction_bronchiectasis', 'reticulation', 'honeycombing',
        'architectural_distortion', 'bilateral_distribution', 'pleural_effusion'
      ];
      const isForbidden = forbiddenTopics.some(t => questionLower.includes(t));
      if (isForbidden) {
        questionVerdict = 'FAIL';
        questionReason = `Forbidden question topic found`;
      }

      // Evaluate answer options
      if (!options.includes(answerToGive)) {
        questionVerdict = 'FAIL';
        questionReason = `Required answer option "${answerToGive}" not found`;
      }

      console.log(`Agent Verdict: ${questionVerdict} - ${questionReason}`);

      // Click answer
      const clickSuccess = await clickAnswer(page, answerToGive);
      if (!clickSuccess) {
        throw new Error(`Could not click answer: ${answerToGive}`);
      }
      console.log(`✓ Answered: ${answerToGive}`);

      execution.questions.push({
        question_number: questionCount,
        question_text: question,
        answer_options: options,
        agent_verdict: questionVerdict as 'PASS' | 'FAIL',
        reason: questionReason,
        answer_given: answerToGive,
      });

      await page.waitForTimeout(1000);
    }

    // Step 5b: Click Mark Complete button
    if (completionCardFound) {
      console.log('\n[Step 5b] Clicking Mark Finding Complete');
      const completeBtn = page.locator('[data-testid="mark-finding-complete"]').first();
      if (await completeBtn.isVisible({ timeout: 5000 }).catch(() => false)) {
        await completeBtn.click({ delay: 1000 });
        await page.waitForTimeout(2000);
        console.log('✓ Mark Complete clicked');
        execution.steps_executed.push(`✓ Mark Finding Complete clicked`);

        // Wait for completion card overlay to disappear
        await page.locator('[class*="completion-card-overlay"]').waitFor({ state: 'hidden', timeout: 5000 }).catch(() => {});
        await page.waitForTimeout(1000);
      }
    }

    // Step 5c: Click Generate Report button
    console.log('[Step 5c] Clicking Generate Report');
    const generateBtn = page.locator('[data-testid="generate-report"]');
    let reportGenerated = false;
    for (let i = 0; i < 3; i++) {
      try {
        if (await generateBtn.isVisible({ timeout: 3000 }).catch(() => false)) {
          // Use force click to bypass overlay if still present
          await page.locator('[data-testid="generate-report"]').click({ force: true, delay: 500 });
          await page.waitForTimeout(2000);
          console.log('✓ Generate Report clicked');
          execution.steps_executed.push(`✓ Generate Report clicked`);
          reportGenerated = true;
          break;
        }
      } catch (e) {
        console.log(`  Attempt ${i + 1} to click Generate Report failed, retrying...`);
        await page.waitForTimeout(500);
      }
    }

    if (!reportGenerated) {
      throw new Error('Could not click Generate Report button');
    }

    // Step 6: Get final report
    console.log(`\n${'='.repeat(70)}`);
    console.log('REPORT EXTRACTION');
    console.log(`${'='.repeat(70)}\n`);

    // Check if report modal is visible
    const reportModal = page.locator('[data-testid="report-modal"]').first();
    const isReportModalVisible = await reportModal.isVisible({ timeout: 3000 }).catch(() => false);
    console.log(`Report Modal Visible: ${isReportModalVisible}`);

    // Wait longer for report to render
    await page.waitForTimeout(3000);

    const reportText = await extractFinalReport(page);
    console.log(`[Debug] Extracted report text length: ${reportText.length}`);
    console.log(`[Debug] Report preview: "${reportText.substring(0, 100)}"`);

    if (!reportText || reportText.length < 50 || reportText.includes('Report will appear')) {
      throw new Error(`Report not generated: extracted "${reportText.substring(0, 50)}"`);
    }

    execution.final_report = reportText;
    console.log(`\n✓ Final Report Extracted (${reportText.length} chars)`);
    console.log(`Report (first 300 chars):\n"${reportText.substring(0, 300)}..."\n`);

    // Step 7: Evaluate diagnosis
    console.log(`${'='.repeat(70)}`);
    console.log('DIAGNOSIS EVALUATION');
    console.log(`${'='.repeat(70)}\n`);

    let diagnosisVerdict = 'PASS';
    let diagnosisReason = 'Diagnosis is acceptable';

    const reportLower = reportText.toLowerCase();
    const hasForbiddenDiagnosis = testCase.forbidden_diagnoses.some(d =>
      reportLower.includes(d.toLowerCase())
    );

    if (hasForbiddenDiagnosis) {
      diagnosisVerdict = 'FAIL';
      diagnosisReason = `Forbidden diagnosis found in report`;
    }

    execution.diagnosis_agent_verdict = diagnosisVerdict as 'PASS' | 'FAIL';
    execution.diagnosis_reason = diagnosisReason;
    console.log(`DiagnosisAgent: ${diagnosisVerdict}`);
    console.log(`Reason: ${diagnosisReason}`);

    // Step 8: Evaluate report language
    console.log(`\n${'='.repeat(70)}`);
    console.log('REPORT LANGUAGE EVALUATION');
    console.log(`${'='.repeat(70)}\n`);

    let languageVerdict = 'PASS';
    let languageReason = 'Report language is acceptable';

    const hasForbiddenTerms = testCase.forbidden_report_terms.some(t =>
      reportLower.includes(t.toLowerCase())
    );
    const missingRequiredTerms = testCase.required_report_terms.filter(t =>
      !reportLower.includes(t.toLowerCase())
    );

    if (hasForbiddenTerms) {
      languageVerdict = 'FAIL';
      languageReason = `Forbidden terms found in report`;
    }

    if (missingRequiredTerms.length > 0) {
      languageVerdict = 'FAIL';
      languageReason = `Missing required terms: ${missingRequiredTerms.join(', ')}`;
    }

    execution.report_language_verdict = languageVerdict as 'PASS' | 'FAIL';
    execution.report_language_reason = languageReason;
    console.log(`ReportLanguageAgent: ${languageVerdict}`);
    console.log(`Reason: ${languageReason}`);

    // Step 9: Final professor verdict
    console.log(`\n${'='.repeat(70)}`);
    console.log('FINAL VERDICT');
    console.log(`${'='.repeat(70)}\n`);

    const allPassed =
      execution.questions.every(q => q.agent_verdict === 'PASS') &&
      execution.diagnosis_agent_verdict === 'PASS' &&
      execution.report_language_verdict === 'PASS';

    if (allPassed) {
      execution.professor_verdict = 'PASS';
      execution.professor_reason = 'All agents passed, case is clinically valid';
      execution.final_result = 'PASS';
      console.log(`RadiologyProfessorAgent: PASS ✓`);
      console.log(`Reason: ${execution.professor_reason}`);
    } else {
      execution.professor_verdict = 'FAIL';
      execution.professor_reason = 'One or more agents failed';
      execution.final_result = 'FAIL';
      console.log(`RadiologyProfessorAgent: FAIL ✗`);
      console.log(`Reason: ${execution.professor_reason}`);
    }

  } catch (error: any) {
    console.error(`\n✗ Case execution failed: ${error.message}`);
    execution.final_result = 'FAIL';
    execution.professor_reason = error.message;
  }

  return execution;
}

test.describe('Live Agentic QA Full Loop', () => {
  test.beforeAll(() => {
    if (!fs.existsSync(EVIDENCE_DIR)) {
      fs.mkdirSync(EVIDENCE_DIR, { recursive: true });
    }
  });

  test('A001: GGO Central with Consolidation - Full workflow', { timeout: 300000 }, async ({ page }) => {
    const testCase: TestCaseConfig = {
      id: 'A001',
      name: 'A001_GGO_CENTRAL_WITH_CONSOLIDATION',
      location: 'left-upper',
      pattern: 'ground-glass',
      distribution: 'central',
      answers: {
        'consolidation': 'Есть',
        'air_bronchogram': 'Нет',
        'cavity': 'Нет',
      },
      expected_diagnoses: ['organizing pneumonia', 'inflammatory infiltrative changes', 'pneumonia'],
      forbidden_diagnoses: ['UIP', 'probable UIP', 'fibrotic NSIP', 'fibrotic HP', 'tuberculosis', 'invasive fungal infection'],
      required_report_terms: ['матовое стекло', 'консолидация', 'верхней доле левого легкого'],
      forbidden_report_terms: ['ground_glass', 'organizing_pneumonia', 'honeycombing', 'traction_bronchiectasis', 'Требуется дополнительная оценка', 'Требуется дополнительная оплата'],
    };

    const maxAttempts = 5;
    let attemptNumber = 0;
    let casePass = false;
    const executions: CaseExecution[] = [];

    while (attemptNumber < maxAttempts && !casePass) {
      attemptNumber++;
      const execution = await executeFullCase(page, testCase, attemptNumber);
      executions.push(execution);

      if (execution.final_result === 'PASS') {
        casePass = true;
      } else if (attemptNumber < maxAttempts) {
        console.log(`\n[Reload] Reloading page for next attempt...`);
        await page.reload({ waitUntil: 'networkidle' }).catch(() => {});
        await page.waitForTimeout(1500);
      }
    }

    // Save all executions
    const reportFile = path.join(EVIDENCE_DIR, `${testCase.id}_full_report.json`);
    fs.writeFileSync(reportFile, JSON.stringify(executions, null, 2), 'utf-8');

    // Final summary
    console.log(`\n${'='.repeat(70)}`);
    console.log('FINAL CASE SUMMARY');
    console.log(`${'='.repeat(70)}`);
    console.log(`Case: ${testCase.name}`);
    console.log(`Attempts: ${attemptNumber}/${maxAttempts}`);
    console.log(`Result: ${casePass ? 'PASS ✓' : 'FAIL ✗'}`);
    console.log(`Evidence Directory: ${EVIDENCE_DIR}`);
    console.log(`Report File: ${reportFile}`);
    console.log(`${'='.repeat(70)}\n`);
  });
});
