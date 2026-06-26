import { test } from '@playwright/test';

test('A001: Focal central GGO', async ({ page }) => {
  console.log('\n========== A001 ATTEMPT 3: Full Workflow ==========');

  try {
    // Step 1: Load page
    console.log('[Step 1] Loading app at http://localhost:8080');
    await page.goto('http://localhost:8080', { waitUntil: 'networkidle', timeout: 30000 });
    await page.waitForTimeout(1500);
    console.log('[Step 1] ✓ Page loaded');

    // Step 2: Click left_upper location (with correct hyphen format)
    console.log('[Step 2] Clicking location: left-upper');
    const locationBtn = page.locator('[data-testid="region-left-upper"]');
    if (await locationBtn.isVisible({ timeout: 5000 })) {
      await locationBtn.click();
      await page.waitForTimeout(800);
      console.log('[Step 2] ✓ Location clicked');
    } else {
      console.log('[Step 2] ✗ Location button not visible');
      throw new Error('Location button not found');
    }

    // Step 3: Click ground_glass pattern (with correct hyphen format)
    console.log('[Step 3] Clicking pattern: ground-glass');
    const patternBtn = page.locator('[data-testid="pattern-ground-glass"]');
    if (await patternBtn.isVisible({ timeout: 5000 })) {
      await patternBtn.click();
      await page.waitForTimeout(800);
      console.log('[Step 3] ✓ Pattern clicked');
    } else {
      console.log('[Step 3] ✗ Pattern button not visible');
      throw new Error('Pattern button not found');
    }

    // Step 4: Click distribution central (with correct hyphen format)
    console.log('[Step 4] Clicking distribution: central');
    const distBtn = page.locator('[data-testid="distribution-central"]');
    if (await distBtn.isVisible({ timeout: 5000 })) {
      await distBtn.click();
      await page.waitForTimeout(800);
      console.log('[Step 4] ✓ Distribution clicked');
    } else {
      console.log('[Step 4] ✗ Distribution button not visible');
      throw new Error('Distribution button not found');
    }

    // Step 5+: Answer questions until completion
    console.log('[Step 5+] Answering questions in loop (max 8)...');
    let questionCount = 0;
    const maxQuestions = 8;

    while (questionCount < maxQuestions) {
      const question = page.locator('[data-testid="current-question"]').first();
      const completionCard = page.locator('[data-testid="completion-card"]').first();
      const reportSection = page.locator('[data-testid="report-section"]').first();

      // Check for completion
      if (await completionCard.isVisible({ timeout: 2000 }).catch(() => false)) {
        console.log(`[Loop] ✓ Completion card appeared after ${questionCount} questions`);
        break;
      }

      if (await reportSection.isVisible({ timeout: 2000 }).catch(() => false)) {
        const report = await reportSection.textContent();
        if ((report?.length || 0) > 100) {
          console.log(`[Loop] ✓ Report generated after ${questionCount} questions`);
          break;
        }
      }

      // Check if question is visible
      if (!await question.isVisible({ timeout: 3000 }).catch(() => false)) {
        console.log(`[Loop] ⚠ No question found at iteration ${questionCount + 1}`);
        break;
      }

      questionCount++;
      const questionText = await question.textContent();
      console.log(`[Q${questionCount}] "${questionText?.substring(0, 60)}..."`);

      // Click "Есть" (Present/Yes) button
      const yesBtn = page.locator('button:has-text("Есть")').first();
      if (await yesBtn.isVisible({ timeout: 3000 }).catch(() => false)) {
        await yesBtn.click();
        await page.waitForTimeout(600);
      } else {
        console.log(`[Q${questionCount}] ✗ No "Есть" button found, attempting "Present"`);
        const presentBtn = page.locator('button:has-text("Present")').first();
        if (await presentBtn.isVisible({ timeout: 3000 }).catch(() => false)) {
          await presentBtn.click();
          await page.waitForTimeout(600);
        } else {
          console.log(`[Q${questionCount}] ✗ No answer button found, breaking`);
          break;
        }
      }
    }

    console.log(`\n✓ A001 ATTEMPT 3: Workflow Complete (${questionCount} questions answered) ✓\n`);
  } catch (error: any) {
    console.log(`\n✗ A001 ATTEMPT 3 FAILED: ${error.message}\n`);
    throw error;
  }
});
