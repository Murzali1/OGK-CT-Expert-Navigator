import { test, expect } from '@playwright/test';

test('MULTITRACK: Real Test - Visual Verification', async ({ page }) => {
  console.log('\n═══════════════════════════════════════════════════════════════');
  console.log('MULTITRACK WORKFLOW - REAL TEST');
  console.log('═══════════════════════════════════════════════════════════════\n');

  // Navigate
  console.log('1️⃣ NAVIGATE TO APP');
  await page.goto('http://localhost:8080', { waitUntil: 'networkidle' });
  await page.waitForLoadState('domcontentloaded');
  await page.waitForTimeout(2000);
  console.log('✅ App loaded\n');

  // Finding 1: Ground Glass
  console.log('2️⃣ FINDING 1: GROUND GLASS - RIGHT UPPER');

  await page.locator('[data-testid="region-right-upper"]').click();
  await page.waitForTimeout(1500);

  await page.locator('[data-testid="pattern-ground-glass"]').click();
  await page.waitForTimeout(1500);

  const distBtns = await page.locator('.distribution-option-btn').all();
  if (distBtns.length > 0) {
    await distBtns[0].click();
    await page.waitForTimeout(1500);
  }

  console.log('✅ Location + Pattern + Distribution selected\n');

  // Answer Q1-Q6
  console.log('3️⃣ ANSWER Q1-Q6');
  for (let i = 0; i < 10; i++) {
    const analysisComplete = await page.locator('#analysisCompleteSection').isVisible().catch(() => false);
    if (analysisComplete) {
      console.log(`✅ Analysis complete detected after Q${i}\n`);
      break;
    }

    const answerBtns = await page.locator('[data-testid*="answer-"]').all();
    if (answerBtns.length > 0) {
      console.log(`  Q${i+1}: Clicking answer...`);
      try {
        await answerBtns[0].click({ timeout: 5000 });
        await page.waitForTimeout(1500);
      } catch (e) {
        console.log(`  Q${i+1}: Button not clickable, checking if analysis complete...`);
        break;
      }
    }
  }

  // Click "Add Another Finding"
  console.log('4️⃣ ADD ANOTHER FINDING');
  await page.evaluate(() => window.scrollTo(0, document.body.scrollHeight));
  await page.waitForTimeout(1000);

  const addAnotherBtn = page.locator('button:has-text("Add Another")').first();
  const btnVisible = await addAnotherBtn.isVisible({ timeout: 5000 }).catch(() => false);

  if (!btnVisible) {
    throw new Error('❌ "Add Another Finding" button NOT VISIBLE');
  }

  await addAnotherBtn.click({ timeout: 10000 });
  console.log('✅ "Add Another Finding" clicked\n');
  await page.waitForTimeout(2000);

  // Finding 2: Honeycombing
  console.log('5️⃣ FINDING 2: HONEYCOMBING - LEFT LOWER');

  const leftLowerBtn = await page.locator('[data-testid="region-left-lower"]').isVisible({ timeout: 5000 }).catch(() => false);
  if (!leftLowerBtn) {
    throw new Error('❌ Location buttons not visible after Add Another Finding');
  }

  await page.locator('[data-testid="region-left-lower"]').click();
  await page.waitForTimeout(1500);

  await page.locator('[data-testid="pattern-honeycombing"]').click();
  await page.waitForTimeout(1500);

  const distBtns2 = await page.locator('.distribution-option-btn').all();
  if (distBtns2.length > 0) {
    await distBtns2[0].click();
    await page.waitForTimeout(2000);
  }

  console.log('✅ Location + Pattern + Distribution selected for Finding 2\n');

  // Check if questions appear for Finding 2
  console.log('6️⃣ CHECK FIRST QUESTION FOR FINDING 2');
  const questionText = await page.locator('[data-testid="current-question"]').textContent({ timeout: 15000 }).catch(() => null);

  if (!questionText || questionText.includes('Unable')) {
    throw new Error('❌ No question appeared for Finding 2 (or got completion instead)');
  }

  console.log(`✅ QUESTION APPEARED: "${questionText.substring(0, 60)}..."\n`);

  // Take final screenshot
  await page.screenshot({ path: '/tmp/multitrack-success.png' });

  console.log('═══════════════════════════════════════════════════════════════');
  console.log('🎉 MULTITRACK WORKFLOW SUCCESSFULLY WORKS! 🎉');
  console.log('═══════════════════════════════════════════════════════════════\n');
});
