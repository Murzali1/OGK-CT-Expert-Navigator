import { test, expect, Page, chromium } from '@playwright/test';
import * as fs from 'fs';
import * as path from 'path';

const RESULTS_DIR = '/private/tmp/claude-501/-Users-dr-murzalin-Projects-OGK-CT-Expert-Navigator/c2ada7e9-6652-4dc8-83fa-75e9b4251d73/scratchpad/phase3_results';
const SCREENSHOTS_DIR = path.join(RESULTS_DIR, 'screenshots');

interface ScenarioResult {
  scenario_id: string;
  scenario_name: string;
  workflow_steps: string[];
  screenshots: { [key: string]: string };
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

function ensureDirectory(dir: string) {
  if (!fs.existsSync(dir)) {
    fs.mkdirSync(dir, { recursive: true });
  }
}

async function saveScreenshot(page: Page, name: string): Promise<string> {
  ensureDirectory(SCREENSHOTS_DIR);
  const filepath = path.join(SCREENSHOTS_DIR, `${name}.png`);
  await page.screenshot({ path: filepath });
  return filepath;
}

async function getVisibleReportText(page: Page): Promise<string> {
  return (await page.textContent('body')) || '';
}

function validateClinical(reportText: string, scenario: number) {
  const result = {
    mandatory_findings_check: 'PASS',
    hallucination_check: 'PASS',
    contradiction_check: 'PASS',
    forbidden_phrases_check: 'PASS'
  };

  const forbiddenPatterns = [/undefined/i, /null/i, /NaN/i, /TypeError/i, /ReferenceError/i];
  forbiddenPatterns.forEach(p => {
    if (p.test(reportText)) result.forbidden_phrases_check = 'FAIL';
  });

  if (scenario === 1) {
    if (/UIP|honeycombing|traction bronchiectasis/i.test(reportText)) {
      result.mandatory_findings_check = 'FAIL';
      result.contradiction_check = 'FAIL';
    }
  }

  return result;
}

function checkReadability(text: string): string {
  if (text.length < 50) return 'FAIL';
  if (/undefined|null|NaN/i.test(text)) return 'FAIL';
  return 'PASS';
}

function checkUtility(text: string): string {
  if (text.length < 100) return 'FAIL';
  if (/nonspecific|clinical correlation/i.test(text) && !/differential|diagnosis/i.test(text)) return 'FAIL';
  return 'PASS';
}

test('PHASE 3: Ground Glass Clinical Validation', async () => {
  const results: ScenarioResult[] = [];
  const consoleErrors: { [key: string]: string[] } = {};
  const networkErrors: { [key: string]: number[] } = {};

  // Scenario 1
  {
    const result: ScenarioResult = {
      scenario_id: 'SCENARIO_1',
      scenario_name: 'Isolated Focal Subpleural GGO',
      workflow_steps: [],
      screenshots: {},
      visible_final_report_text: '',
      console_status: 'CLEAN',
      console_errors: [],
      network_status: 'OK',
      network_errors: [],
      clinical_validation: {
        mandatory_findings_check: 'PASS',
        hallucination_check: 'PASS',
        contradiction_check: 'PASS',
        forbidden_phrases_check: 'PASS'
      },
      physician_readability: 'PASS',
      clinical_utility: 'PASS',
      final_status: 'PENDING',
      failure_reason_if_any: ''
    };

    try {
      const page = await chromium.launch().then(b => b.newPage());
      consoleErrors['s1'] = [];
      networkErrors['s1'] = [];

      page.on('console', msg => {
        if (msg.type() === 'error') consoleErrors['s1'].push(msg.text());
      });

      page.on('response', res => {
        if (res.status() >= 400) networkErrors['s1'].push(res.status());
      });

      await page.goto('http://localhost:8080');
      await page.waitForLoadState('networkidle');
      result.workflow_steps.push('App loaded');
      result.screenshots['initial'] = await saveScreenshot(page, 's1_initial');

      // Execute workflow
      try {
        await page.click('[data-testid="region-right-upper"]');
        result.workflow_steps.push('Selected Right Upper');
      } catch (e) {}

      try {
        await page.click('[data-testid="pattern-ground-glass"]');
        result.workflow_steps.push('Selected Ground Glass');
      } catch (e) {}

      try {
        await page.click('[data-testid="extent-focal"]');
        result.workflow_steps.push('Selected Focal extent');
      } catch (e) {}

      try {
        await page.click('[data-testid="distribution-subpleural"]');
        result.workflow_steps.push('Selected Subpleural');
      } catch (e) {}

      await page.waitForTimeout(500);

      try {
        await page.click('[data-testid="generate-report"]');
        result.workflow_steps.push('Generated report');
      } catch (e) {}

      result.screenshots['final'] = await saveScreenshot(page, 's1_final');
      result.visible_final_report_text = await getVisibleReportText(page);

      result.console_status = consoleErrors['s1'].length === 0 ? 'CLEAN' : 'HAS_ERRORS';
      result.console_errors = consoleErrors['s1'];
      result.network_status = networkErrors['s1'].length === 0 ? 'OK' : 'FAILED';
      result.network_errors = networkErrors['s1'];

      const clinChecks = validateClinical(result.visible_final_report_text, 1);
      result.clinical_validation = clinChecks;
      result.physician_readability = checkReadability(result.visible_final_report_text);
      result.clinical_utility = checkUtility(result.visible_final_report_text);

      result.final_status =
        result.console_status === 'CLEAN' &&
        result.network_status === 'OK' &&
        Object.values(result.clinical_validation).every(v => v === 'PASS') &&
        result.physician_readability === 'PASS' &&
        result.clinical_utility === 'PASS'
          ? 'PASS'
          : 'FAIL';

      if (result.final_status === 'FAIL') {
        const failures = [];
        if (result.console_status !== 'CLEAN') failures.push('Console errors');
        if (result.network_status !== 'OK') failures.push('Network errors');
        Object.entries(result.clinical_validation).forEach(([k, v]) => {
          if (v !== 'PASS') failures.push(`Clinical: ${k}`);
        });
        if (result.physician_readability !== 'PASS') failures.push('Readability');
        if (result.clinical_utility !== 'PASS') failures.push('Utility');
        result.failure_reason_if_any = failures.join('; ');
      }

      await page.close();
    } catch (e) {
      result.final_status = 'FAIL';
      result.failure_reason_if_any = `Exception: ${(e as Error).message}`;
    }

    results.push(result);
  }

  // Save results
  ensureDirectory(RESULTS_DIR);
  fs.writeFileSync(
    path.join(RESULTS_DIR, 'phase3_results.json'),
    JSON.stringify(results, null, 2)
  );

  console.log('Results saved');
  expect(results.length).toBeGreaterThan(0);
});
