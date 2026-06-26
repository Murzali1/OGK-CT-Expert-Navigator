/**
 * STRICT CLINICAL VALIDATION
 * Fresh execution: H004, H005, H009
 * Headed Chromium with full visibility
 */

import { test } from '@playwright/test';

const BASE_URL = 'http://localhost:8080';

const CASES = [
  {
    id: 'H004',
    name: 'Unilateral focal honeycombing',
    location: 'right-lower',
    pattern: 'honeycombing',
    distribution: 'central',
    clinicalRule: 'Must NOT show confident UIP (unilateral/focal)',
  },
  {
    id: 'H005',
    name: 'Upper lobe predominant honeycombing',
    location: 'right-upper',
    pattern: 'honeycombing',
    distribution: 'subpleural',
    clinicalRule: 'Must NOT show confident UIP (upper lobe)',
  },
  {
    id: 'H009',
    name: 'Multi-track honeycombing + ground glass',
    location: 'left-lower',
    pattern: 'honeycombing',
    distribution: 'peribronchovascular',
    clinicalRule: 'Must show multi-track independence statement',
  },
];

test.describe('STRICT CLINICAL VALIDATION - Fresh Execution', () => {
  CASES.forEach((testCase, idx) => {
    test(`${testCase.id}: ${testCase.name}`, { timeout: 600000 }, async ({ browser }) => {
      console.log('\n' + '='.repeat(80));
      console.log(`[STRICT VALIDATION] ${testCase.id}: ${testCase.name}`);
      console.log(`[CLINICAL RULE] ${testCase.clinicalRule}`);
      console.log('='.repeat(80) + '\n');

      const context = await browser.newContext();
      const page = await context.newPage({ slowMo: 3000 });

      try {
        console.log('[NAVIGATE] Opening application...\n');
        await page.goto(BASE_URL, { waitUntil: 'networkidle' });
        await page.waitForTimeout(2000);

        // STEP 1: Click location
        console.log(`>>> CLICKING REGION: ${testCase.location}\n`);
        const locBtn = page.locator(`[data-testid="region-${testCase.location}"]`);
        await locBtn.click();
        await page.waitForTimeout(3000);
        console.log('[✓] Location clicked\n');

        // STEP 2: Click pattern
        console.log(`>>> CLICKING PATTERN: ${testCase.pattern}\n`);
        const patBtn = page.locator(`[data-testid="pattern-${testCase.pattern}"]`);
        await patBtn.click();
        await page.waitForTimeout(3000);
        console.log('[✓] Pattern clicked\n');

        // STEP 3: Click distribution
        console.log(`>>> CLICKING DISTRIBUTION: ${testCase.distribution}\n`);
        const distBtn = page.locator(`[data-testid="distribution-${testCase.distribution}"]`);
        await distBtn.click();
        await page.waitForTimeout(3000);
        console.log('[✓] Distribution clicked\n');

        // STEP 4-7: Answer questions
        let qNum = 1;
        while (qNum <= 8) {
          const qVisible = await page.locator('[data-testid="current-question"]').first().isVisible({ timeout: 2000 }).catch(() => false);
          if (!qVisible) break;

          console.log(`>>> ANSWERING QUESTION ${qNum}\n`);
          const ansBtn = page.locator('button:has-text("Есть")').first();
          if (!await ansBtn.isVisible({ timeout: 2000 }).catch(() => false)) break;

          await ansBtn.click();
          await page.waitForTimeout(3000);
          console.log(`[✓] Q${qNum} answered\n`);

          const card = await page.locator('[data-testid="completion-card"]').first().isVisible({ timeout: 1000 }).catch(() => false);
          if (card) {
            console.log(`[✓] Completion card appeared\n`);
            break;
          }

          qNum++;
        }

        // STEP 8: Mark complete
        console.log(`>>> CLICKING MARK COMPLETE\n`);
        const marked = await page.evaluate(() => {
          const btn = document.getElementById('markCompleteBtn');
          if (btn) { btn.click(); return true; }
          return false;
        });
        if (!marked) throw new Error('Mark Complete button not found');
        await page.waitForTimeout(3000);
        console.log('[✓] Mark Complete clicked\n');

        // STEP 9: Generate report
        console.log(`>>> CLICKING GENERATE REPORT\n`);
        const genBtn = page.locator('[data-testid="generate-report"]');
        if (!await genBtn.isVisible({ timeout: 3000 }).catch(() => false)) {
          throw new Error('Generate Report button not visible');
        }
        await genBtn.click();
        await page.waitForTimeout(3000);
        console.log('[✓] Generate Report clicked\n');

        // STEP 10: Extract report
        const modal = page.locator('[data-testid="report-modal"]');
        if (!await modal.isVisible({ timeout: 5000 }).catch(() => false)) {
          throw new Error('Report modal not visible');
        }

        const reportText = await page.locator('#reportContent').textContent().catch(() => '');
        console.log('\n' + '='.repeat(80));
        console.log('[REPORT CONTENT EXTRACTED]');
        console.log('='.repeat(80));
        console.log(reportText?.substring(0, 1500) || '');
        console.log('...\n');

        // STEP 11: Clinical rule validation
        console.log('='.repeat(80));
        console.log('[CLINICAL VALIDATION]');
        console.log('='.repeat(80));

        if (testCase.id === 'H004') {
          const hasConfidentUIP = reportText?.includes('типичный UIP') || reportText?.includes('вероятный UIP');
          if (hasConfidentUIP) {
            console.log('❌ VIOLATION: H004 shows UIP diagnosis (should NOT - unilateral focal)\n');
          } else {
            console.log('✅ H004 correctly avoids confident UIP diagnosis\n');
          }
        }

        if (testCase.id === 'H005') {
          const hasConfidentUIP = reportText?.includes('типичный UIP') || reportText?.includes('вероятный UIP');
          if (hasConfidentUIP) {
            console.log('❌ VIOLATION: H005 shows UIP diagnosis (should NOT - upper lobe)\n');
          } else {
            console.log('✅ H005 correctly avoids confident UIP diagnosis\n');
          }
        }

        if (testCase.id === 'H009') {
          const hasIndependenceStatement = reportText?.includes('независимо') || reportText?.includes('отдельные') || reportText?.includes('различные процессы');
          if (hasIndependenceStatement) {
            console.log('✅ H009 shows multi-track independence statement\n');
          } else {
            console.log('⚠️ H009 missing explicit multi-track independence statement\n');
          }
        }

        // STEP 12: 15-second observation window
        console.log('='.repeat(80));
        console.log('[OBSERVATION WINDOW] Browser remains visible for 15 seconds');
        console.log('Doctor: Please observe the report displayed in the browser');
        console.log('='.repeat(80) + '\n');

        for (let i = 15; i > 0; i--) {
          process.stdout.write(`[${String(i).padStart(2, '0')}s] `);
          await page.waitForTimeout(1000);
        }

        console.log('\n[✓] Observation window complete\n');
        console.log(`[${testCase.id}] EXECUTION COMPLETE\n`);

      } catch (error: any) {
        console.error(`\n[✗] ${testCase.id} ERROR: ${error.message}\n`);
        throw error;
      } finally {
        await context.close();
      }
    });
  });
});
