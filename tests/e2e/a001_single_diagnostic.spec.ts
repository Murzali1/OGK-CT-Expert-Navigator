/**
 * A001 Single Diagnostic Run - No retries, full diagnostics.
 *
 * Run ONE complete case with detailed logging to diagnose issues.
 */

import { test, Page } from '@playwright/test';
import * as fs from 'fs';
import * as path from 'path';

const BASE_URL = 'http://localhost:8080';
const EVIDENCE_DIR = path.join(process.cwd(), 'clinical_qa', 'single_diagnostic');

test('A001 Single Diagnostic', { timeout: 300000 }, async ({ page }) => {
  if (!fs.existsSync(EVIDENCE_DIR)) {
    fs.mkdirSync(EVIDENCE_DIR, { recursive: true });
  }

  const log: string[] = [];
  const logMessage = (msg: string) => {
    console.log(msg);
    log.push(`[${new Date().toISOString()}] ${msg}`);
  };

  try {
    logMessage('\n======== A001 SINGLE DIAGNOSTIC RUN ========\n');

    // Step 1: Navigate
    logMessage('[1] Opening browser at ' + BASE_URL);
    await page.goto(BASE_URL, { waitUntil: 'networkidle', timeout: 30000 });
    await page.waitForTimeout(2000);
    logMessage('[1] ✓ Browser loaded');

    // Step 2: Click location
    logMessage('[2] Clicking location: left-upper');
    const locationBtn = page.locator('[data-testid="region-left-upper"]');
    await locationBtn.click({ delay: 1000 });
    await page.waitForTimeout(1500);
    logMessage('[2] ✓ Location clicked');

    // Step 3: Click pattern
    logMessage('[3] Clicking pattern: ground-glass');
    const patternBtn = page.locator('[data-testid="pattern-ground-glass"]');
    await patternBtn.click({ delay: 1000 });
    await page.waitForTimeout(1500);
    logMessage('[3] ✓ Pattern clicked');

    // Step 4: Click distribution
    logMessage('[4] Clicking distribution: central');
    const distBtn = page.locator('[data-testid="distribution-central"]');
    await distBtn.click({ delay: 1000 });
    await page.waitForTimeout(2000);
    logMessage('[4] ✓ Distribution clicked');

    // Step 5: Answer Q1
    logMessage('\n[5] Question 1');
    let q1Text = '';
    const q1El = page.locator('[data-testid="current-question"]').first();
    if (await q1El.isVisible({ timeout: 10000 }).catch(() => false)) {
      q1Text = await q1El.textContent().catch(() => '');
      logMessage(`    Question: "${q1Text.substring(0, 60)}..."`);

      const q1Btn = page.locator('button:has-text("Есть")').first();
      if (await q1Btn.isVisible({ timeout: 5000 }).catch(() => false)) {
        await q1Btn.click({ delay: 1000 });
        await page.waitForTimeout(2000);
        logMessage('    [✓] Answered: Есть');
      } else {
        throw new Error('Q1 answer button not found');
      }
    } else {
      throw new Error('Q1 question not found');
    }

    // Step 6: Answer Q2
    logMessage('\n[6] Question 2');
    let q2Text = '';
    const q2El = page.locator('[data-testid="current-question"]').first();
    if (await q2El.isVisible({ timeout: 10000 }).catch(() => false)) {
      q2Text = await q2El.textContent().catch(() => '');
      logMessage(`    Question: "${q2Text.substring(0, 60)}..."`);

      const q2Btn = page.locator('button:has-text("Нет")').first();
      if (await q2Btn.isVisible({ timeout: 5000 }).catch(() => false)) {
        await q2Btn.click({ delay: 1000 });
        await page.waitForTimeout(2000);
        logMessage('    [✓] Answered: Нет');
      } else {
        throw new Error('Q2 answer button not found');
      }
    } else {
      throw new Error('Q2 question not found');
    }

    // Step 7: Check for completion card
    logMessage('\n[7] Checking for completion card');
    const completionCard = page.locator('[data-testid="completion-card"]').first();
    const isCompletion = await completionCard.isVisible({ timeout: 5000 }).catch(() => false);
    if (isCompletion) {
      const completionText = await completionCard.textContent().catch(() => '');
      logMessage(`    [✓] Completion card visible`);
      logMessage(`    Text: "${completionText.substring(0, 80)}..."`);

      // Step 8: Click Mark Complete
      logMessage('\n[8] Clicking Mark Finding Complete');

      // Try multiple selectors
      let completeBtn = page.locator('#markCompleteBtn').first();
      let isVisible = await completeBtn.isVisible({ timeout: 2000 }).catch(() => false);
      logMessage(`    Button #markCompleteBtn visible: ${isVisible}`);

      if (!isVisible) {
        completeBtn = page.locator('[data-testid="mark-finding-complete"]').first();
        isVisible = await completeBtn.isVisible({ timeout: 2000 }).catch(() => false);
        logMessage(`    Button [data-testid="mark-finding-complete"] visible: ${isVisible}`);
      }

      if (!isVisible) {
        const allButtons = await page.locator('button').all();
        for (const btn of allButtons) {
          const text = await btn.textContent().catch(() => '');
          if (text && text.includes('Mark Complete')) {
            completeBtn = btn;
            isVisible = true;
            logMessage(`    Found button with text: "${text.substring(0, 30)}..."`);
            break;
          }
        }
      }

      if (isVisible || await completeBtn.isEnabled({ timeout: 1000 }).catch(() => false)) {
        logMessage(`    Button enabled: ${await completeBtn.isEnabled({ timeout: 1000 }).catch(() => false)}`);
        try {
          await completeBtn.click({ delay: 1000, force: true });
          await page.waitForTimeout(3000);
          logMessage('    [✓] Mark Complete clicked (force)');
        } catch (e) {
          logMessage(`    ⚠ Click failed: ${e.message}, trying alternative approach`);
          // Try to click via JavaScript
          await page.evaluate((selector) => {
            const btn = document.querySelector(selector) as HTMLButtonElement;
            if (btn) btn.click();
          }, '#markCompleteBtn');
          await page.waitForTimeout(3000);
          logMessage('    [✓] Mark Complete clicked (JS)');
        }

        // Wait for overlay to disappear
        try {
          await page.locator('[class*="overlay"]').waitFor({ state: 'hidden', timeout: 5000 });
          await page.waitForTimeout(1000);
        } catch (e) {
          logMessage('    ⚠ Overlay wait timed out, continuing');
        }
      } else {
        logMessage(`    Button not found or visible, will try anyway`);
        try {
          await page.evaluate((selector) => {
            const btn = document.querySelector(selector) as HTMLButtonElement;
            if (btn) btn.click();
          }, '#markCompleteBtn');
          await page.waitForTimeout(3000);
          logMessage('    [✓] Mark Complete clicked (JS fallback)');
        } catch (e) {
          throw new Error(`Mark Complete button click failed: ${e.message}`);
        }
      }
    } else {
      logMessage('    ⚠ No completion card found, checking for questions...');
    }

    // Step 9: Click Generate Report
    logMessage('\n[9] Clicking Generate Report');
    const generateBtn = page.locator('[data-testid="generate-report"]');
    const isGenerateVisible = await generateBtn.isVisible({ timeout: 5000 }).catch(() => false);
    logMessage(`    Generate button visible: ${isGenerateVisible}`);

    if (isGenerateVisible) {
      await generateBtn.click({ delay: 1000, force: true });
      await page.waitForTimeout(3000);
      logMessage('    [✓] Generate Report clicked');
    } else {
      logMessage('    ⚠ Generate Report button not visible, skipping');
    }

    // Step 10: Wait for report API call
    logMessage('\n[10] Waiting for report generation API call');
    try {
      await page.waitForResponse(
        response => response.url().includes('/analyze') || response.url().includes('/report'),
        { timeout: 10000 }
      );
      logMessage('    [✓] Report API call detected');
      await page.waitForTimeout(2000);
    } catch (e) {
      logMessage('    ⚠ No report API call detected, continuing');
    }

    logMessage('\n[10b] Taking screenshot and checking page state');
    const screenshot = await page.screenshot({ path: path.join(EVIDENCE_DIR, 'after_generate_report.png') });
    logMessage(`    [✓] Screenshot saved (${screenshot.length} bytes)`);

    // Check what's on the page
    const allText = await page.textContent('body');
    logMessage(`    Page text length: ${allText?.length || 0} chars`);
    logMessage(`    Contains "матовое": ${allText?.includes('матовое')}`);
    logMessage(`    Contains "консолидация": ${allText?.includes('консолидация')}`);
    logMessage(`    Contains "Report": ${allText?.includes('Report')}`);

    // Try to find report text
    let reportText = '';

    const reportElements = ['[data-testid="report-impression"]', '[id="reportContent"]', '[class*="report-modal-body"]', '[class*="report-text"]'];
    for (const selector of reportElements) {
      const el = page.locator(selector).first();
      const isVisible = await el.isVisible({ timeout: 2000 }).catch(() => false);
      const text = await el.textContent().catch(() => '');
      logMessage(`    ${selector} (visible: ${isVisible}, length: ${text?.length || 0})`);

      if (text && text.length > 50 && !reportText) {
        reportText = text;
      }
    }

    if (reportText && reportText.length > 50) {
      logMessage(`\n    [✓] Report extracted (${reportText.length} chars)`);
      logMessage(`    Preview: "${reportText.substring(0, 150)}..."`);
    } else {
      logMessage(`\n    ⚠ Report not found in expected locations`);
      logMessage(`    Attempting page source analysis...`);

      reportText = await page.evaluate(() => {
        const elems = Array.from(document.querySelectorAll('*'));
        for (const el of elems) {
          const text = (el as any).textContent || '';
          if ((text.includes('матовое') || text.includes('консолидация')) && text.length > 100) {
            return text.substring(0, 800);
          }
        }
        return '';
      });

      if (reportText && reportText.length > 50) {
        logMessage(`    [✓] Report found via DOM scan (${reportText.length} chars)`);
      } else {
        logMessage(`    ✗ No report text found containing expected terms`);
      }
    }

    // Step 11: Save diagnostics
    logMessage('\n[11] Saving diagnostic data');
    const diagnostics = {
      timestamp: new Date().toISOString(),
      case: 'A001_GGO_CENTRAL',
      steps_completed: 11,
      questions_answered: 2,
      report_extracted: reportText.length > 50,
      report_length: reportText.length,
      report_preview: reportText.substring(0, 200),
      log: log,
    };

    fs.writeFileSync(
      path.join(EVIDENCE_DIR, 'diagnostics.json'),
      JSON.stringify(diagnostics, null, 2),
      'utf-8'
    );

    logMessage(`\n======== DIAGNOSTIC COMPLETE ========`);
    logMessage(`Report Extracted: ${reportText.length > 50 ? 'YES' : 'NO'}`);
    logMessage(`Report Length: ${reportText.length} chars`);

  } catch (error: any) {
    logMessage(`\n✗ ERROR: ${error.message}`);
    logMessage(`Stack: ${error.stack?.substring(0, 200)}`);

    // Save error log
    fs.writeFileSync(
      path.join(EVIDENCE_DIR, 'error_log.json'),
      JSON.stringify({ error: error.message, log }, null, 2),
      'utf-8'
    );
  }
});
