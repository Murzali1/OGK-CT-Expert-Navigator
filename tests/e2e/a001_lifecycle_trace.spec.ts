/**
 * A001 Lifecycle Trace - Capture state.lastResponse lifecycle
 */

import { test } from '@playwright/test';
import * as fs from 'fs';
import * as path from 'path';

const BASE_URL = 'http://localhost:8080';
const TRACE_DIR = path.join(process.cwd(), 'clinical_qa', 'lifecycle_trace');

test('A001 Lifecycle Trace', { timeout: 300000 }, async ({ page }) => {
  if (!fs.existsSync(TRACE_DIR)) {
    fs.mkdirSync(TRACE_DIR, { recursive: true });
  }

  const consoleLogs: any[] = [];
  const lifecycle: string[] = [];

  // Capture ALL console messages
  page.on('console', msg => {
    const entry = `[${msg.type().toUpperCase()}] ${msg.text()}`;
    consoleLogs.push(entry);

    // Track LIFECYCLE specifically
    if (msg.text().includes('[LIFECYCLE]')) {
      lifecycle.push(msg.text());
      console.log(msg.text()); // Also print to stdout
    }
  });

  page.on('pageerror', error => {
    const entry = `[PAGE ERROR] ${error.message}`;
    consoleLogs.push(entry);
    console.log(entry);
  });

  try {
    console.log('\n======== A001 LIFECYCLE TRACE ========\n');

    console.log('[Navigate] Opening browser');
    await page.goto(BASE_URL, { waitUntil: 'networkidle' });
    await page.waitForTimeout(2000);

    console.log('[Step] Clicking location: left-upper');
    await page.locator('[data-testid="region-left-upper"]').click({ delay: 1000 });
    await page.waitForTimeout(1500);

    console.log('[Step] Clicking pattern: ground-glass');
    await page.locator('[data-testid="pattern-ground-glass"]').click({ delay: 1000 });
    await page.waitForTimeout(1500);

    console.log('[Step] Clicking distribution: central');
    await page.locator('[data-testid="distribution-central"]').click({ delay: 1000 });
    await page.waitForTimeout(2000);

    console.log('[Step] Answering Q1: Есть');
    const q1 = await page.locator('[data-testid="current-question"]').first();
    await q1.waitFor({ state: 'visible', timeout: 10000 });
    await page.waitForTimeout(500); // Let logs flush
    lifecycle.push('=== AFTER Q1 QUESTION APPEARED ===');
    await page.locator('button:has-text("Есть")').first().click({ delay: 1000 });
    await page.waitForTimeout(2000);

    console.log('[Step] Answering Q2: Нет');
    const q2 = await page.locator('[data-testid="current-question"]').first();
    await q2.waitFor({ state: 'visible', timeout: 10000 });
    await page.waitForTimeout(500); // Let logs flush
    lifecycle.push('=== AFTER Q2 QUESTION APPEARED ===');
    await page.locator('button:has-text("Нет")').first().click({ delay: 1000 });
    await page.waitForTimeout(2000);

    console.log('[Step] Completion card appeared');
    const completion = await page.locator('[data-testid="completion-card"]').first();
    await completion.waitFor({ state: 'visible', timeout: 5000 });
    await page.waitForTimeout(500);
    lifecycle.push('=== COMPLETION CARD VISIBLE ===');

    console.log('[Step] Clicking Mark Complete');
    await page.evaluate(() => {
      const btn = document.querySelector('#markCompleteBtn') as HTMLButtonElement;
      if (btn) btn.click();
    });
    await page.waitForTimeout(2500);
    lifecycle.push('=== AFTER MARK COMPLETE ===');

    console.log('[Step] About to click Generate Report');
    lifecycle.push('=== BEFORE GENERATE REPORT CLICK ===');

    // Check button properties
    const buttonProps = await page.evaluate(() => {
      const btn = document.getElementById('generateReportBtn');
      return {
        exists: !!btn,
        id: btn?.id,
        class: btn?.className,
        disabled: btn?.disabled,
        display: btn ? window.getComputedStyle(btn).display : 'N/A',
        innerHTML: btn?.innerHTML?.substring(0, 50),
      };
    });
    console.log('[Button Check]', buttonProps);

    const generateBtn = page.locator('[data-testid="generate-report"]');
    const isVisible = await generateBtn.isVisible({ timeout: 3000 }).catch(() => false);
    console.log('[Button Visible]', isVisible);

    if (isVisible) {
      console.log('[Click] Calling JS click...');
      await page.evaluate(() => {
        const btn = document.getElementById('generateReportBtn');
        if (btn) {
          console.log('[JS] About to click generateReportBtn');
          btn.click();
          console.log('[JS] Click executed');
        }
      });
      lifecycle.push('=== AFTER GENERATE REPORT CLICK ===');
      console.log('[Step] Generate Report JS click executed');
      await page.waitForTimeout(2000);
    } else {
      console.log('[Error] Button not visible!');
    }

    await page.waitForTimeout(2000);

    // Save trace
    const trace = {
      lifecycle_events: lifecycle,
      console_logs: consoleLogs,
      total_logs: consoleLogs.length,
      total_lifecycle_events: lifecycle.length,
    };

    fs.writeFileSync(
      path.join(TRACE_DIR, 'lifecycle_trace.json'),
      JSON.stringify(trace, null, 2),
      'utf-8'
    );

    console.log('\n========== LIFECYCLE TIMELINE ==========');
    lifecycle.forEach((event, i) => {
      console.log(`${i + 1}. ${event}`);
    });

    // Find where lastResponse becomes undefined
    const lastResponseEvents = lifecycle.filter(e => e.includes('lastResponse'));
    console.log('\n========== STATE.LASTRESPONSE TIMELINE ==========');
    lastResponseEvents.forEach((event, i) => {
      console.log(`${i + 1}. ${event}`);
    });

    if (lastResponseEvents.length === 0) {
      console.log('\n✗ NO LASTRESPONSE LIFECYCLE EVENTS FOUND');
      console.log('This means displayResults() or state.lastResponse assignment was never executed');
    }

  } catch (error: any) {
    console.error(`\n✗ Test failed: ${error.message}`);
  }
});
