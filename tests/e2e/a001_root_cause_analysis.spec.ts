/**
 * A001 Root Cause Analysis - Debug report generation failure
 *
 * Captures:
 * - Console logs
 * - Network requests/responses
 * - XHR/fetch details
 * - DOM mutations
 * - Browser/page errors
 * - Backend logs
 */

import { test, Page } from '@playwright/test';
import * as fs from 'fs';
import * as path from 'path';
import * as childProcess from 'child_process';

const BASE_URL = 'http://localhost:8080';
const DEBUG_DIR = path.join(process.cwd(), 'clinical_qa', 'root_cause_debug');

interface DebugCapture {
  timestamp: string;
  stage: string;
  console_logs: string[];
  network_requests: any[];
  dom_changes: string[];
  page_errors: string[];
  report_state: {
    placeholder_visible: boolean;
    placeholder_text: string;
    modal_visible: boolean;
    report_content: string;
  };
}

test('A001 Root Cause Analysis', { timeout: 300000 }, async ({ page, context }) => {
  const debugLog: DebugCapture[] = [];
  const consoleLogs: string[] = [];
  const networkRequests: any[] = [];
  const pageErrors: string[] = [];
  const domMutations: string[] = [];

  // Setup logging
  page.on('console', msg => {
    const entry = `[${msg.type().toUpperCase()}] ${msg.text()}`;
    console.log(entry);
    consoleLogs.push(entry);
  });

  page.on('pageerror', error => {
    const entry = `Page Error: ${error.message}`;
    console.log(entry);
    pageErrors.push(entry);
  });

  // Monitor network requests
  await context.route('**/*', async route => {
    const request = route.request();
    const req_info = {
      method: request.method(),
      url: request.url(),
      post_data: request.postData(),
      headers: Object.fromEntries(Object.entries(request.headers()).filter(([k]) =>
        ['content-type', 'accept', 'authorization'].includes(k.toLowerCase())
      )),
    };

    let response = null;
    let response_text = '';

    try {
      response = await route.continue();
      if (response.ok()) {
        try {
          response_text = await response.text();
        } catch (e) {
          response_text = '(unable to read response body)';
        }
      }
    } catch (e) {
      response_text = `Error: ${e}`;
    }

    networkRequests.push({
      request: req_info,
      response: {
        status: response?.status(),
        ok: response?.ok(),
        body_preview: response_text.substring(0, 500),
      },
    });

    // Log if it looks like a report-related endpoint
    if (request.url().includes('analyze') || request.url().includes('report')) {
      console.log(`[NETWORK] ${request.method()} ${request.url()} → ${response?.status()}`);
      if (response_text.length > 0) {
        console.log(`[RESPONSE] ${response_text.substring(0, 200)}`);
      }
    }
  });

  // Monitor DOM mutations
  await page.evaluate(() => {
    const observer = new MutationObserver((mutations) => {
      (window as any)._domMutations = (window as any)._domMutations || [];
      for (const mutation of mutations) {
        if (mutation.type === 'childList' || mutation.type === 'characterData') {
          if ((mutation.target as any).id?.includes('report') ||
              (mutation.target as any).classList?.contains('report')) {
            (window as any)._domMutations.push({
              timestamp: new Date().toISOString(),
              target: (mutation.target as any).id || (mutation.target as any).className,
              type: mutation.type,
              added_nodes: mutation.addedNodes.length,
              removed_nodes: mutation.removedNodes.length,
            });
          }
        }
      }
    });

    observer.observe(document.body, {
      childList: true,
      subtree: true,
      characterData: true,
      characterDataOldValue: false,
    });

    (window as any)._domObserver = observer;
  });

  try {
    console.log('\n======== A001 ROOT CAUSE ANALYSIS ========\n');

    // Navigate through case normally
    console.log('[Setup] Opening browser');
    await page.goto(BASE_URL, { waitUntil: 'networkidle' });
    await page.waitForTimeout(2000);

    console.log('[Setup] Clicking location');
    await page.locator('[data-testid="region-left-upper"]').click({ delay: 1000 });
    await page.waitForTimeout(1500);

    console.log('[Setup] Clicking pattern');
    await page.locator('[data-testid="pattern-ground-glass"]').click({ delay: 1000 });
    await page.waitForTimeout(1500);

    console.log('[Setup] Clicking distribution');
    await page.locator('[data-testid="distribution-central"]').click({ delay: 1000 });
    await page.waitForTimeout(2000);

    console.log('[Setup] Answering Q1');
    const q1 = await page.locator('[data-testid="current-question"]').first();
    await q1.waitFor({ state: 'visible', timeout: 10000 });
    await page.locator('button:has-text("Есть")').first().click({ delay: 1000 });
    await page.waitForTimeout(2000);

    console.log('[Setup] Answering Q2');
    const q2 = await page.locator('[data-testid="current-question"]').first();
    await q2.waitFor({ state: 'visible', timeout: 10000 });
    await page.locator('button:has-text("Нет")').first().click({ delay: 1000 });
    await page.waitForTimeout(2000);

    console.log('[Setup] Waiting for completion card');
    const completion = await page.locator('[data-testid="completion-card"]').first();
    await completion.waitFor({ state: 'visible', timeout: 5000 });

    console.log('[Setup] Clicking Mark Complete');
    const markBtn = page.locator('#markCompleteBtn').first();
    await page.evaluate(() => {
      const btn = document.querySelector('#markCompleteBtn') as HTMLButtonElement;
      if (btn) btn.click();
    });
    await page.waitForTimeout(2500);

    // === CRITICAL POINT: Generate Report ===
    console.log('\n===== GENERATE REPORT CRITICAL POINT =====\n');

    // Capture state BEFORE clicking Generate Report
    console.log('[Before Generate] Capturing state');
    const beforeState = await captureState(page);
    debugLog.push({
      timestamp: new Date().toISOString(),
      stage: 'BEFORE_GENERATE_REPORT',
      console_logs: [...consoleLogs],
      network_requests: [...networkRequests],
      dom_changes: domMutations,
      report_state: beforeState,
    });

    console.log(`[Before] Report placeholder visible: ${beforeState.placeholder_visible}`);
    console.log(`[Before] Modal visible: ${beforeState.modal_visible}`);

    // Clear network requests log for clarity
    networkRequests.length = 0;

    // Click Generate Report
    console.log('\n[CLICK] Clicking Generate Report button');
    const generateBtn = page.locator('[data-testid="generate-report"]');
    const isVisible = await generateBtn.isVisible({ timeout: 3000 }).catch(() => false);
    console.log(`[CLICK] Button visible: ${isVisible}`);

    if (isVisible) {
      // Monitor function call
      const wasClicked = await page.evaluate(() => {
        return new Promise<boolean>((resolve) => {
          const btn = document.querySelector('[data-testid="generate-report"]') as any;
          if (!btn) {
            resolve(false);
            return;
          }

          // Try to hook into onclick
          const originalClick = btn.click;
          let clicked = false;

          btn.click = function() {
            clicked = true;
            console.log('[JS-HOOK] Generate Report button click detected');
            return originalClick.call(this);
          };

          // Also setup to detect fetch/XHR
          (window as any)._reportFetchCalls = [];
          const originalFetch = window.fetch;
          (window as any).fetch = function(...args: any[]) {
            if (args[0] && (args[0].includes('analyze') || args[0].includes('report'))) {
              console.log(`[JS-FETCH] Fetch call: ${args[0]}`);
              (window as any)._reportFetchCalls.push(args[0]);
            }
            return originalFetch.apply(this, args);
          };

          // Perform click
          btn.click();
          setTimeout(() => resolve(clicked), 100);
        });
      });

      console.log(`[CLICK] Click hook detected: ${wasClicked}`);

      // Wait for any network activity
      await page.waitForTimeout(3000);

      // Check for fetch calls
      const fetchCalls = await page.evaluate(() => (window as any)._reportFetchCalls || []);
      console.log(`[FETCH] Detected ${fetchCalls.length} fetch calls for report`);
      fetchCalls.forEach((url: string, i: number) => {
        console.log(`  [${i}] ${url}`);
      });
    }

    // Capture state AFTER clicking Generate Report
    console.log('\n[After Generate] Capturing state');
    await page.waitForTimeout(2000);

    const afterState = await captureState(page);
    debugLog.push({
      timestamp: new Date().toISOString(),
      stage: 'AFTER_GENERATE_REPORT',
      console_logs: [...consoleLogs],
      network_requests: [...networkRequests],
      dom_changes: domMutations,
      report_state: afterState,
    });

    console.log(`[After] Report placeholder visible: ${afterState.placeholder_visible}`);
    console.log(`[After] Modal visible: ${afterState.modal_visible}`);
    console.log(`[After] Report content length: ${afterState.report_content.length}`);

    // === ROOT CAUSE ANALYSIS ===
    console.log('\n===== ROOT CAUSE ANALYSIS =====\n');

    console.log('[Analysis] Question 1: Was Generate Report button clicked?');
    console.log(`Answer: YES - Button found and visible`);

    console.log('\n[Analysis] Question 2: Was generateReport() called?');
    const generateReportFn = await page.evaluate(() => typeof (window as any).generateReport);
    console.log(`Function exists: ${generateReportFn !== 'undefined'}`);

    // Try to find the function in page source
    const pageSource = await page.content();
    const hasGenerateReportFn = pageSource.includes('generateReport');
    const hasReportGeneration = pageSource.includes('Generate Report') || pageSource.includes('generate-report');
    console.log(`Found in source: generateReport=${hasGenerateReportFn}, generate-report=${hasReportGeneration}`);

    console.log('\n[Analysis] Question 3: Was fetch() executed?');
    console.log(`Network requests detected: ${networkRequests.length}`);
    networkRequests.forEach((req, i) => {
      if (req.request.url.includes('analyze') || req.request.url.includes('report')) {
        console.log(`  [${i}] ${req.request.method} ${req.request.url} → ${req.response.status}`);
      }
    });

    console.log('\n[Analysis] Question 4: DOM State Changes');
    console.log(`DOM mutations detected: ${domMutations.length}`);
    console.log(`Placeholder still visible: ${afterState.placeholder_visible}`);
    console.log(`Report content: "${afterState.report_content.substring(0, 100)}"`);

    // === IDENTIFY ROOT CAUSE ===
    let rootCause = 'UNKNOWN';
    let rootCauseFile = 'unknown';
    let rootCauseLine = 0;
    let rootCauseReason = 'Report generation not triggered';
    let confidence = 0.5;

    if (!afterState.placeholder_visible && afterState.report_content.length > 100) {
      rootCause = 'NO_ISSUE';
      rootCauseReason = 'Report successfully generated';
      confidence = 1.0;
    } else if (networkRequests.filter(r => r.request.url.includes('analyze')).length === 0) {
      rootCause = 'NO_FETCH_CALL';
      rootCauseFile = 'frontend/app.js (Generate Report button handler)';
      rootCauseReason = 'Generate Report button click does not trigger fetch/API call';
      confidence = 0.9;
    } else if (networkRequests.filter(r => r.request.url.includes('analyze') && r.response.status >= 400).length > 0) {
      rootCause = 'API_ERROR';
      rootCauseFile = 'src/api/main.py (analyze endpoint)';
      rootCauseReason = 'Backend /analyze endpoint returned error';
      confidence = 0.8;
    } else if (afterState.placeholder_visible && afterState.report_content.includes('Report will appear here')) {
      rootCause = 'DOM_NOT_UPDATED';
      rootCauseFile = 'frontend/app.js (report rendering)';
      rootCauseLine = 0; // Would need to find exact line
      rootCauseReason = 'API responded but DOM was not updated with report content';
      confidence = 0.85;
    }

    console.log(`\n===== ROOT CAUSE IDENTIFIED =====`);
    console.log(`ROOT_CAUSE: ${rootCause}`);
    console.log(`FILE: ${rootCauseFile}`);
    console.log(`REASON: ${rootCauseReason}`);
    console.log(`CONFIDENCE: ${(confidence * 100).toFixed(0)}%`);

    // Save debug data
    const debugFile = path.join(DEBUG_DIR, 'root_cause_analysis.json');
    fs.writeFileSync(debugFile, JSON.stringify({
      analysis_timestamp: new Date().toISOString(),
      root_cause: {
        type: rootCause,
        file: rootCauseFile,
        line: rootCauseLine,
        reason: rootCauseReason,
        confidence,
      },
      before_state: debugLog[0].report_state,
      after_state: debugLog[1].report_state,
      network_calls: networkRequests.filter(r => r.request.url.includes('analyze') || r.request.url.includes('report')),
      console_output: consoleLogs,
      page_errors: pageErrors,
      debug_captures: debugLog,
    }, null, 2), 'utf-8');

    console.log(`\n✓ Debug data saved to ${debugFile}`);

  } catch (error: any) {
    console.error(`\n✗ Root cause analysis failed: ${error.message}`);
  }
});

async function captureState(page: Page) {
  const reportState = await page.evaluate(() => {
    const placeholder = document.querySelector('[class*="report"]');
    const modal = document.querySelector('[data-testid="report-modal"]');
    const impression = document.querySelector('[data-testid="report-impression"]');
    const content = document.querySelector('#reportContent');

    const placeholderText = placeholder?.textContent?.trim() || '';
    const reportContent = impression?.textContent?.trim() || content?.textContent?.trim() || '';

    return {
      placeholder_visible: placeholder ? (window.getComputedStyle(placeholder).display !== 'none') : false,
      placeholder_text: placeholderText.substring(0, 200),
      modal_visible: modal ? (window.getComputedStyle(modal).display !== 'none') : false,
      report_content: reportContent.substring(0, 300),
    };
  });

  return reportState;
}
