import { test, expect, Page } from '@playwright/test';
import {
  navigateTo,
  selectLungRegion,
  selectPattern,
  selectDistribution,
  answerQuestion,
  generateReport,
  getCurrentQuestion,
  getReportImpression,
  checkConsoleErrors,
  checkNetworkErrors
} from './helpers';
import * as fs from 'fs';
import * as path from 'path';

// Results directory
const RESULTS_DIR = '/private/tmp/claude-501/-Users-dr-murzalin-Projects-OGK-CT-Expert-Navigator/c2ada7e9-6652-4dc8-83fa-75e9b4251d73/scratchpad/phase3_results';
const SCREENSHOTS_DIR = path.join(RESULTS_DIR, 'screenshots');

interface ScenarioResult {
  scenario_id: string;
  scenario_name: string;
  workflow_steps: string[];
  screenshots: {
    [key: string]: string;
  };
  visible_final_report_text: string;
  console_status: string;
  console_errors: string[];
  network_status: string;
  network_errors: number[];
  clinical_validation: {
    mandatory_findings_check: string;
    hallucination_check: string;
    contradiction_check: string;
    forbidden_phrases_check: string;
  };
  physician_readability: string;
  clinical_utility: string;
  final_status: string;
  failure_reason_if_any: string;
}

// Helper: Ensure directories exist
function ensureDirectory(dir: string) {
  if (!fs.existsSync(dir)) {
    fs.mkdirSync(dir, { recursive: true });
  }
}

// Helper: Save screenshot
async function saveScreenshot(page: Page, name: string): Promise<string> {
  ensureDirectory(SCREENSHOTS_DIR);
  const filepath = path.join(SCREENSHOTS_DIR, `${name}.png`);
  await page.screenshot({ path: filepath });
  return filepath;
}

// Helper: Get visible report text
async function getVisibleReportText(page: Page): Promise<string> {
  return await page.textContent('body') || '';
}

// Helper: Clinical validation
function validateClinicalContent(reportText: string, scenario: number): {
  mandatory_findings: string;
  hallucination: string;
  contradiction: string;
  forbidden_phrases: string;
} {
  const checks = {
    mandatory_findings: 'PASS',
    hallucination: 'PASS',
    contradiction: 'PASS',
    forbidden_phrases: 'PASS'
  };

  // Forbidden patterns
  const forbiddenPatterns = [
    /undefined/i,
    /null/i,
    /NaN/i,
    /\[object\s+Object\]/i,
    /Cannot read/i,
    /TypeError/i,
    /ReferenceError/i
  ];

  forbiddenPatterns.forEach(pattern => {
    if (pattern.test(reportText)) {
      checks.forbidden_phrases = 'FAIL';
    }
  });

  // Scenario-specific validation
  if (scenario === 1) {
    // Isolated Focal Subpleural GGO - should NOT have UIP, fibrosis
    if (/UIP|фиброз|honeycombing|traction bronchiectasis/i.test(reportText)) {
      checks.mandatory_findings = 'FAIL';
      checks.contradiction = 'FAIL';
    }
  } else if (scenario === 2) {
    // GGO + Reticulation - NSIP/ILD possible, NOT UIP without traction
    if (/definite UIP|definite UIP/i.test(reportText) && !/traction bronchiectasis/i.test(reportText)) {
      checks.contradiction = 'FAIL';
    }
  } else if (scenario === 3) {
    // GGO + Consolidation - OP/infection
    if (!/consolidation|OP|организующ/i.test(reportText)) {
      checks.hallucination = 'FAIL';
    }
  } else if (scenario === 4) {
    // Diffuse Bilateral GGO + Reticulation + Traction - UIP possible
    if (!/fibrosis|UIP|NSIP/i.test(reportText)) {
      checks.mandatory_findings = 'FAIL';
    }
  } else if (scenario === 5) {
    // GGO + Air Trapping - HP pathway
    if (!/HP|гиперчувствительность|hypersensitivity/i.test(reportText)) {
      checks.hallucination = 'FAIL';
    }
  } else if (scenario === 6) {
    // Pure GGO only - safe fallback, no fibrosis
    if (/UIP|definite UIP|honeycombing without evidence/i.test(reportText)) {
      checks.contradiction = 'FAIL';
    }
  } else if (scenario === 7) {
    // GGO + Honeycombing - end-stage fibrosis
    if (!/honeycombing|UIP|end.stage|end-stage/i.test(reportText)) {
      checks.mandatory_findings = 'FAIL';
    }
  }

  return checks;
}

// Helper: Physician readability check
function checkPhysicianReadability(reportText: string): string {
  // Would an experienced radiologist sign this without editing?
  if (reportText.length < 50) return 'FAIL'; // Too short
  if (/undefined|null|NaN|Cannot/i.test(reportText)) return 'FAIL';
  if (!/findings|pattern|location|differential|diagnosis/i.test(reportText)) return 'FAIL';

  return 'PASS';
}

// Helper: Clinical utility check
function checkClinicalUtility(reportText: string): string {
  // Does it provide useful diagnostic guidance?
  if (/nonspecific|clinical correlation required|insufficient data/i.test(reportText) &&
      !/differential|diagnosis|consider|likely|compatible/i.test(reportText)) {
    return 'FAIL';
  }
  if (reportText.length < 100) return 'FAIL'; // Too generic/short

  return 'PASS';
}

test.describe('PHASE 3: CLINICAL GROUND GLASS VALIDATION', () => {
  const results: ScenarioResult[] = [];

  test.afterAll(async () => {
    // Save all results to JSON
    ensureDirectory(RESULTS_DIR);
    const resultsFile = path.join(RESULTS_DIR, 'phase3_results.json');
    fs.writeFileSync(resultsFile, JSON.stringify(results, null, 2));
    console.log(`\n✓ Results saved to ${resultsFile}`);
  });

  // SCENARIO 1: Isolated Focal Subpleural GGO
  test('SCENARIO_1: Isolated Focal Subpleural GGO', async ({ page }) => {
    const scenarioResult: ScenarioResult = {
      scenario_id: 'SCENARIO_1',
      scenario_name: 'Isolated Focal Subpleural GGO (No Consolidation, No Fibrosis)',
      workflow_steps: [],
      screenshots: {},
      visible_final_report_text: '',
      console_status: 'PENDING',
      console_errors: [],
      network_status: 'PENDING',
      network_errors: [],
      clinical_validation: {
        mandatory_findings_check: 'PENDING',
        hallucination_check: 'PENDING',
        contradiction_check: 'PENDING',
        forbidden_phrases_check: 'PENDING'
      },
      physician_readability: 'PENDING',
      clinical_utility: 'PENDING',
      final_status: 'PENDING',
      failure_reason_if_any: ''
    };

    try {
      // Navigate
      await navigateTo(page);
      scenarioResult.workflow_steps.push('App loaded');
      scenarioResult.screenshots['initial'] = await saveScreenshot(page, 's1_initial');

      // Step 1: Select Right Upper
      await selectLungRegion(page, 'right-upper');
      scenarioResult.workflow_steps.push('Selected location: Right Upper');

      // Step 2: Select Ground Glass
      await selectPattern(page, 'ground-glass');
      scenarioResult.workflow_steps.push('Selected pattern: Ground Glass');

      // Step 3: Select Focal extent
      try {
        await page.click('[data-testid="extent-focal"]');
        await page.waitForTimeout(300);
        scenarioResult.workflow_steps.push('Selected extent: Focal');
      } catch (e) {
        // Extent might not be a separate step
      }

      // Step 4: Select Subpleural distribution
      try {
        await selectDistribution(page, 'subpleural');
        scenarioResult.workflow_steps.push('Selected distribution: Subpleural');
      } catch (e) {
        // Distribution might not be a separate step
      }

      // Step 5: Wait for questions and answer NO to consolidation
      await page.waitForTimeout(500);
      await page.waitForSelector('[data-testid="answer-yes"], [data-testid="answer-no"], [data-testid="generate-report"]', { timeout: 5000 }).catch(() => {});

      // Look for consolidation question and answer NO
      try {
        const question = await getCurrentQuestion(page);
        if (question.toLowerCase().includes('consolidation') || question.toLowerCase().includes('консолид')) {
          await answerQuestion(page, 'no');
          scenarioResult.workflow_steps.push('Answered NO to consolidation');
        }
      } catch (e) {
        // No specific question to answer
      }

      // Step 6: Generate report
      try {
        await generateReport(page);
        await page.waitForTimeout(1000);
        scenarioResult.workflow_steps.push('Generated report');
      } catch (e) {
        // Report generation might auto-trigger
      }

      // Capture report screenshot
      scenarioResult.screenshots['final_report'] = await saveScreenshot(page, 's1_final_report');

      // Get visible report text
      const reportText = await getVisibleReportText(page);
      scenarioResult.visible_final_report_text = reportText;

      // Console audit
      const consoleErrors = await checkConsoleErrors(page);
      scenarioResult.console_errors = consoleErrors;
      scenarioResult.console_status = consoleErrors.length === 0 ? 'CLEAN' : 'HAS_ERRORS';

      // Network audit
      const networkErrors = await checkNetworkErrors(page);
      scenarioResult.network_errors = networkErrors;
      scenarioResult.network_status = networkErrors.length === 0 ? 'OK' : 'HAS_ERRORS';

      // Clinical validation
      const clinicalChecks = validateClinicalContent(reportText, 1);
      scenarioResult.clinical_validation.mandatory_findings_check = clinicalChecks.mandatory_findings;
      scenarioResult.clinical_validation.hallucination_check = clinicalChecks.hallucination;
      scenarioResult.clinical_validation.contradiction_check = clinicalChecks.contradiction;
      scenarioResult.clinical_validation.forbidden_phrases_check = clinicalChecks.forbidden_phrases;

      // Physician readability
      scenarioResult.physician_readability = checkPhysicianReadability(reportText);

      // Clinical utility
      scenarioResult.clinical_utility = checkClinicalUtility(reportText);

      // Final status
      const allChecksPassed =
        scenarioResult.console_status === 'CLEAN' &&
        scenarioResult.network_status === 'OK' &&
        Object.values(scenarioResult.clinical_validation).every(v => v === 'PASS') &&
        scenarioResult.physician_readability === 'PASS' &&
        scenarioResult.clinical_utility === 'PASS';

      scenarioResult.final_status = allChecksPassed ? 'PASS' : 'FAIL';

      if (!allChecksPassed) {
        const failures = [];
        if (scenarioResult.console_status !== 'CLEAN') failures.push('Console errors detected');
        if (scenarioResult.network_status !== 'OK') failures.push('Network errors detected');
        Object.entries(scenarioResult.clinical_validation).forEach(([key, val]) => {
          if (val !== 'PASS') failures.push(`Clinical check FAILED: ${key}`);
        });
        if (scenarioResult.physician_readability !== 'PASS') failures.push('Physician readability audit failed');
        if (scenarioResult.clinical_utility !== 'PASS') failures.push('Clinical utility audit failed');
        scenarioResult.failure_reason_if_any = failures.join('; ');
      }

    } catch (e) {
      scenarioResult.final_status = 'FAIL';
      scenarioResult.failure_reason_if_any = `Exception: ${(e as Error).message}`;
      console.error('Scenario 1 error:', e);
    }

    results.push(scenarioResult);
  });

  // SCENARIO 2: GGO + Reticulation
  test('SCENARIO_2: GGO + Reticulation (NSIP/ILD Pathway)', async ({ page }) => {
    const scenarioResult: ScenarioResult = {
      scenario_id: 'SCENARIO_2',
      scenario_name: 'GGO + Reticulation (NSIP/ILD pathway, no UIP without traction)',
      workflow_steps: [],
      screenshots: {},
      visible_final_report_text: '',
      console_status: 'PENDING',
      console_errors: [],
      network_status: 'PENDING',
      network_errors: [],
      clinical_validation: {
        mandatory_findings_check: 'PASS',
        hallucination_check: 'PASS',
        contradiction_check: 'PASS',
        forbidden_phrases_check: 'PASS'
      },
      physician_readability: 'PENDING',
      clinical_utility: 'PENDING',
      final_status: 'PENDING',
      failure_reason_if_any: ''
    };

    try {
      await navigateTo(page);
      scenarioResult.workflow_steps.push('App loaded');
      scenarioResult.screenshots['initial'] = await saveScreenshot(page, 's2_initial');

      // Location + GGO
      await selectLungRegion(page, 'right-lower');
      await selectPattern(page, 'ground-glass');
      scenarioResult.workflow_steps.push('Selected: Right Lower + Ground Glass');

      // Answer distribution if available
      try {
        await selectDistribution(page, 'central');
        scenarioResult.workflow_steps.push('Selected distribution: Central');
      } catch (e) {
        // Skip
      }

      await page.waitForTimeout(500);

      // Answer YES to reticulation
      try {
        const question = await getCurrentQuestion(page);
        if (question.toLowerCase().includes('reticulation') || question.toLowerCase().includes('reticular')) {
          await answerQuestion(page, 'yes');
          scenarioResult.workflow_steps.push('Answered YES to reticulation');
        }
      } catch (e) {
        // Try clicking reticulation pattern instead
        try {
          await selectPattern(page, 'reticulation');
          scenarioResult.workflow_steps.push('Selected reticulation pattern');
        } catch (e2) {
          // Skip
        }
      }

      await page.waitForTimeout(500);

      // Answer NO to traction bronchiectasis
      try {
        const question = await getCurrentQuestion(page);
        if (question.toLowerCase().includes('traction') || question.toLowerCase().includes('traction bronchiectasis')) {
          await answerQuestion(page, 'no');
          scenarioResult.workflow_steps.push('Answered NO to traction bronchiectasis');
        }
      } catch (e) {
        // Skip
      }

      // Generate report
      try {
        await generateReport(page);
        await page.waitForTimeout(1000);
      } catch (e) {
        // Skip
      }

      scenarioResult.screenshots['final_report'] = await saveScreenshot(page, 's2_final_report');
      scenarioResult.visible_final_report_text = await getVisibleReportText(page);

      // Audits
      const consoleErrors = await checkConsoleErrors(page);
      scenarioResult.console_errors = consoleErrors;
      scenarioResult.console_status = consoleErrors.length === 0 ? 'CLEAN' : 'HAS_ERRORS';

      const networkErrors = await checkNetworkErrors(page);
      scenarioResult.network_errors = networkErrors;
      scenarioResult.network_status = networkErrors.length === 0 ? 'OK' : 'HAS_ERRORS';

      // Clinical validation
      const clinicalChecks = validateClinicalContent(scenarioResult.visible_final_report_text, 2);
      scenarioResult.clinical_validation = clinicalChecks as any;

      scenarioResult.physician_readability = checkPhysicianReadability(scenarioResult.visible_final_report_text);
      scenarioResult.clinical_utility = checkClinicalUtility(scenarioResult.visible_final_report_text);

      const allChecksPassed =
        scenarioResult.console_status === 'CLEAN' &&
        scenarioResult.network_status === 'OK' &&
        Object.values(scenarioResult.clinical_validation).every(v => v === 'PASS') &&
        scenarioResult.physician_readability === 'PASS' &&
        scenarioResult.clinical_utility === 'PASS';

      scenarioResult.final_status = allChecksPassed ? 'PASS' : 'FAIL';

      if (!allChecksPassed) {
        const failures = [];
        if (scenarioResult.console_status !== 'CLEAN') failures.push('Console errors');
        if (scenarioResult.network_status !== 'OK') failures.push('Network errors');
        Object.entries(scenarioResult.clinical_validation).forEach(([key, val]) => {
          if (val !== 'PASS') failures.push(`${key} failed`);
        });
        if (scenarioResult.physician_readability !== 'PASS') failures.push('Physician readability failed');
        if (scenarioResult.clinical_utility !== 'PASS') failures.push('Clinical utility failed');
        scenarioResult.failure_reason_if_any = failures.join('; ');
      }

    } catch (e) {
      scenarioResult.final_status = 'FAIL';
      scenarioResult.failure_reason_if_any = `Exception: ${(e as Error).message}`;
    }

    results.push(scenarioResult);
  });

  // SCENARIO 3: GGO + Consolidation
  test('SCENARIO_3: GGO + Consolidation (OP/Infection Pathway)', async ({ page }) => {
    const scenarioResult: ScenarioResult = {
      scenario_id: 'SCENARIO_3',
      scenario_name: 'GGO + Consolidation (OP/Infection pathway)',
      workflow_steps: [],
      screenshots: {},
      visible_final_report_text: '',
      console_status: 'PENDING',
      console_errors: [],
      network_status: 'PENDING',
      network_errors: [],
      clinical_validation: {
        mandatory_findings_check: 'PASS',
        hallucination_check: 'PASS',
        contradiction_check: 'PASS',
        forbidden_phrases_check: 'PASS'
      },
      physician_readability: 'PENDING',
      clinical_utility: 'PENDING',
      final_status: 'PENDING',
      failure_reason_if_any: ''
    };

    try {
      await navigateTo(page);
      scenarioResult.workflow_steps.push('App loaded');
      scenarioResult.screenshots['initial'] = await saveScreenshot(page, 's3_initial');

      // Location + GGO
      await selectLungRegion(page, 'left-upper');
      await selectPattern(page, 'ground-glass');
      scenarioResult.workflow_steps.push('Selected: Left Upper + Ground Glass');

      try {
        await selectDistribution(page, 'central');
        scenarioResult.workflow_steps.push('Selected distribution: Central');
      } catch (e) {
        // Skip
      }

      await page.waitForTimeout(500);

      // Select consolidation pattern
      try {
        await selectPattern(page, 'consolidation');
        scenarioResult.workflow_steps.push('Selected consolidation pattern');
      } catch (e) {
        // Try answering question instead
        try {
          const question = await getCurrentQuestion(page);
          if (question.toLowerCase().includes('consolidation')) {
            await answerQuestion(page, 'yes');
            scenarioResult.workflow_steps.push('Answered YES to consolidation');
          }
        } catch (e2) {
          // Skip
        }
      }

      await page.waitForTimeout(500);

      // Answer about air bronchogram if asked
      try {
        const question = await getCurrentQuestion(page);
        if (question.toLowerCase().includes('air bronchogram')) {
          await answerQuestion(page, 'yes');
          scenarioResult.workflow_steps.push('Answered YES to air bronchogram');
        }
      } catch (e) {
        // Skip
      }

      // Generate report
      try {
        await generateReport(page);
        await page.waitForTimeout(1000);
      } catch (e) {
        // Skip
      }

      scenarioResult.screenshots['final_report'] = await saveScreenshot(page, 's3_final_report');
      scenarioResult.visible_final_report_text = await getVisibleReportText(page);

      // Audits
      const consoleErrors = await checkConsoleErrors(page);
      scenarioResult.console_errors = consoleErrors;
      scenarioResult.console_status = consoleErrors.length === 0 ? 'CLEAN' : 'HAS_ERRORS';

      const networkErrors = await checkNetworkErrors(page);
      scenarioResult.network_errors = networkErrors;
      scenarioResult.network_status = networkErrors.length === 0 ? 'OK' : 'HAS_ERRORS';

      const clinicalChecks = validateClinicalContent(scenarioResult.visible_final_report_text, 3);
      scenarioResult.clinical_validation = clinicalChecks as any;

      scenarioResult.physician_readability = checkPhysicianReadability(scenarioResult.visible_final_report_text);
      scenarioResult.clinical_utility = checkClinicalUtility(scenarioResult.visible_final_report_text);

      const allChecksPassed =
        scenarioResult.console_status === 'CLEAN' &&
        scenarioResult.network_status === 'OK' &&
        Object.values(scenarioResult.clinical_validation).every(v => v === 'PASS') &&
        scenarioResult.physician_readability === 'PASS' &&
        scenarioResult.clinical_utility === 'PASS';

      scenarioResult.final_status = allChecksPassed ? 'PASS' : 'FAIL';

      if (!allChecksPassed) {
        const failures = [];
        if (scenarioResult.console_status !== 'CLEAN') failures.push('Console errors');
        if (scenarioResult.network_status !== 'OK') failures.push('Network errors');
        Object.entries(scenarioResult.clinical_validation).forEach(([key, val]) => {
          if (val !== 'PASS') failures.push(`${key} failed`);
        });
        if (scenarioResult.physician_readability !== 'PASS') failures.push('Physician readability failed');
        if (scenarioResult.clinical_utility !== 'PASS') failures.push('Clinical utility failed');
        scenarioResult.failure_reason_if_any = failures.join('; ');
      }

    } catch (e) {
      scenarioResult.final_status = 'FAIL';
      scenarioResult.failure_reason_if_any = `Exception: ${(e as Error).message}`;
    }

    results.push(scenarioResult);
  });

  // SCENARIO 4: Diffuse Bilateral GGO + Reticulation + Traction
  test('SCENARIO_4: Diffuse Bilateral GGO + Reticulation + Traction (Fibrosis)', async ({ page }) => {
    const scenarioResult: ScenarioResult = {
      scenario_id: 'SCENARIO_4',
      scenario_name: 'Diffuse Bilateral GGO + Reticulation + Traction (Fibrosis Pathway)',
      workflow_steps: [],
      screenshots: {},
      visible_final_report_text: '',
      console_status: 'PENDING',
      console_errors: [],
      network_status: 'PENDING',
      network_errors: [],
      clinical_validation: {
        mandatory_findings_check: 'PASS',
        hallucination_check: 'PASS',
        contradiction_check: 'PASS',
        forbidden_phrases_check: 'PASS'
      },
      physician_readability: 'PENDING',
      clinical_utility: 'PENDING',
      final_status: 'PENDING',
      failure_reason_if_any: ''
    };

    try {
      await navigateTo(page);
      scenarioResult.workflow_steps.push('App loaded');
      scenarioResult.screenshots['initial'] = await saveScreenshot(page, 's4_initial');

      // Bilateral location
      await selectLungRegion(page, 'bilateral');
      await selectPattern(page, 'ground-glass');
      scenarioResult.workflow_steps.push('Selected: Bilateral + Ground Glass');

      try {
        await selectDistribution(page, 'diffuse');
        scenarioResult.workflow_steps.push('Selected distribution: Diffuse');
      } catch (e) {
        // Skip
      }

      await page.waitForTimeout(500);

      // Answer YES to reticulation
      try {
        const question = await getCurrentQuestion(page);
        if (question.toLowerCase().includes('reticulation')) {
          await answerQuestion(page, 'yes');
          scenarioResult.workflow_steps.push('Answered YES to reticulation');
        }
      } catch (e) {
        // Skip
      }

      await page.waitForTimeout(500);

      // Answer YES to traction
      try {
        const question = await getCurrentQuestion(page);
        if (question.toLowerCase().includes('traction')) {
          await answerQuestion(page, 'yes');
          scenarioResult.workflow_steps.push('Answered YES to traction bronchiectasis');
        }
      } catch (e) {
        // Skip
      }

      await page.waitForTimeout(500);

      // Answer NO to honeycombing
      try {
        const question = await getCurrentQuestion(page);
        if (question.toLowerCase().includes('honeycombing')) {
          await answerQuestion(page, 'no');
          scenarioResult.workflow_steps.push('Answered NO to honeycombing');
        }
      } catch (e) {
        // Skip
      }

      // Generate report
      try {
        await generateReport(page);
        await page.waitForTimeout(1000);
      } catch (e) {
        // Skip
      }

      scenarioResult.screenshots['final_report'] = await saveScreenshot(page, 's4_final_report');
      scenarioResult.visible_final_report_text = await getVisibleReportText(page);

      // Audits
      const consoleErrors = await checkConsoleErrors(page);
      scenarioResult.console_errors = consoleErrors;
      scenarioResult.console_status = consoleErrors.length === 0 ? 'CLEAN' : 'HAS_ERRORS';

      const networkErrors = await checkNetworkErrors(page);
      scenarioResult.network_errors = networkErrors;
      scenarioResult.network_status = networkErrors.length === 0 ? 'OK' : 'HAS_ERRORS';

      const clinicalChecks = validateClinicalContent(scenarioResult.visible_final_report_text, 4);
      scenarioResult.clinical_validation = clinicalChecks as any;

      scenarioResult.physician_readability = checkPhysicianReadability(scenarioResult.visible_final_report_text);
      scenarioResult.clinical_utility = checkClinicalUtility(scenarioResult.visible_final_report_text);

      const allChecksPassed =
        scenarioResult.console_status === 'CLEAN' &&
        scenarioResult.network_status === 'OK' &&
        Object.values(scenarioResult.clinical_validation).every(v => v === 'PASS') &&
        scenarioResult.physician_readability === 'PASS' &&
        scenarioResult.clinical_utility === 'PASS';

      scenarioResult.final_status = allChecksPassed ? 'PASS' : 'FAIL';

      if (!allChecksPassed) {
        const failures = [];
        if (scenarioResult.console_status !== 'CLEAN') failures.push('Console errors');
        if (scenarioResult.network_status !== 'OK') failures.push('Network errors');
        Object.entries(scenarioResult.clinical_validation).forEach(([key, val]) => {
          if (val !== 'PASS') failures.push(`${key} failed`);
        });
        if (scenarioResult.physician_readability !== 'PASS') failures.push('Physician readability failed');
        if (scenarioResult.clinical_utility !== 'PASS') failures.push('Clinical utility failed');
        scenarioResult.failure_reason_if_any = failures.join('; ');
      }

    } catch (e) {
      scenarioResult.final_status = 'FAIL';
      scenarioResult.failure_reason_if_any = `Exception: ${(e as Error).message}`;
    }

    results.push(scenarioResult);
  });

  // SCENARIO 5: GGO + Air Trapping
  test('SCENARIO_5: GGO + Air Trapping/Mosaic (HP Pathway)', async ({ page }) => {
    const scenarioResult: ScenarioResult = {
      scenario_id: 'SCENARIO_5',
      scenario_name: 'GGO + Air Trapping/Mosaic (HP Pathway)',
      workflow_steps: [],
      screenshots: {},
      visible_final_report_text: '',
      console_status: 'PENDING',
      console_errors: [],
      network_status: 'PENDING',
      network_errors: [],
      clinical_validation: {
        mandatory_findings_check: 'PASS',
        hallucination_check: 'PASS',
        contradiction_check: 'PASS',
        forbidden_phrases_check: 'PASS'
      },
      physician_readability: 'PENDING',
      clinical_utility: 'PENDING',
      final_status: 'PENDING',
      failure_reason_if_any: ''
    };

    try {
      await navigateTo(page);
      scenarioResult.workflow_steps.push('App loaded');
      scenarioResult.screenshots['initial'] = await saveScreenshot(page, 's5_initial');

      // Location + GGO
      await selectLungRegion(page, 'bilateral');
      await selectPattern(page, 'ground-glass');
      scenarioResult.workflow_steps.push('Selected: Bilateral + Ground Glass');

      try {
        await selectDistribution(page, 'central');
      } catch (e) {
        // Skip
      }

      await page.waitForTimeout(500);

      // Answer YES to air trapping or mosaic pattern
      try {
        const question = await getCurrentQuestion(page);
        if (question.toLowerCase().includes('air trapping') || question.toLowerCase().includes('mosaic')) {
          await answerQuestion(page, 'yes');
          scenarioResult.workflow_steps.push('Answered YES to air trapping/mosaic');
        }
      } catch (e) {
        // Skip
      }

      // Generate report
      try {
        await generateReport(page);
        await page.waitForTimeout(1000);
      } catch (e) {
        // Skip
      }

      scenarioResult.screenshots['final_report'] = await saveScreenshot(page, 's5_final_report');
      scenarioResult.visible_final_report_text = await getVisibleReportText(page);

      // Audits
      const consoleErrors = await checkConsoleErrors(page);
      scenarioResult.console_errors = consoleErrors;
      scenarioResult.console_status = consoleErrors.length === 0 ? 'CLEAN' : 'HAS_ERRORS';

      const networkErrors = await checkNetworkErrors(page);
      scenarioResult.network_errors = networkErrors;
      scenarioResult.network_status = networkErrors.length === 0 ? 'OK' : 'HAS_ERRORS';

      const clinicalChecks = validateClinicalContent(scenarioResult.visible_final_report_text, 5);
      scenarioResult.clinical_validation = clinicalChecks as any;

      scenarioResult.physician_readability = checkPhysicianReadability(scenarioResult.visible_final_report_text);
      scenarioResult.clinical_utility = checkClinicalUtility(scenarioResult.visible_final_report_text);

      const allChecksPassed =
        scenarioResult.console_status === 'CLEAN' &&
        scenarioResult.network_status === 'OK' &&
        Object.values(scenarioResult.clinical_validation).every(v => v === 'PASS') &&
        scenarioResult.physician_readability === 'PASS' &&
        scenarioResult.clinical_utility === 'PASS';

      scenarioResult.final_status = allChecksPassed ? 'PASS' : 'FAIL';

      if (!allChecksPassed) {
        const failures = [];
        if (scenarioResult.console_status !== 'CLEAN') failures.push('Console errors');
        if (scenarioResult.network_status !== 'OK') failures.push('Network errors');
        Object.entries(scenarioResult.clinical_validation).forEach(([key, val]) => {
          if (val !== 'PASS') failures.push(`${key} failed`);
        });
        if (scenarioResult.physician_readability !== 'PASS') failures.push('Physician readability failed');
        if (scenarioResult.clinical_utility !== 'PASS') failures.push('Clinical utility failed');
        scenarioResult.failure_reason_if_any = failures.join('; ');
      }

    } catch (e) {
      scenarioResult.final_status = 'FAIL';
      scenarioResult.failure_reason_if_any = `Exception: ${(e as Error).message}`;
    }

    results.push(scenarioResult);
  });

  // SCENARIO 6: Pure GGO only
  test('SCENARIO_6: Pure GGO Only (Safe Fallback, No Fibrosis)', async ({ page }) => {
    const scenarioResult: ScenarioResult = {
      scenario_id: 'SCENARIO_6',
      scenario_name: 'Pure GGO Only (Safe Fallback, No Fibrosis)',
      workflow_steps: [],
      screenshots: {},
      visible_final_report_text: '',
      console_status: 'PENDING',
      console_errors: [],
      network_status: 'PENDING',
      network_errors: [],
      clinical_validation: {
        mandatory_findings_check: 'PASS',
        hallucination_check: 'PASS',
        contradiction_check: 'PASS',
        forbidden_phrases_check: 'PASS'
      },
      physician_readability: 'PENDING',
      clinical_utility: 'PENDING',
      final_status: 'PENDING',
      failure_reason_if_any: ''
    };

    try {
      await navigateTo(page);
      scenarioResult.workflow_steps.push('App loaded');
      scenarioResult.screenshots['initial'] = await saveScreenshot(page, 's6_initial');

      // Location + only GGO
      await selectLungRegion(page, 'bilateral');
      await selectPattern(page, 'ground-glass');
      scenarioResult.workflow_steps.push('Selected: Bilateral + Ground Glass ONLY');

      try {
        await selectDistribution(page, 'central');
      } catch (e) {
        // Skip
      }

      await page.waitForTimeout(500);

      // Answer NO to all additional patterns
      let answerCount = 0;
      while (answerCount < 5) {
        try {
          const question = await getCurrentQuestion(page);
          const questionLower = question.toLowerCase();

          if (questionLower.includes('reticulation') ||
              questionLower.includes('fibrosis') ||
              questionLower.includes('honeycombing') ||
              questionLower.includes('traction') ||
              questionLower.includes('consolidation')) {
            await answerQuestion(page, 'no');
            scenarioResult.workflow_steps.push(`Answered NO to: ${question.substring(0, 50)}`);
            answerCount++;
            await page.waitForTimeout(300);
          } else {
            break;
          }
        } catch (e) {
          break;
        }
      }

      // Generate report
      try {
        await generateReport(page);
        await page.waitForTimeout(1000);
      } catch (e) {
        // Skip
      }

      scenarioResult.screenshots['final_report'] = await saveScreenshot(page, 's6_final_report');
      scenarioResult.visible_final_report_text = await getVisibleReportText(page);

      // Audits
      const consoleErrors = await checkConsoleErrors(page);
      scenarioResult.console_errors = consoleErrors;
      scenarioResult.console_status = consoleErrors.length === 0 ? 'CLEAN' : 'HAS_ERRORS';

      const networkErrors = await checkNetworkErrors(page);
      scenarioResult.network_errors = networkErrors;
      scenarioResult.network_status = networkErrors.length === 0 ? 'OK' : 'HAS_ERRORS';

      const clinicalChecks = validateClinicalContent(scenarioResult.visible_final_report_text, 6);
      scenarioResult.clinical_validation = clinicalChecks as any;

      scenarioResult.physician_readability = checkPhysicianReadability(scenarioResult.visible_final_report_text);
      scenarioResult.clinical_utility = checkClinicalUtility(scenarioResult.visible_final_report_text);

      const allChecksPassed =
        scenarioResult.console_status === 'CLEAN' &&
        scenarioResult.network_status === 'OK' &&
        Object.values(scenarioResult.clinical_validation).every(v => v === 'PASS') &&
        scenarioResult.physician_readability === 'PASS' &&
        scenarioResult.clinical_utility === 'PASS';

      scenarioResult.final_status = allChecksPassed ? 'PASS' : 'FAIL';

      if (!allChecksPassed) {
        const failures = [];
        if (scenarioResult.console_status !== 'CLEAN') failures.push('Console errors');
        if (scenarioResult.network_status !== 'OK') failures.push('Network errors');
        Object.entries(scenarioResult.clinical_validation).forEach(([key, val]) => {
          if (val !== 'PASS') failures.push(`${key} failed`);
        });
        if (scenarioResult.physician_readability !== 'PASS') failures.push('Physician readability failed');
        if (scenarioResult.clinical_utility !== 'PASS') failures.push('Clinical utility failed');
        scenarioResult.failure_reason_if_any = failures.join('; ');
      }

    } catch (e) {
      scenarioResult.final_status = 'FAIL';
      scenarioResult.failure_reason_if_any = `Exception: ${(e as Error).message}`;
    }

    results.push(scenarioResult);
  });

  // SCENARIO 7: GGO + Honeycombing
  test('SCENARIO_7: GGO + Honeycombing (End-Stage Fibrosis)', async ({ page }) => {
    const scenarioResult: ScenarioResult = {
      scenario_id: 'SCENARIO_7',
      scenario_name: 'GGO + Honeycombing (End-Stage Fibrosis)',
      workflow_steps: [],
      screenshots: {},
      visible_final_report_text: '',
      console_status: 'PENDING',
      console_errors: [],
      network_status: 'PENDING',
      network_errors: [],
      clinical_validation: {
        mandatory_findings_check: 'PASS',
        hallucination_check: 'PASS',
        contradiction_check: 'PASS',
        forbidden_phrases_check: 'PASS'
      },
      physician_readability: 'PENDING',
      clinical_utility: 'PENDING',
      final_status: 'PENDING',
      failure_reason_if_any: ''
    };

    try {
      await navigateTo(page);
      scenarioResult.workflow_steps.push('App loaded');
      scenarioResult.screenshots['initial'] = await saveScreenshot(page, 's7_initial');

      // Location + GGO
      await selectLungRegion(page, 'bilateral');
      await selectPattern(page, 'ground-glass');
      scenarioResult.workflow_steps.push('Selected: Bilateral + Ground Glass');

      try {
        await selectDistribution(page, 'subpleural');
      } catch (e) {
        // Skip
      }

      await page.waitForTimeout(500);

      // Answer YES to honeycombing
      try {
        const question = await getCurrentQuestion(page);
        if (question.toLowerCase().includes('honeycombing')) {
          await answerQuestion(page, 'yes');
          scenarioResult.workflow_steps.push('Answered YES to honeycombing');
        }
      } catch (e) {
        // Try pattern instead
        try {
          await selectPattern(page, 'honeycombing');
          scenarioResult.workflow_steps.push('Selected honeycombing pattern');
        } catch (e2) {
          // Skip
        }
      }

      await page.waitForTimeout(500);

      // Answer YES to traction
      try {
        const question = await getCurrentQuestion(page);
        if (question.toLowerCase().includes('traction')) {
          await answerQuestion(page, 'yes');
          scenarioResult.workflow_steps.push('Answered YES to traction bronchiectasis');
        }
      } catch (e) {
        // Skip
      }

      await page.waitForTimeout(500);

      // Answer YES to reticulation
      try {
        const question = await getCurrentQuestion(page);
        if (question.toLowerCase().includes('reticulation')) {
          await answerQuestion(page, 'yes');
          scenarioResult.workflow_steps.push('Answered YES to reticulation');
        }
      } catch (e) {
        // Skip
      }

      // Generate report
      try {
        await generateReport(page);
        await page.waitForTimeout(1000);
      } catch (e) {
        // Skip
      }

      scenarioResult.screenshots['final_report'] = await saveScreenshot(page, 's7_final_report');
      scenarioResult.visible_final_report_text = await getVisibleReportText(page);

      // Audits
      const consoleErrors = await checkConsoleErrors(page);
      scenarioResult.console_errors = consoleErrors;
      scenarioResult.console_status = consoleErrors.length === 0 ? 'CLEAN' : 'HAS_ERRORS';

      const networkErrors = await checkNetworkErrors(page);
      scenarioResult.network_errors = networkErrors;
      scenarioResult.network_status = networkErrors.length === 0 ? 'OK' : 'HAS_ERRORS';

      const clinicalChecks = validateClinicalContent(scenarioResult.visible_final_report_text, 7);
      scenarioResult.clinical_validation = clinicalChecks as any;

      scenarioResult.physician_readability = checkPhysicianReadability(scenarioResult.visible_final_report_text);
      scenarioResult.clinical_utility = checkClinicalUtility(scenarioResult.visible_final_report_text);

      const allChecksPassed =
        scenarioResult.console_status === 'CLEAN' &&
        scenarioResult.network_status === 'OK' &&
        Object.values(scenarioResult.clinical_validation).every(v => v === 'PASS') &&
        scenarioResult.physician_readability === 'PASS' &&
        scenarioResult.clinical_utility === 'PASS';

      scenarioResult.final_status = allChecksPassed ? 'PASS' : 'FAIL';

      if (!allChecksPassed) {
        const failures = [];
        if (scenarioResult.console_status !== 'CLEAN') failures.push('Console errors');
        if (scenarioResult.network_status !== 'OK') failures.push('Network errors');
        Object.entries(scenarioResult.clinical_validation).forEach(([key, val]) => {
          if (val !== 'PASS') failures.push(`${key} failed`);
        });
        if (scenarioResult.physician_readability !== 'PASS') failures.push('Physician readability failed');
        if (scenarioResult.clinical_utility !== 'PASS') failures.push('Clinical utility failed');
        scenarioResult.failure_reason_if_any = failures.join('; ');
      }

    } catch (e) {
      scenarioResult.final_status = 'FAIL';
      scenarioResult.failure_reason_if_any = `Exception: ${(e as Error).message}`;
    }

    results.push(scenarioResult);
  });
});
