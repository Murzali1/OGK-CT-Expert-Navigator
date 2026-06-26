import { test } from '@playwright/test';
import * as fs from 'fs';

const BASE_URL = 'http://localhost:8080';
const CASES = [
  { id: 'H004', location: 'right-lower', pattern: 'honeycombing', distribution: 'central', check: 'h004' },
  { id: 'H005', location: 'right-upper', pattern: 'honeycombing', distribution: 'subpleural', check: 'h005' },
  { id: 'H007', location: 'right-lower', pattern: 'honeycombing', distribution: 'centrilobular', check: 'h007' },
  { id: 'H008', location: 'left-lower', pattern: 'honeycombing', distribution: 'diffuse', check: 'h008' },
  { id: 'H009', location: 'left-lower', pattern: 'honeycombing', distribution: 'peribronchovascular', check: 'h009' },
  { id: 'H010', location: 'right-lower', pattern: 'honeycombing', distribution: 'diffuse', check: 'h010' },
];

test.describe('VERIFY CLINICAL FIXES - Full Report Extraction', () => {
  CASES.forEach((tc) => {
    test(`${tc.id}`, { timeout: 300000 }, async ({ browser }) => {
      const context = await browser.newContext();
      const page = await context.newPage();

      try {
        await page.goto(BASE_URL, { waitUntil: 'networkidle' });
        await page.waitForTimeout(1000);

        // Execute workflow
        await page.locator(`[data-testid="region-${tc.location}"]`).click();
        await page.waitForTimeout(1000);
        await page.locator(`[data-testid="pattern-${tc.pattern}"]`).click();
        await page.waitForTimeout(1000);
        await page.locator(`[data-testid="distribution-${tc.distribution}"]`).click();
        await page.waitForTimeout(1500);

        // Answer 4 questions
        for (let i = 0; i < 4; i++) {
          const btn = page.locator('button:has-text("Есть")').first();
          if (await btn.isVisible({ timeout: 1000 }).catch(() => false)) {
            await btn.click();
            await page.waitForTimeout(800);
          }
        }

        // Mark complete & generate report
        await page.evaluate(() => {
          const btn = document.getElementById('markCompleteBtn');
          if (btn) btn.click();
        });
        await page.waitForTimeout(1200);

        await page.locator('[data-testid="generate-report"]').click();
        await page.waitForTimeout(1500);

        // Extract full report
        const reportEl = page.locator('#reportContent');
        const fullReport = await reportEl.textContent();

        console.log(`\n${'='.repeat(80)}`);
        console.log(`CASE: ${tc.id}`);
        console.log('='.repeat(80));
        console.log(fullReport || 'NO REPORT');
        console.log('='.repeat(80) + '\n');

      } catch (error) {
        console.error(`[${tc.id}] ERROR: ${(error as any).message}`);
        throw error;
      } finally {
        await context.close();
      }
    });
  });
});
