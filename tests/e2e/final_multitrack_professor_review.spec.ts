import { test } from '@playwright/test';

test('Final multitrack clinical report - Professor clinical review', async ({ browser }) => {
  const context = await browser.newContext();
  const page = await context.newPage();

  try {
    console.log('\n' + '='.repeat(120));
    console.log('FINAL MULTITRACK TEST FOR PROFESSOR CLINICAL REVIEW');
    console.log('='.repeat(120) + '\n');

    // Navigate
    await page.goto('http://localhost:8080', { waitUntil: 'networkidle' });
    await page.waitForTimeout(1000);

    // TRACK 1: Bilateral lower honeycombing (UIP pattern)
    console.log('[TRACK 1] Creating: bilateral lower subpleural honeycombing + traction + reticulation + arch_distortion');
    await page.locator('[data-testid="region-right-lower"]').click();
    await page.waitForTimeout(600);
    await page.locator('[data-testid="pattern-honeycombing"]').click();
    await page.waitForTimeout(600);
    await page.locator('[data-testid="distribution-subpleural"]').click();
    await page.waitForTimeout(600);

    // Answer questions for Track 1
    for (let i = 0; i < 3; i++) {
      let btn = await page.locator('button:has-text("Есть")').first();
      if (await btn.isVisible({ timeout: 2000 }).catch(() => false)) {
        await btn.click();
        await page.waitForTimeout(600);
      }
    }
    console.log('[TRACK 1] ✓ Complete\n');

    // Add another finding
    const addBtn = await page.locator('button:contains("Add"), button:contains("+ Add")').first();
    if (await addBtn.isVisible({ timeout: 2000 }).catch(() => false)) {
      console.log('[WORKFLOW] Adding Track 2...');
      await addBtn.click();
      await page.waitForTimeout(2000);
    }

    // TRACK 2: Left upper ground glass (air space disease pattern)
    console.log('[TRACK 2] Creating: left upper peribronchovascular ground_glass + consolidation + air_bronchogram');
    const leftUpper = await page.locator('[data-testid="region-left-upper"]');
    if (await leftUpper.isVisible({ timeout: 2000 }).catch(() => false)) {
      await leftUpper.click();
      await page.waitForTimeout(600);
    }

    const ggPattern = await page.locator('[data-testid="pattern-ground_glass"]');
    if (await ggPattern.isVisible({ timeout: 2000 }).catch(() => false)) {
      await ggPattern.click();
      await page.waitForTimeout(600);
    }

    const pbDist = await page.locator('[data-testid="distribution-peribronchovascular"]');
    if (await pbDist.isVisible({ timeout: 2000 }).catch(() => false)) {
      await pbDist.click();
      await page.waitForTimeout(600);
    }

    // Answer questions for Track 2 (at least one)
    let btn = await page.locator('button:has-text("Есть")').first();
    if (await btn.isVisible({ timeout: 2000 }).catch(() => false)) {
      await btn.click();
      await page.waitForTimeout(600);
    }

    console.log('[TRACK 2] ✓ Complete\n');

    // Generate report
    console.log('[REPORT] Generating final clinical report...');
    await page.waitForTimeout(1500);
    const genBtn = await page.locator('[data-testid="generate-report"]');
    if (await genBtn.isVisible({ timeout: 3000 }).catch(() => false)) {
      await genBtn.scrollIntoViewIfNeeded();
      await page.waitForTimeout(500);
      await genBtn.click({ force: true });
      await page.waitForTimeout(4000);

      const modal = await page.locator('[data-testid="report-modal"]').first();
      if (await modal.isVisible({ timeout: 5000 }).catch(() => false)) {
        const reportText = await page.locator('#reportContent').textContent().catch(() => '');

        console.log('\n' + '='.repeat(120));
        console.log('FINAL CLINICAL REPORT FOR PROFESSOR REVIEW');
        console.log('='.repeat(120) + '\n');
        console.log(reportText);
        console.log('\n' + '='.repeat(120));

        // Save report for analysis
        await page.screenshot({ path: '/tmp/final_report_screenshot.png' });
      }
    }

    await context.close();
  } catch (error) {
    console.error('[ERROR]', error);
    throw error;
  }
});
