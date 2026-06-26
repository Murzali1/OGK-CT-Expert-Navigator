/**
 * A001 Patch Verification - Verify report generation fix works
 */

import { test } from '@playwright/test';
import * as fs from 'fs';
import * as path from 'path';

const BASE_URL = 'http://localhost:8080';
const VERIFY_DIR = path.join(process.cwd(), 'clinical_qa', 'patch_verification');

test('A001 Verify Patch - Report Generation', { timeout: 300000 }, async ({ page }) => {
  if (!fs.existsSync(VERIFY_DIR)) {
    fs.mkdirSync(VERIFY_DIR, { recursive: true });
  }

  try {
    console.log('\n======== A001 PATCH VERIFICATION ========\n');

    // Setup tracking
    const apiCalls = await page.evaluate(() => {
      (window as any)._apiCalls = [];
      return (window as any)._apiCalls;
    });

    // Hook into fetch to track /analyze calls
    await page.addInitScript(() => {
      const originalFetch = window.fetch;
      (window as any).fetch = function(...args: any[]) {
        const url = args[0];
        if (typeof url === 'string' && url.includes('/analyze')) {
          console.log(`[FETCH] /analyze called`);
          (window as any)._analyzeCallTime = new Date().toISOString();
        }
        return originalFetch.apply(this, args);
      };
    });

    // Run through workflow
    console.log('[1] Opening browser');
    await page.goto(BASE_URL, { waitUntil: 'networkidle' });
    await page.waitForTimeout(2000);

    console.log('[2] Clicking location: left-upper');
    await page.locator('[data-testid="region-left-upper"]').click({ delay: 1000 });
    await page.waitForTimeout(1500);

    console.log('[3] Clicking pattern: ground-glass');
    await page.locator('[data-testid="pattern-ground-glass"]').click({ delay: 1000 });
    await page.waitForTimeout(1500);

    console.log('[4] Clicking distribution: central');
    await page.locator('[data-testid="distribution-central"]').click({ delay: 1000 });
    await page.waitForTimeout(2000);

    console.log('[5] Answering Q1: consolidation = Есть');
    const q1 = await page.locator('[data-testid="current-question"]').first();
    await q1.waitFor({ state: 'visible', timeout: 10000 });
    await page.locator('button:has-text("Есть")').first().click({ delay: 1000 });
    await page.waitForTimeout(2000);

    console.log('[6] Answering Q2: air_bronchogram = Нет');
    const q2 = await page.locator('[data-testid="current-question"]').first();
    await q2.waitFor({ state: 'visible', timeout: 10000 });
    await page.locator('button:has-text("Нет")').first().click({ delay: 1000 });
    await page.waitForTimeout(2000);

    console.log('[7] Completion card appeared');
    const completion = await page.locator('[data-testid="completion-card"]').first();
    await completion.waitFor({ state: 'visible', timeout: 5000 });

    console.log('[8] Clicking Mark Complete');
    await page.evaluate(() => {
      const btn = document.querySelector('#markCompleteBtn') as HTMLButtonElement;
      if (btn) btn.click();
    });
    await page.waitForTimeout(2500);

    // === CRITICAL: Generate Report ===
    console.log('\n[CRITICAL] Checking state before Generate Report');

    // Check if lastResponse exists
    const hasLastResponse = await page.evaluate(() => {
      return (window as any).state && (window as any).state.lastResponse !== undefined;
    });
    console.log(`[State] lastResponse exists: ${hasLastResponse}`);

    // Check Generate button
    console.log('[CRITICAL] Clicking Generate Report');
    const generateBtn = page.locator('[data-testid="generate-report"]');
    if (await generateBtn.isVisible({ timeout: 3000 }).catch(() => false)) {
      await generateBtn.click({ delay: 1000, force: true });
      console.log('[✓] Generate Report clicked');

      // Wait a moment and check if modal is now visible
      await page.waitForTimeout(2000);
      const modalStyle = await page.evaluate(() => {
        const modal = document.getElementById('reportModal');
        return modal ? window.getComputedStyle(modal).display : 'NOT_FOUND';
      });
      console.log(`[Modal] Display style after click: ${modalStyle}`);
    } else {
      console.log('[✗] Generate Report button not visible');
    }

    // === VERIFICATION: Wait for actual report content ===
    console.log('\n[Verify] Waiting for report modal and content...');

    // Wait for modal to be visible
    const reportModal = page.locator('[data-testid="report-modal"]');
    await reportModal.waitFor({ state: 'visible', timeout: 10000 });
    console.log('[✓] Report modal visible');

    // Wait for actual medical content (не placeholder)
    console.log('[Verify] Waiting for medical terms to appear...');
    const success = await page.waitForFunction(() => {
      const content = document.querySelector('#reportContent')?.textContent || '';
      const hasReport = content.length > 100;  // Actual content
      const noPlaceholder = !content.includes('Report will appear here');  // No placeholder
      const hasMedicalTerms = content.includes('КТ-Протокол') || content.includes('Дата:');
      return hasReport && noPlaceholder && hasMedicalTerms;
    }, { timeout: 10000 }).catch(() => false);

    if (!success) {
      console.log('[Verify] Content check via waitForFunction failed, checking manually...');
      const content = await page.locator('#reportContent').textContent();
      console.log(`[Content] Length: ${content?.length || 0}`);
      console.log(`[Content] Preview: "${content?.substring(0, 150)}"`);
      console.log(`[Content] Has КТ-Протокол: ${content?.includes('КТ-Протокол')}`);
      console.log(`[Content] No placeholder: ${!content?.includes('Report will appear here')}`);
    }

    // Take final screenshot
    console.log('\n[Screenshot] Capturing final state');
    const screenshot = await page.screenshot({ path: path.join(VERIFY_DIR, 'final_state.png') });
    console.log(`[✓] Screenshot saved (${screenshot.length} bytes)`);

    // Extract report content
    const reportContent = await page.locator('#reportContent').textContent();
    console.log(`\n[Report Content] Length: ${reportContent?.length || 0} chars`);
    console.log(`[Report Content] Preview:\n${reportContent?.substring(0, 300)}\n`);

    // Verification result
    const hasPlaceholder = reportContent?.includes('Report will appear here') || false;
    const hasMedicalText = reportContent?.includes('КТ-Протокол') || reportContent?.includes('Дата:') || false;
    const contentLengthOK = (reportContent?.length || 0) > 100;

    const result = {
      timestamp: new Date().toISOString(),
      test_name: 'A001_PATCH_VERIFICATION',
      status: !hasPlaceholder && hasMedicalText && contentLengthOK ? 'PASS' : 'FAIL',
      checks: {
        placeholder_absent: !hasPlaceholder,
        medical_content_present: hasMedicalText,
        content_length_sufficient: contentLengthOK,
      },
      content_preview: reportContent?.substring(0, 500) || '',
      evidence: {
        screenshot: path.join(VERIFY_DIR, 'final_state.png'),
      },
    };

    fs.writeFileSync(
      path.join(VERIFY_DIR, 'verification_result.json'),
      JSON.stringify(result, null, 2),
      'utf-8'
    );

    console.log(`\n===== VERIFICATION RESULT =====`);
    console.log(`Status: ${result.status}`);
    console.log(`Placeholder absent: ${result.checks.placeholder_absent}`);
    console.log(`Medical content present: ${result.checks.medical_content_present}`);
    console.log(`Content length OK: ${result.checks.content_length_sufficient}`);
    console.log(`================================\n`);

  } catch (error: any) {
    console.error(`\n✗ Verification failed: ${error.message}`);
    throw error;
  }
});
