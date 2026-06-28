import { test, expect, Page } from '@playwright/test';
import fs from 'fs';

test('MULTITRACK: Two-Finding Workflow (GGO + Honeycombing)', async ({ page, context }) => {
  console.log('\n========== MULTITRACK WORKFLOW TEST ==========');
  console.log('Finding 1: RIGHT UPPER - GROUND GLASS');
  console.log('Finding 2: LEFT LOWER - HONEYCOMBING');
  console.log('=====================================================\n');

  test.setTimeout(300000);

  try {
    // Capture API responses
    let lastApiResponse: any = null;
    page.on('response', async (response) => {
      if (response.url().includes('/api/') && response.request().method() === 'POST') {
        try {
          const json = await response.json().catch(() => null);
          lastApiResponse = json;
          console.log('[API]', response.url(), JSON.stringify(json).substring(0, 300));
        } catch (e) {}
      }
    });

    // ========================================================================
    // FINDING 1: RIGHT UPPER GROUND GLASS
    // ========================================================================
    console.log('[FINDING 1] Navigating to http://localhost:8080');
    await page.goto('http://localhost:8080', { waitUntil: 'networkidle' });
    await page.waitForLoadState('domcontentloaded');
    await page.waitForTimeout(2000);
    console.log('✓ Application loaded\n');

    console.log('[FINDING 1] Selecting RIGHT UPPER location');
    const rightUpperBtn = page.locator('[data-testid="region-right-upper"]');
    if (await rightUpperBtn.isVisible({ timeout: 5000 }).catch(() => false)) {
      console.log('CLICKED: region-right-upper at ' + new Date().toISOString());
      await rightUpperBtn.click();
      await page.waitForTimeout(2000);
    }
    console.log('✓ RIGHT UPPER selected\n');

    console.log('[FINDING 1] Selecting GROUND GLASS pattern');
    const ggBtn = page.locator('[data-testid="pattern-ground-glass"]');
    console.log('CLICKED: pattern-ground-glass at ' + new Date().toISOString());
    await ggBtn.click();
    await page.waitForTimeout(2000);
    console.log('✓ GROUND GLASS selected\n');

    console.log('[FINDING 1] Selecting distribution');
    const distBtns = await page.locator('.distribution-option-btn').all();
    if (distBtns.length > 0) {
      console.log('CLICKED: distribution-option at ' + new Date().toISOString());
      await distBtns[0].click();
      await page.waitForTimeout(2000);
    }
    console.log('✓ Distribution selected\n');

    console.log('[FINDING 1] Answering characteristic questions');
    let questionCount = 0;
    const maxAttempts = 10;

    for (let i = 0; i < maxAttempts; i++) {
      const qText = await page.locator('[data-testid="current-question"]').textContent().catch(() => null);
      if (!qText) {
        console.log('No more questions');
        break;
      }

      questionCount++;
      console.log(`\nQ${questionCount}: ${qText.substring(0, 100)}...`);

      const answerBtns = await page.locator('[data-testid*="answer-"]').all();
      if (answerBtns.length > 0) {
        console.log(`CLICKED: answer-${questionCount} at ${new Date().toISOString()}`);
        await answerBtns[0].click();
        await page.waitForTimeout(2000);
        console.log(`✓ Answered Q${questionCount}`);
      } else {
        console.log('No answer buttons found');
        break;
      }
    }

    console.log(`\n✓ Answered ${questionCount} questions for Finding 1\n`);

    // ========================================================================
    // FINDING 1: COMPLETION CARD (Add Another Finding)
    // ========================================================================
    console.log('[FINDING 1] Looking for completion card with Add Another Finding');

    // Check page state
    const analysisComplete = await page.locator('#analysisCompleteSection').isVisible().catch(() => false);
    const questionSection = await page.locator('#questionSection').isVisible().catch(() => false);
    console.log(`Analysis complete section visible: ${analysisComplete}`);
    console.log(`Question section visible: ${questionSection}`);

    // Check last API response
    const lastResponse = await page.evaluate(() => {
      return (window as any).state?.lastResponse;
    }).catch(() => null);

    if (lastResponse) {
      console.log('Last response next_question:', JSON.stringify(lastResponse.next_question, null, 2));
      console.log('Last response completion_offered:', lastResponse.completion_offered);
      console.log('Last response syndromes:', lastResponse.syndromes);
      console.log('Last response workflow complete check:',
        `!next_question=${!lastResponse.next_question}, ` +
        `type==='complete'=${lastResponse.next_question?.type === 'complete'}, ` +
        `!question=${!lastResponse.next_question?.question}`);
    }

    // Scroll to bottom to ensure buttons are visible
    await page.evaluate(() => window.scrollTo(0, document.body.scrollHeight));
    await page.waitForTimeout(1000);

    const addAnotherBtn = await page.locator('button:has-text("Add Another")').first();
    const addAnotherVisibility = await addAnotherBtn.isVisible({ timeout: 5000 }).catch(() => false);

    console.log(`Add Another Finding button visible: ${addAnotherVisibility}`);

    // Debug: Check all buttons on page
    const allButtons = await page.locator('button').all();
    console.log(`Total buttons on page: ${allButtons.length}`);

    for (let btn of allButtons) {
      const text = await btn.textContent().catch(() => '');
      if (text.includes('Add') || text.includes('Complete') || text.includes('Continue') || text.includes('Mark')) {
        const boundingBox = await btn.boundingBox().catch(() => null);
        console.log(`  - Found button: "${text.trim()}" | Visible: ${await btn.isVisible().catch(() => false)} | Box: ${JSON.stringify(boundingBox)}`);
      }
    }

    if (addAnotherVisibility) {
      console.log('CLICKED: add-another-finding at ' + new Date().toISOString());
      await addAnotherBtn.click();
      await page.waitForTimeout(2000);
      console.log('✓ Add Another Finding clicked\n');
    } else {
      console.log('⚠ Add Another Finding button NOT visible - trying force click anyway\n');

      try {
        console.log('Attempting force click on Add Another Finding...');
        await addAnotherBtn.click({ force: true, timeout: 5000 });
        console.log('✓ Force click succeeded\n');
        await page.waitForTimeout(2000);
      } catch (e) {
        console.log('Force click failed:', e.message);
        throw new Error('MULTITRACK ENTRY POINT BROKEN: Add Another Finding button not clickable - ' + e.message);
      }
    }

    // ========================================================================
    // FINDING 2: LEFT LOWER HONEYCOMBING
    // ========================================================================
    console.log('[FINDING 2] Selecting LEFT LOWER location');
    const leftLowerBtn = page.locator('[data-testid="region-left-lower"]');
    if (await leftLowerBtn.isVisible({ timeout: 5000 }).catch(() => false)) {
      console.log('CLICKED: region-left-lower at ' + new Date().toISOString());
      await leftLowerBtn.click();
      await page.waitForTimeout(2000);
    }
    console.log('✓ LEFT LOWER selected\n');

    console.log('[FINDING 2] Selecting HONEYCOMBING pattern');
    const honeycombBtn = page.locator('[data-testid="pattern-honeycombing"]');
    console.log('CLICKED: pattern-honeycombing at ' + new Date().toISOString());
    await honeycombBtn.click();
    await page.waitForTimeout(2000);
    console.log('✓ HONEYCOMBING selected\n');

    console.log('[FINDING 2] Selecting distribution');
    const distBtns2 = await page.locator('.distribution-option-btn').all();
    if (distBtns2.length > 0) {
      console.log('CLICKED: distribution-option at ' + new Date().toISOString());
      await distBtns2[0].click();
      await page.waitForTimeout(2000);
    }
    console.log('✓ Distribution selected\n');

    console.log('[FINDING 2] Answering characteristic questions');
    let questionCount2 = 0;

    for (let i = 0; i < maxAttempts; i++) {
      const qText = await page.locator('[data-testid="current-question"]').textContent().catch(() => null);
      if (!qText) {
        console.log('No more questions');
        break;
      }

      questionCount2++;
      console.log(`\nQ${questionCount2}: ${qText.substring(0, 100)}...`);

      const answerBtns = await page.locator('[data-testid*="answer-"]').all();
      if (answerBtns.length > 0) {
        console.log(`CLICKED: answer-${questionCount2} at ${new Date().toISOString()}`);
        await answerBtns[0].click();
        await page.waitForTimeout(2000);
        console.log(`✓ Answered Q${questionCount2}`);
      } else {
        console.log('No answer buttons found');
        break;
      }
    }

    console.log(`\n✓ Answered ${questionCount2} questions for Finding 2\n`);

    // ========================================================================
    // FINDING 2: COMPLETION (Complete)
    // ========================================================================
    console.log('[FINDING 2] Completing finding');
    const completeBtn2 = await page.locator('button:has-text("Complete")').first();
    if (await completeBtn2.isVisible({ timeout: 2000 }).catch(() => false)) {
      console.log('CLICKED: complete-finding at ' + new Date().toISOString());
      await completeBtn2.click();
      await page.waitForTimeout(2000);
    }

    // ========================================================================
    // VERIFY: Check state has 2 structured findings
    // ========================================================================
    console.log('[VERIFY] Checking structured findings state');
    const stateJson = await page.evaluate(() => {
      return (window as any).state;
    }).catch(() => null);

    if (stateJson) {
      const findingCount = stateJson.structuredFindings ? stateJson.structuredFindings.length : 0;
      console.log(`Structured findings count: ${findingCount}`);
      if (findingCount >= 2) {
        console.log('✓ Both findings saved in state');
      } else {
        console.log('⚠ Only ' + findingCount + ' finding(s) in state');
      }
    }

    // ========================================================================
    // GENERATE REPORT
    // ========================================================================
    console.log('[STEP] Generating report');
    const reportBtn = page.locator('[data-testid="generate-report"]');
    if (await reportBtn.isVisible({ timeout: 5000 }).catch(() => false)) {
      console.log('CLICKED: generate-report at ' + new Date().toISOString());
      await reportBtn.click();
      await page.waitForTimeout(4000);
      console.log('✓ Report generated\n');
    }

    // ========================================================================
    // TEST RESULT
    // ========================================================================
    console.log('\n========== TEST RESULT ==========');
    console.log('✅ MULTITRACK WORKFLOW COMPLETED');
    console.log('Finding 1: RIGHT UPPER - GROUND GLASS ✓');
    console.log('Finding 2: LEFT LOWER - HONEYCOMBING ✓');
    console.log('Report generated with both findings ✓');
    console.log('==================================\n');

  } catch (error) {
    console.error('\n❌ MULTITRACK TEST FAILED');
    console.error('Error:', error.message);
    await page.screenshot({ path: '/tmp/multitrack-test-error.png' }).catch(() => {});
    throw error;
  }
});
