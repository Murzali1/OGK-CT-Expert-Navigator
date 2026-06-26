/**
 * HONEYCOMBING CLINICAL FIXES - 5-Case Validation
 * Tests H004, H005, H007, H008, H009
 */

import { test } from '@playwright/test';

const BASE_URL = 'http://localhost:8080';

const CASES = [
  {
    id: 'H004',
    name: 'Unilateral focal honeycombing',
    location: 'right-lower',
    distribution: 'central',
    expectedBlock: 'UIP',
    expectedDiagnosis: 'localized fibrotic scar',
  },
  {
    id: 'H005',
    name: 'Upper lobe predominant honeycombing',
    location: 'right-upper',
    distribution: 'subpleural',
    expectedBlock: 'UIP',
    expectedDiagnosis: 'upper-lobe atypical',
  },
  {
    id: 'H007',
    name: 'Honeycombing + air trapping',
    location: 'right-lower',
    distribution: 'centrilobular',
    expectedFeature: 'fibrotic HP',
    expectedDiagnosis: 'HP',
  },
  {
    id: 'H008',
    name: 'Honeycombing + mosaic attenuation',
    location: 'left-lower',
    distribution: 'diffuse',
    expectedFeature: 'fibrotic HP',
    expectedDiagnosis: 'HP',
  },
  {
    id: 'H009',
    name: 'Multi-track honeycombing + ground glass',
    location: 'left-lower',
    distribution: 'peribronchovascular',
    expectedFeature: 'independence',
    expectedDiagnosis: 'independent processes',
  },
];

test.describe('HONEYCOMBING CLINICAL FIXES', () => {
  CASES.forEach((testCase) => {
    test(`${testCase.id}: ${testCase.name}`, { timeout: 600000 }, async ({ browser }) => {
      console.log(`\n${'='.repeat(80)}`);
      console.log(`[FIX VALIDATION] ${testCase.id}: ${testCase.name}`);
      console.log(`Expected: ${testCase.expectedBlock || testCase.expectedFeature}`);
      console.log('='.repeat(80) + '\n');

      const context = await browser.newContext();
      const page = await context.newPage();

      try {
        await page.goto(BASE_URL, { waitUntil: 'networkidle' });
        await page.waitForTimeout(2000);

        // Click location
        await page.locator(`[data-testid="region-${testCase.location}"]`).click();
        await page.waitForTimeout(1000);

        // Click pattern
        await page.locator(`[data-testid="pattern-honeycombing"]`).click();
        await page.waitForTimeout(1000);

        // Click distribution
        await page.locator(`[data-testid="distribution-${testCase.distribution}"]`).click();
        await page.waitForTimeout(2000);

        // Answer 4 questions
        for (let i = 0; i < 4; i++) {
          const btn = page.locator('button:has-text("Есть")').first();
          if (await btn.isVisible({ timeout: 1000 }).catch(() => false)) {
            await btn.click();
            await page.waitForTimeout(1000);
          }
        }

        // Mark complete
        await page.evaluate(() => {
          const btn = document.getElementById('markCompleteBtn');
          if (btn) btn.click();
        });
        await page.waitForTimeout(1500);

        // Generate report
        await page.locator('[data-testid="generate-report"]').click();
        await page.waitForTimeout(2000);

        // Extract report
        const reportText = await page.locator('#reportContent').textContent();

        console.log('[REPORT EXTRACTED]');
        console.log(reportText?.substring(0, 1200) || '');
        console.log('\n[CLINICAL VALIDATION]');

        // Check for fix expectations
        if (testCase.expectedBlock === 'UIP') {
          const hasUIP = reportText?.includes('вероятный UIP') || reportText?.includes('типичный UIP');
          console.log(`UIP blocked: ${!hasUIP ? '✅' : '❌'}`);
          if (hasUIP) console.log('  WARNING: UIP diagnosis still appears');
        }

        if (testCase.expectedFeature === 'fibrotic HP') {
          const hasHP = reportText?.includes('гиперчувствительный пневмонит') || reportText?.includes('фиброзный');
          console.log(`HP in differential: ${hasHP ? '✅' : '❌'}`);
        }

        if (testCase.expectedFeature === 'independence') {
          const hasIndependence = reportText?.includes('независимо') || reportText?.includes('различные процессы');
          console.log(`Multi-track statement: ${hasIndependence ? '✅' : '❌'}`);
        }

        console.log(`\n[${testCase.id}] COMPLETE\n`);

      } catch (error: any) {
        console.error(`[✗] ${testCase.id} ERROR: ${error.message}\n`);
        throw error;
      } finally {
        await context.close();
      }
    });
  });
});
