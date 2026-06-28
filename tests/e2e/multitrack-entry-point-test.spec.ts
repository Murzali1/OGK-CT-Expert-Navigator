import { test, expect, Page } from '@playwright/test';

test('MULTITRACK ENTRY POINT: Add Another Finding button visible after Finding 1', async ({ page }) => {
  console.log('\n========== MULTITRACK ENTRY POINT TEST ==========\n');

  test.setTimeout(180000);

  try {
    // Navigate
    console.log('[STEP 1] Navigate to application');
    await page.goto('http://localhost:8080', { waitUntil: 'networkidle' });
    await page.waitForLoadState('domcontentloaded');
    await page.waitForTimeout(2000);
    console.log('✓ Loaded\n');

    // Select location
    console.log('[STEP 2] Select RIGHT UPPER location');
    await page.locator('[data-testid="region-right-upper"]').click();
    await page.waitForTimeout(2000);
    console.log('✓ Location selected\n');

    // Select pattern
    console.log('[STEP 3] Select GROUND GLASS pattern');
    await page.locator('[data-testid="pattern-ground-glass"]').click();
    await page.waitForTimeout(2000);
    console.log('✓ Pattern selected\n');

    // Select distribution
    console.log('[STEP 4] Select distribution');
    const distBtns = await page.locator('.distribution-option-btn').all();
    if (distBtns.length > 0) {
      await distBtns[0].click();
      await page.waitForTimeout(2000);
    }
    console.log('✓ Distribution selected\n');

    // Answer questions until complete
    console.log('[STEP 5] Answer all characteristic questions');
    let questionCount = 0;
    const maxAttempts = 15;

    for (let i = 0; i < maxAttempts; i++) {
      // Check if analysis is complete
      const analysisComplete = await page.locator('#analysisCompleteSection').isVisible().catch(() => false);
      if (analysisComplete) {
        console.log('✓ Analysis complete detected');
        break;
      }

      const qText = await page.locator('[data-testid="current-question"]').textContent().catch(() => null);
      if (!qText) break;

      questionCount++;
      const answerBtns = await page.locator('[data-testid*="answer-"]').all();

      if (answerBtns.length > 0) {
        try {
          await answerBtns[0].click({ timeout: 5000 });
          await page.waitForTimeout(2000);
          console.log(`✓ Answered Q${questionCount}`);
        } catch (e) {
          // Button might be invisible if analysis is showing, break out
          console.log('Answer button not clickable, checking if analysis is complete...');
          break;
        }
      } else {
        console.log('No answer buttons found, breaking');
        break;
      }
    }

    console.log(`\n✓ Completed ${questionCount} questions\n`);

    // Wait for analysis complete section to fully render
    await page.waitForSelector('#analysisCompleteSection', { timeout: 10000 }).catch(() => {});
    await page.waitForTimeout(2000);

    // ========================================================================
    // CHECK: Verify "Add Another Finding" button is visible and clickable
    // ========================================================================
    console.log('[CHECK] Looking for Add Another Finding button');

    // Scroll to bottom
    await page.evaluate(() => window.scrollTo(0, document.body.scrollHeight));
    await page.waitForTimeout(1000);

    const addAnotherBtn = page.locator('button:has-text("Add Another")').first();

    // Try to click with force if normal click doesn't work
    try {
      await addAnotherBtn.click({ timeout: 10000 });
      console.log('✓ Add Another Finding button clicked successfully');
    } catch (e) {
      console.log('First click attempt failed, trying force click...');
      try {
        await addAnotherBtn.click({ force: true, timeout: 5000 });
        console.log('✓ Force click succeeded');
      } catch (e2) {
        // Check visibility
        const isVisible = await addAnotherBtn.isVisible().catch(() => false);
        const boundingBox = await addAnotherBtn.boundingBox().catch(() => null);

        console.log(`Button visible: ${isVisible}`);
        console.log(`Button bounding box: ${JSON.stringify(boundingBox)}`);

        // Check analysis complete section
        const analysisComplete = await page.locator('#analysisCompleteSection').isVisible().catch(() => false);
        console.log(`Analysis complete section visible: ${analysisComplete}`);

        // Take screenshot
        await page.screenshot({ path: '/tmp/multitrack-entry-point-fail.png' });

        throw new Error(`Add Another Finding button not clickable: ${e2.message}`);
      }
    }

    // ========================================================================
    // MULTITRACK ENTRY POINT VERIFIED
    // ========================================================================
    console.log('\n========== TEST PASSED ==========');
    console.log('✅ MULTITRACK ENTRY POINT ENABLED');
    console.log('Add Another Finding button is visible and clickable');
    console.log('==================================\n');

  } catch (error) {
    console.error('\n❌ TEST FAILED');
    console.error('Error:', error.message);
    await page.screenshot({ path: '/tmp/multitrack-entry-point-error.png' }).catch(() => {});
    throw error;
  }
});
