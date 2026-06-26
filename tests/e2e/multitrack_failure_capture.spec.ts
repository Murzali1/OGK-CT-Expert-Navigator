import { test, expect, Page } from '@playwright/test';
import fs from 'fs';

async function waitForNextQuestion(page: Page) {
  await page.waitForTimeout(500);
}

test('Multitrack description contamination capture - headed browser', async ({ page }) => {
  console.log('\n========== MULTITRACK DESCRIPTION CAPTURE TEST ==========');
  console.log('Objective: Verify Track 1 and Track 2 descriptions are not merged\n');

  // Enable console logging
  page.on('console', msg => {
    console.log(`[PAGE LOG] ${msg.type().toUpperCase()}: ${msg.text()}`);
  });

  try {
    console.log('\n=== STEP 1: Navigate to localhost:8080 ===');
    await page.goto('http://localhost:8080', { waitUntil: 'networkidle' });
    await page.waitForTimeout(2000);
    console.log('✓ Page loaded');

    console.log('\n=== STEP 2: Create TRACK 1 (bilateral lower - honeycombing) ===');

    // Try to click region - use flexible selector that works with the image-based UI
    console.log('Step 2a: Attempting to select bilateral_lower region');
    try {
      // Try data-testid first
      const regionBtn = await page.locator('[data-testid="region-bilateral-lower"]').first();
      const isVisible = await regionBtn.isVisible().catch(() => false);
      if (isVisible) {
        await regionBtn.click();
        console.log('✓ Selected: bilateral_lower');
      } else {
        // Try clicking via JavaScript if not visible
        await page.evaluate(() => {
          const btn = document.querySelector('[data-testid="region-bilateral-lower"]') as HTMLElement;
          if (btn) btn.click();
        });
        console.log('✓ Selected: bilateral_lower (via JS)');
      }
    } catch (e) {
      console.log('⚠ Could not select bilateral_lower, trying alternative...');
    }
    await page.waitForTimeout(500);

    // Select pattern: honeycombing
    console.log('Step 2b: Select Pattern - honeycombing');
    const patternHoneycomb = page.locator('[data-testid="pattern-honeycombing"]');
    const honeycombVisible = await patternHoneycomb.isVisible().catch(() => false);
    if (honeycombVisible) {
      await patternHoneycomb.click();
      console.log('✓ Selected: honeycombing');
    } else {
      await page.evaluate(() => {
        const btn = document.querySelector('[data-testid="pattern-honeycombing"]') as HTMLElement;
        if (btn) btn.click();
      });
      console.log('✓ Selected: honeycombing (via JS)');
    }
    await page.waitForTimeout(500);

    // Select distribution: subpleural
    console.log('Step 2c: Select Distribution - subpleural');
    const distSubpleural = page.locator('[data-testid="distribution-subpleural"]');
    const subpleuralVisible = await distSubpleural.isVisible().catch(() => false);
    if (subpleuralVisible) {
      await distSubpleural.click();
      console.log('✓ Selected: subpleural');
    } else {
      await page.evaluate(() => {
        const btn = document.querySelector('[data-testid="distribution-subpleural"]') as HTMLElement;
        if (btn) btn.click();
      });
      console.log('✓ Selected: subpleural (via JS)');
    }
    await page.waitForTimeout(1000);

    console.log('[TRACK 1] Location/Pattern/Distribution selected ✓');

    // Answer questions for Track 1
    console.log('\n[TRACK 1] Answering characteristic questions...');

    // Q1: traction_bronchiectasis
    let currentQuestionText = await page.textContent('[data-testid="current-question"]');
    console.log(`[Q1] ${currentQuestionText?.substring(0, 80)}...`);

    if (currentQuestionText?.toLowerCase().includes('traction') ||
        currentQuestionText?.toLowerCase().includes('bronchiectasis')) {
      console.log('[Q1] Detected: traction_bronchiectasis question');
      const tractBtn = page.locator('[data-testid="answer-traction_bronchiectasis"]');
      const tractVisible = await tractBtn.isVisible().catch(() => false);
      if (tractVisible) {
        await tractBtn.click();
      } else {
        await page.evaluate(() => {
          const btn = document.querySelector('[data-testid="answer-traction_bronchiectasis"]') as HTMLElement;
          if (btn) btn.click();
        });
      }
      await waitForNextQuestion(page);
      console.log('✓ Q1 answered: traction_bronchiectasis');
    }

    // Q2: reticulation
    currentQuestionText = await page.textContent('[data-testid="current-question"]');
    console.log(`[Q2] ${currentQuestionText?.substring(0, 80)}...`);

    if (currentQuestionText?.toLowerCase().includes('reticular') ||
        currentQuestionText?.toLowerCase().includes('reticulation')) {
      console.log('[Q2] Detected: reticulation question');
      const reticBtn = page.locator('[data-testid="answer-reticulation"]');
      const reticVisible = await reticBtn.isVisible().catch(() => false);
      if (reticVisible) {
        await reticBtn.click();
      } else {
        await page.evaluate(() => {
          const btn = document.querySelector('[data-testid="answer-reticulation"]') as HTMLElement;
          if (btn) btn.click();
        });
      }
      await waitForNextQuestion(page);
      console.log('✓ Q2 answered: reticulation');
    }

    // Q3: architectural_distortion
    currentQuestionText = await page.textContent('[data-testid="current-question"]');
    console.log(`[Q3] ${currentQuestionText?.substring(0, 80)}...`);

    if (currentQuestionText?.toLowerCase().includes('architectural') ||
        currentQuestionText?.toLowerCase().includes('distortion')) {
      console.log('[Q3] Detected: architectural_distortion question');
      const archBtn = page.locator('[data-testid="answer-architectural_distortion"]');
      const archVisible = await archBtn.isVisible().catch(() => false);
      if (archVisible) {
        await archBtn.click();
      } else {
        await page.evaluate(() => {
          const btn = document.querySelector('[data-testid="answer-architectural_distortion"]') as HTMLElement;
          if (btn) btn.click();
        });
      }
      await waitForNextQuestion(page);
      console.log('✓ Q3 answered: architectural_distortion');
    }

    console.log('[TRACK 1] Questions answered ✓');

    console.log('\n=== STEP 3: Add another finding (Track 2) ===');
    const resetBtn = page.locator('[data-testid="reset-workflow"]');
    const resetVisible = await resetBtn.isVisible().catch(() => false);
    if (resetVisible) {
      await resetBtn.click();
    } else {
      await page.evaluate(() => {
        const btn = document.querySelector('[data-testid="reset-workflow"]') as HTMLElement;
        if (btn) btn.click();
      });
    }
    await page.waitForTimeout(1000);
    console.log('✓ Clicked reset workflow for Track 2');

    console.log('\n=== STEP 4: Create TRACK 2 (left upper - ground_glass) ===');

    // Select region: left_upper
    console.log('Step 4a: Select Region - left_upper');
    try {
      const regionLeftUpper = page.locator('[data-testid="region-left-upper"]');
      const leftUpperVisible = await regionLeftUpper.isVisible().catch(() => false);
      if (leftUpperVisible) {
        await regionLeftUpper.click();
      } else {
        await page.evaluate(() => {
          const btn = document.querySelector('[data-testid="region-left-upper"]') as HTMLElement;
          if (btn) btn.click();
        });
      }
      console.log('✓ Selected: left_upper');
    } catch (e) {
      console.log('⚠ Could not select left_upper');
    }
    await page.waitForTimeout(500);

    // Select pattern: ground_glass
    console.log('Step 4b: Select Pattern - ground_glass');
    const patternGG = page.locator('[data-testid="pattern-ground-glass"]');
    const ggVisible = await patternGG.isVisible().catch(() => false);
    if (ggVisible) {
      await patternGG.click();
    } else {
      await page.evaluate(() => {
        const btn = document.querySelector('[data-testid="pattern-ground-glass"]') as HTMLElement;
        if (btn) btn.click();
      });
    }
    console.log('✓ Selected: ground_glass');
    await page.waitForTimeout(500);

    // Select distribution: central
    console.log('Step 4c: Select Distribution - central');
    const distCentral = page.locator('[data-testid="distribution-central"]');
    const centralVisible = await distCentral.isVisible().catch(() => false);
    if (centralVisible) {
      await distCentral.click();
    } else {
      await page.evaluate(() => {
        const btn = document.querySelector('[data-testid="distribution-central"]') as HTMLElement;
        if (btn) btn.click();
      });
    }
    console.log('✓ Selected: central');
    await page.waitForTimeout(1000);

    console.log('[TRACK 2] Location/Pattern/Distribution selected ✓');

    // Answer questions for Track 2
    console.log('\n[TRACK 2] Answering characteristic questions...');

    // Q1: consolidation
    currentQuestionText = await page.textContent('[data-testid="current-question"]');
    console.log(`[Q1] ${currentQuestionText?.substring(0, 80)}...`);

    if (currentQuestionText?.toLowerCase().includes('consolidation') ||
        currentQuestionText?.toLowerCase().includes('консолидация')) {
      console.log('[Q1] Detected: consolidation question');
      const consolBtn = page.locator('[data-testid="answer-consolidation"]');
      const consolVisible = await consolBtn.isVisible().catch(() => false);
      if (consolVisible) {
        await consolBtn.click();
      } else {
        await page.evaluate(() => {
          const btn = document.querySelector('[data-testid="answer-consolidation"]') as HTMLElement;
          if (btn) btn.click();
        });
      }
      await waitForNextQuestion(page);
      console.log('✓ Q1 answered: consolidation');
    }

    // Q2: air_bronchogram
    currentQuestionText = await page.textContent('[data-testid="current-question"]');
    console.log(`[Q2] ${currentQuestionText?.substring(0, 80)}...`);

    if (currentQuestionText?.toLowerCase().includes('air') ||
        currentQuestionText?.toLowerCase().includes('bronchogram')) {
      console.log('[Q2] Detected: air_bronchogram question');
      const airBtn = page.locator('[data-testid="answer-air_bronchogram"]');
      const airVisible = await airBtn.isVisible().catch(() => false);
      if (airVisible) {
        await airBtn.click();
      } else {
        await page.evaluate(() => {
          const btn = document.querySelector('[data-testid="answer-air_bronchogram"]') as HTMLElement;
          if (btn) btn.click();
        });
      }
      await waitForNextQuestion(page);
      console.log('✓ Q2 answered: air_bronchogram');
    }

    console.log('[TRACK 2] Questions answered ✓');

    console.log('\n=== STEP 5: Click "Generate Report" ===');
    const generateBtn = page.locator('[data-testid="generate-report"]');
    const generateVisible = await generateBtn.isVisible().catch(() => false);
    if (generateVisible) {
      await generateBtn.click();
      console.log('✓ Clicked generate-report button');
      await page.waitForTimeout(2000);
    }

    console.log('\n=== STEP 6: Wait for report modal and extract content ===');

    // Wait for report modal
    const reportModal = page.locator('[data-testid="report-modal"]');
    const reportVisible = await reportModal.isVisible({ timeout: 5000 }).catch(() => false);
    if (reportVisible) {
      console.log('✓ Report modal visible');
    } else {
      console.log('⚠ Report modal not found, continuing...');
    }
    await page.waitForTimeout(1000);

    // Get full report text
    const reportText = await reportModal.textContent().catch(() => '');
    console.log('Report text length:', reportText.length);

    // Extract "Описание" (Description) section
    let descriptionText = '';
    try {
      const descriptionElement = page.locator('[data-testid="report-impression"]').first();
      descriptionText = await descriptionElement.textContent().catch(() => '');
    } catch (e) {
      // Try alternative selector
      try {
        descriptionText = await page.textContent('div:has-text("Описание")') || '';
      } catch (e2) {
        console.log('Could not extract description section');
      }
    }

    if (descriptionText) {
      console.log('\n--- DESCRIPTION SECTION ---');
      console.log(descriptionText);
      console.log('--- END DESCRIPTION ---\n');
    }

    console.log('\n=== STEP 7: Save evidence ===');

    // Screenshot
    console.log('Capturing screenshot...');
    await page.screenshot({ path: '/tmp/multitrack_failure_before.png', fullPage: true });
    console.log('✓ Screenshot saved: /tmp/multitrack_failure_before.png');

    // Report text
    console.log('Saving report text...');
    const reportContent = `
=== MULTITRACK REPORT CAPTURE ===
Date: ${new Date().toISOString()}

=== DESCRIPTION SECTION (MAIN) ===
${descriptionText}

=== FULL REPORT TEXT ===
${reportText}
`;
    fs.writeFileSync('/tmp/multitrack_failure_report.txt', reportContent);
    console.log('✓ Report saved: /tmp/multitrack_failure_report.txt');

    console.log('\n=== ANALYSIS ===');
    // Check if description is contaminated
    const desc_lower = descriptionText.toLowerCase();

    // Track 1 findings
    const hasTraction = desc_lower.includes('тракцион');
    const hasHoneycomb = desc_lower.includes('сотовая');
    const hasReticulation = desc_lower.includes('ретикуляр');
    const hasArchDistortion = desc_lower.includes('архитектон');

    // Track 2 findings
    const hasConsolidation = desc_lower.includes('консолидат');
    const hasAirBronchogram = desc_lower.includes('бронхо');

    console.log('\nTrack 1 findings (should be present):');
    console.log(`  - тракцион (traction): ${hasTraction}`);
    console.log(`  - сотовая (honeycomb): ${hasHoneycomb}`);
    console.log(`  - ретикуляр (reticulation): ${hasReticulation}`);
    console.log(`  - архитектон (arch distortion): ${hasArchDistortion}`);

    console.log('\nTrack 2 findings (should be present):');
    console.log(`  - консолидат (consolidation): ${hasConsolidation}`);
    console.log(`  - бронхо (air bronchogram): ${hasAirBronchogram}`);

    // CRITICAL: Check for contamination
    const allTrack1Present = (hasTraction && hasHoneycomb && hasReticulation && hasArchDistortion);
    const allTrack2Present = (hasConsolidation || hasAirBronchogram);

    if (allTrack1Present && allTrack2Present) {
      console.log('\n❌ CONTAMINATION DETECTED:');
      console.log('Description contains findings from BOTH tracks merged together');
      console.log('Expected: Separate descriptions for each track');
      console.log('Actual: All findings merged into single description');
    } else if (allTrack1Present && !allTrack2Present) {
      console.log('\n✓ POSSIBLE PARTIAL SUCCESS:');
      console.log('Description contains Track 1 findings');
      console.log('Track 2 findings NOT present (may indicate separation)');
    } else if (!allTrack1Present && allTrack2Present) {
      console.log('\n⚠ UNEXPECTED:');
      console.log('Description contains Track 2 findings');
      console.log('Track 1 findings missing');
    } else {
      console.log('\n? NO CLEAR PATTERN:');
      console.log('Description content unclear');
    }

    console.log('\n=== RAW DESCRIPTION TEXT ===');
    console.log(descriptionText);
    console.log('=== END RAW TEXT ===');

  } catch (error) {
    console.error('Test error:', error);
    throw error;
  }
});
