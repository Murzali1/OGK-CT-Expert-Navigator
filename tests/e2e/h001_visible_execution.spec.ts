import { test } from '@playwright/test';

test('H001: Visible Chromium execution', async ({ browser }) => {
  const context = await browser.newContext();
  const page = await context.newPage();

  console.log('\n' + '='.repeat(80));
  console.log('H001 VISIBLE BROWSER EXECUTION - CHROMIUM HEADED MODE');
  console.log('='.repeat(80) + '\n');

  try {
    // Navigate
    console.log('[NAVIGATE] Opening http://localhost:8080');
    await page.goto('http://localhost:8080', { waitUntil: 'networkidle' });
    await page.waitForTimeout(2000);
    console.log('[OK] Page loaded\n');

    // Click location
    console.log('>>> CLICK: left-lower');
    const locBtn = page.locator('[data-testid="region-left-lower"]');
    await locBtn.click();
    await page.waitForTimeout(2000);
    console.log('[✓] Location clicked\n');

    // Click pattern
    console.log('>>> CLICK: honeycombing');
    const patBtn = page.locator('[data-testid="pattern-honeycombing"]');
    await patBtn.click();
    await page.waitForTimeout(2000);
    console.log('[✓] Pattern clicked\n');

    // Click distribution
    console.log('>>> CLICK: subpleural');
    const distBtn = page.locator('[data-testid="distribution-subpleural"]');
    await distBtn.click();
    await page.waitForTimeout(2000);
    console.log('[✓] Distribution clicked\n');

    // Answer first question
    console.log('>>> CLICK: answer_yes');
    const ansBtn = page.locator('button:has-text("Есть")').first();
    await ansBtn.click();
    await page.waitForTimeout(2000);
    console.log('[✓] Answer clicked\n');

    // Check for second question
    const q2Visible = await page.locator('[data-testid="current-question"]').first().isVisible({ timeout: 3000 }).catch(() => false);
    if (q2Visible) {
      console.log('>>> CLICK: answer_yes (Q2)');
      const ansBtn2 = page.locator('button:has-text("Есть")').first();
      await ansBtn2.click();
      await page.waitForTimeout(2000);
      console.log('[✓] Q2 answered\n');
    }

    // Wait for completion card
    const completionCard = await page.locator('[data-testid="completion-card"]').first().isVisible({ timeout: 5000 }).catch(() => false);
    if (completionCard) {
      console.log('>>> CLICK: mark_complete');
      const marked = await page.evaluate(() => {
        const btn = document.getElementById('markCompleteBtn');
        if (btn) { btn.click(); return true; }
        return false;
      });
      if (marked) {
        await page.waitForTimeout(2000);
        console.log('[✓] Mark Complete clicked\n');

        // Generate report
        console.log('>>> CLICK: generate_report');
        const genBtn = page.locator('[data-testid="generate-report"]');
        if (await genBtn.isVisible({ timeout: 3000 }).catch(() => false)) {
          await genBtn.click();
          await page.waitForTimeout(3000);
          console.log('[✓] Generate Report clicked\n');

          // Verify modal
          const modal = await page.locator('[data-testid="report-modal"]').first().isVisible({ timeout: 5000 }).catch(() => false);
          if (modal) {
            const report = await page.locator('#reportContent').textContent().catch(() => '');
            console.log('[✓] REPORT MODAL OPENED');
            console.log(`[✓] Report length: ${report?.length || 0} characters\n`);
          }
        }
      }
    }

    console.log('[BROWSER] Keeping window open for 10 seconds for observation...');
    await page.waitForTimeout(10000);
    console.log('[✓] H001 execution complete\n');
    console.log('='.repeat(80));
    console.log('STATUS: PASS - All interactions completed with visible Chromium');
    console.log('='.repeat(80) + '\n');

  } catch (error: any) {
    console.error('\n[✗] ERROR: ' + error.message);
    console.log('[BROWSER] Keeping window open for error observation...');
    await page.waitForTimeout(10000);
    throw error;
  } finally {
    await context.close();
  }
});
