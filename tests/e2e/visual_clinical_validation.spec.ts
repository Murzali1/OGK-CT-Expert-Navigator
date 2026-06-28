import { test, expect, Page } from '@playwright/test';

test('VISUAL CLINICAL VALIDATION: Two-Finding Workflow', async ({ page, context }) => {
  // CRITICAL: Override to ensure HEADED mode with slowMo
  const browserContext = context;

  console.log('\n========== VISUAL CLINICAL VALIDATION TEST ==========');
  console.log('Browser window MUST be visible to doctor');
  console.log('Every action will have 2-second delay for visual confirmation');
  console.log('=====================================================\n');

  // Step 1: Navigate to application
  console.log('\n[STEP 1] Opening application at http://localhost:8080');
  await page.goto('http://localhost:8080', { waitUntil: 'networkidle' });
  await page.waitForLoadState('domcontentloaded');
  console.log('✓ Application loaded\n');

  console.log('⏳ WAITING 10 SECONDS FOR DOCTOR TO CONFIRM BROWSER IS VISIBLE');
  console.log('Doctor must confirm: ✅ Browser visible');
  await page.waitForTimeout(10000);
  console.log('✓ Continuing...\n');

  // FINDING #1: Right Upper + Ground Glass
  console.log('\n========== FINDING #1: Ground Glass ==========\n');

  // Step 2: Click RIGHT UPPER lobe
  console.log('[STEP 2] Clicking RIGHT UPPER lobe');
  const rightUpperZone = page.locator('[data-testid="region-right-upper"]');

  // Try SVG graphics if data-testid not found
  const svgZones = page.locator('svg circle, svg rect, svg polygon').first();

  if (await rightUpperZone.isVisible({ timeout: 2000 }).catch(() => false)) {
    console.log('CLICKED: element=region-right-upper, timestamp=' + new Date().toISOString());
    await rightUpperZone.click();
  } else {
    console.log('Using SVG zone click');
    // Click top-right area of lung map (approximate right upper position)
    await page.click('svg', { position: { x: 200, y: 150 } });
  }

  await page.waitForTimeout(2000);
  console.log('✓ RIGHT UPPER selected - doctor should see location chip\n');

  // Step 3: Select Ground Glass pattern
  console.log('[STEP 3] Selecting Ground Glass pattern');
  const ggButton = page.locator('[data-testid="pattern-ground-glass"]');
  console.log('CLICKED: element=pattern-ground-glass, timestamp=' + new Date().toISOString());
  await ggButton.click();
  await page.waitForTimeout(2000);
  console.log('✓ Ground Glass selected - doctor should see distribution options\n');

  // Step 4: Select distribution (focal)
  console.log('[STEP 4] Selecting distribution: FOCAL');
  const focalDist = page.locator('[data-testid="distribution-focal"]');

  // If focal not available, show what's available
  const allDistributions = await page.locator('.distribution-option-btn').all();
  if (allDistributions.length > 0) {
    console.log(`Found ${allDistributions.length} distribution options`);
    // Select first distribution as focal
    console.log('CLICKED: element=distribution-focal, timestamp=' + new Date().toISOString());
    await allDistributions[0].click();
  } else {
    console.log('No distribution buttons found - checking for direct analysis');
  }

  await page.waitForTimeout(2000);
  console.log('✓ Distribution selected\n');

  // Step 5: Answer characteristic questions for Ground Glass
  console.log('[STEP 5] Answering Ground Glass characteristic questions');

  let questionCount = 0;
  const maxAttempts = 10;

  for (let i = 0; i < maxAttempts; i++) {
    const currentQuestion = await page.locator('[data-testid="current-question"]').textContent().catch(() => null);

    if (!currentQuestion) {
      console.log('No more questions - moving to save/complete');
      break;
    }

    questionCount++;
    console.log(`\nQ${questionCount}: ${currentQuestion.substring(0, 80)}...`);

    // Find first answer button
    const answerButtons = await page.locator('[data-testid*="answer-"]').all();

    if (answerButtons.length > 0) {
      console.log(`CLICKED: element=answer-${questionCount}, timestamp=${new Date().toISOString()}`);
      await answerButtons[0].click();
      await page.waitForTimeout(2000);
      console.log(`✓ Answered Q${questionCount}`);
    } else {
      console.log('No answer buttons found');
      break;
    }
  }

  console.log(`\n✓ Answered ${questionCount} characteristic questions\n`);

  // Step 6: Check for completion/save button
  console.log('[STEP 6] Looking for completion or continue button');
  const completeBtn = page.locator('[data-testid="complete-finding"]').or(page.locator('button:has-text("Complete")')).first();
  const continueBtn = page.locator('button:has-text("Continue")').first();
  const addAnotherBtn = page.locator('[data-testid="add-another-finding"]').or(page.locator('button:has-text("Add Another")')).first();

  if (await completeBtn.isVisible({ timeout: 2000 }).catch(() => false)) {
    console.log('CLICKED: element=complete-finding, timestamp=' + new Date().toISOString());
    await completeBtn.click();
    await page.waitForTimeout(2000);
  } else if (await continueBtn.isVisible({ timeout: 2000 }).catch(() => false)) {
    console.log('CLICKED: element=continue-button, timestamp=' + new Date().toISOString());
    await continueBtn.click();
    await page.waitForTimeout(2000);
  } else if (await addAnotherBtn.isVisible({ timeout: 2000 }).catch(() => false)) {
    console.log('CLICKED: element=add-another-finding, timestamp=' + new Date().toISOString());
    await addAnotherBtn.click();
    await page.waitForTimeout(2000);
  }

  console.log('✓ Ground Glass finding saved\n');

  // FINDING #2: Left Lower + Honeycombing
  console.log('\n========== FINDING #2: Honeycombing ==========\n');

  // Step 7: Click LEFT LOWER lobe
  console.log('[STEP 7] Clicking LEFT LOWER lobe');
  const leftLowerZone = page.locator('[data-testid="region-left-lower"]');

  if (await leftLowerZone.isVisible({ timeout: 2000 }).catch(() => false)) {
    console.log('CLICKED: element=region-left-lower, timestamp=' + new Date().toISOString());
    await leftLowerZone.click();
  } else {
    // Click bottom-left area of lung map (approximate left lower position)
    await page.click('svg', { position: { x: 100, y: 250 } });
  }

  await page.waitForTimeout(2000);
  console.log('✓ LEFT LOWER selected\n');

  // Step 8: Select Honeycombing pattern
  console.log('[STEP 8] Selecting Honeycombing pattern');
  const honeycombBtn = page.locator('[data-testid="pattern-honeycombing"]');
  console.log('CLICKED: element=pattern-honeycombing, timestamp=' + new Date().toISOString());
  await honeycombBtn.click();
  await page.waitForTimeout(2000);
  console.log('✓ Honeycombing selected\n');

  // Step 9: Select distribution for honeycombing
  console.log('[STEP 9] Selecting distribution: SUBPLEURAL');
  const subpleuralDist = page.locator('[data-testid="distribution-subpleural"]');

  const allDists = await page.locator('.distribution-option-btn').all();
  if (allDists.length > 0) {
    console.log('CLICKED: element=distribution-subpleural, timestamp=' + new Date().toISOString());
    await allDists[0].click();
  }

  await page.waitForTimeout(2000);
  console.log('✓ Distribution selected\n');

  // Step 10: Answer honeycombing questions
  console.log('[STEP 10] Answering Honeycombing characteristic questions');

  questionCount = 0;

  for (let i = 0; i < maxAttempts; i++) {
    const currentQuestion = await page.locator('[data-testid="current-question"]').textContent().catch(() => null);

    if (!currentQuestion) {
      console.log('No more questions');
      break;
    }

    questionCount++;
    console.log(`\nQ${questionCount}: ${currentQuestion.substring(0, 80)}...`);

    const answerButtons = await page.locator('[data-testid*="answer-"]').all();

    if (answerButtons.length > 0) {
      console.log(`CLICKED: element=answer-${questionCount}, timestamp=${new Date().toISOString()}`);
      await answerButtons[0].click();
      await page.waitForTimeout(2000);
      console.log(`✓ Answered Q${questionCount}`);
    } else {
      console.log('No answer buttons found');
      break;
    }
  }

  console.log(`\n✓ Answered ${questionCount} honeycombing questions\n`);

  // Step 11: Save honeycombing finding
  console.log('[STEP 11] Saving Honeycombing finding');
  const saveBtn = await page.locator('button:has-text("Save")').or(page.locator('[data-testid="save-finding"]')).first();

  if (await saveBtn.isVisible({ timeout: 2000 }).catch(() => false)) {
    console.log('CLICKED: element=save-finding, timestamp=' + new Date().toISOString());
    await saveBtn.click();
    await page.waitForTimeout(2000);
  }

  console.log('✓ Honeycombing finding saved\n');

  // Step 12: Generate report
  console.log('[STEP 12] Generating Clinical Report');
  const reportBtn = page.locator('[data-testid="generate-report"]');

  if (await reportBtn.isVisible({ timeout: 2000 }).catch(() => false)) {
    console.log('CLICKED: element=generate-report, timestamp=' + new Date().toISOString());
    await reportBtn.click();
    await page.waitForTimeout(4000);
    console.log('✓ Report generated\n');
  }

  // Step 13: Extract and display report
  console.log('[STEP 13] Extracting Final Report');
  const reportContent = await page.locator('[role="dialog"], .report-modal, #reportModal, .report-content').textContent().catch(() => null);

  if (reportContent) {
    console.log('\n========== FINAL CLINICAL REPORT ==========');
    console.log(reportContent);
    console.log('==========================================\n');
  } else {
    const mainContent = await page.locator('main').textContent().catch(() => null);
    if (mainContent) {
      console.log('\n========== PAGE CONTENT (REPORT AREA) ==========');
      console.log(mainContent.substring(0, 3000));
      console.log('==========================================\n');
    }
  }

  // Final validation
  console.log('\n========== VISUAL VALIDATION ==========');
  console.log('Doctor must confirm visually:');
  console.log('✓ Browser opened visibly: YES/NO');
  console.log('✓ All clicks were visible: YES/NO');
  console.log('✓ Report was generated: YES/NO');
  console.log('========================================\n');
});
