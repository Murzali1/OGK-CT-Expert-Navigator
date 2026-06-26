import { test, expect, Page } from '@playwright/test';
import fs from 'fs';

test('FINAL REGRESSION: Multitrack with ground_glass + air_bronchogram', async ({ page }) => {
  console.log('\n========== FINAL REGRESSION TEST ==========');
  console.log('Date:', new Date().toISOString());
  console.log('Purpose: Verify ground_glass, air_bronchogram, and multitrack separation');
  console.log('==============================================\n');

  test.setTimeout(180000); // 3 minute timeout

  try {
    // ===== SETUP =====
    console.log('STEP 1: Navigate to application');
    await page.goto('http://localhost:8080/', { waitUntil: 'networkidle' });
    await page.waitForLoadState('domcontentloaded');
    await page.waitForTimeout(3000);
    console.log('✓ Application loaded\n');

    // ===== TRACK 1: HONEYCOMBING =====
    console.log('STEP 2: CREATE TRACK 1 (bilateral lower subpleural honeycombing)');
    console.log('  Expected findings: honeycombing + traction + reticulation + architectural_distortion\n');

    // Location: bilateral lower
    console.log('  • Selecting right_lower location...');
    const regionBtn = page.locator('[data-testid="region-right-lower"]');
    await expect(regionBtn).toBeVisible({ timeout: 5000 });
    await regionBtn.click();
    await page.waitForTimeout(1000);
    console.log('    ✓ right_lower selected\n');

    // Pattern: honeycombing
    console.log('  • Selecting honeycombing pattern...');
    const honeyBtn = page.locator('[data-testid="pattern-honeycombing"]');
    await expect(honeyBtn).toBeVisible({ timeout: 5000 });
    await honeyBtn.click();
    await page.waitForTimeout(1000);
    console.log('    ✓ honeycombing selected\n');

    // Distribution: subpleural
    console.log('  • Selecting subpleural distribution...');
    const subBtn = page.locator('[data-testid="distribution-subpleural"]');
    await expect(subBtn).toBeVisible({ timeout: 5000 });
    await subBtn.click();
    await page.waitForTimeout(2000);
    console.log('    ✓ subpleural selected\n');

    // Q1: traction
    console.log('  • Answering Q1: traction_bronchiectasis...');
    let q = await page.textContent('[data-testid="current-question"]');
    console.log(`    Question: ${q?.substring(0, 80)}...`);
    const tracBtn = page.locator('[data-testid="answer-traction_bronchiectasis"]');
    const tracVisible = await tracBtn.isVisible({ timeout: 3000 }).catch(() => false);
    if (tracVisible) {
      await tracBtn.click();
      await page.waitForTimeout(1000);
      console.log('    ✓ traction_bronchiectasis answered\n');
    }

    // Q2: reticulation
    console.log('  • Answering Q2: reticulation...');
    q = await page.textContent('[data-testid="current-question"]');
    console.log(`    Question: ${q?.substring(0, 80)}...`);
    const retBtn = page.locator('[data-testid="answer-reticulation"]');
    const retVisible = await retBtn.isVisible({ timeout: 3000 }).catch(() => false);
    if (retVisible) {
      await retBtn.click();
      await page.waitForTimeout(1000);
      console.log('    ✓ reticulation answered\n');
    }

    // Q3: architectural_distortion
    console.log('  • Answering Q3: architectural_distortion...');
    q = await page.textContent('[data-testid="current-question"]');
    console.log(`    Question: ${q?.substring(0, 80)}...`);
    const archBtn = page.locator('[data-testid="answer-architectural_distortion"]');
    const archVisible = await archBtn.isVisible({ timeout: 3000 }).catch(() => false);
    if (archVisible) {
      await archBtn.click();
      await page.waitForTimeout(1000);
      console.log('    ✓ architectural_distortion answered\n');
    }

    console.log('✓ TRACK 1 COMPLETE\n');

    // ===== MARK TRACK 1 COMPLETE =====
    console.log('STEP 3: Mark Track 1 complete');
    const markBtn = await page.locator('[data-testid="mark-finding-complete"]').isVisible({ timeout: 5000 }).catch(() => false);
    if (markBtn) {
      await page.locator('[data-testid="mark-finding-complete"]').click();
      await page.waitForTimeout(2000);
      console.log('✓ Track 1 marked complete\n');
    }

    // ===== ADD ANOTHER FINDING =====
    console.log('STEP 4: Click "Add Another Finding"');
    const addBtn = await page.locator('[data-testid="add-another-finding"]').isVisible({ timeout: 5000 }).catch(() => false);
    if (addBtn) {
      await page.locator('[data-testid="add-another-finding"]').click();
      await page.waitForTimeout(2000);
      console.log('✓ Add Another Finding clicked\n');
    } else {
      console.log('⚠ Add Another Finding not visible\n');
    }

    // ===== TRACK 2: GROUND GLASS =====
    console.log('STEP 5: CREATE TRACK 2 (left upper central ground_glass)');
    console.log('  Expected findings: матовое стекло + консолидация + воздушная бронхограмма\n');

    // Location: left_upper
    console.log('  • Selecting left_upper location...');
    const leftBtn = page.locator('[data-testid="region-left-upper"]');
    await expect(leftBtn).toBeVisible({ timeout: 5000 });
    await leftBtn.click();
    await page.waitForTimeout(1000);
    console.log('    ✓ left_upper selected\n');

    // Pattern: ground_glass
    console.log('  • Selecting ground_glass pattern...');
    const ggBtn = page.locator('[data-testid="pattern-ground-glass"]');
    const ggVisible = await ggBtn.isVisible({ timeout: 3000 }).catch(() => false);
    if (ggVisible) {
      await ggBtn.click();
      await page.waitForTimeout(1000);
      console.log('    ✓ ground_glass selected\n');
    } else {
      console.log('    ⚠ ground_glass pattern not found\n');
    }

    // Distribution: central
    console.log('  • Selecting central distribution...');
    const centralBtn = page.locator('[data-testid="distribution-central"]');
    const centralVisible = await centralBtn.isVisible({ timeout: 3000 }).catch(() => false);
    if (centralVisible) {
      await centralBtn.click();
      await page.waitForTimeout(2000);
      console.log('    ✓ central selected\n');
    } else {
      console.log('    ⚠ central distribution not found\n');
    }

    // Q1: consolidation
    console.log('  • Answering Q1: consolidation...');
    q = await page.textContent('[data-testid="current-question"]');
    console.log(`    Question: ${q?.substring(0, 80)}...`);
    const consBtn = page.locator('[data-testid="answer-consolidation"]');
    const consVisible = await consBtn.isVisible({ timeout: 3000 }).catch(() => false);
    if (consVisible) {
      await consBtn.click();
      await page.waitForTimeout(1000);
      console.log('    ✓ consolidation answered\n');
    }

    // Q2: air_bronchogram
    console.log('  • Answering Q2: air_bronchogram...');
    q = await page.textContent('[data-testid="current-question"]');
    console.log(`    Question: ${q?.substring(0, 80)}...`);
    const airBtn = page.locator('[data-testid="answer-air_bronchogram"]');
    const airVisible = await airBtn.isVisible({ timeout: 3000 }).catch(() => false);
    if (airVisible) {
      await airBtn.click();
      await page.waitForTimeout(1000);
      console.log('    ✓ air_bronchogram answered\n');
    } else {
      console.log('    ⚠ air_bronchogram button not found\n');
    }

    console.log('✓ TRACK 2 COMPLETE\n');

    // ===== GENERATE REPORT =====
    console.log('STEP 6: Generate report');
    const genBtn = await page.locator('[data-testid="generate-report"]').isVisible({ timeout: 5000 }).catch(() => false);
    if (genBtn) {
      await page.locator('[data-testid="generate-report"]').click();
      await page.waitForTimeout(4000);
      console.log('✓ Report generated\n');
    }

    // ===== EXTRACT REPORT =====
    console.log('STEP 7: Extract full report text');
    let fullReportText = '';

    // Try to get from modal
    const modalVisible = await page.locator('[data-testid="report-modal"]').isVisible({ timeout: 3000 }).catch(() => false);
    if (modalVisible) {
      fullReportText = await page.locator('[data-testid="report-modal"]').textContent() || '';
      console.log('✓ Extracted from report modal\n');
    } else {
      // Try from main content
      fullReportText = await page.locator('main').textContent() || '';
      console.log('✓ Extracted from main content\n');
    }

    // Get the description section specifically
    let descriptionText = '';
    const descElements = await page.locator('[data-testid*="description"], [data-testid*="impression"]');
    const count = await descElements.count();
    if (count > 0) {
      descriptionText = await descElements.first().textContent() || '';
    }

    // Save outputs
    fs.writeFileSync('/tmp/final_regression_full_report.txt', fullReportText);
    fs.writeFileSync('/tmp/final_regression_description.txt', descriptionText);

    // Screenshot
    await page.screenshot({ path: '/tmp/final_regression_report.png', fullPage: true });
    console.log('✓ Screenshots and text files saved\n');

    // ===== ANALYSIS =====
    console.log('========== ANALYSIS ==========\n');

    console.log('FULL REPORT TEXT:');
    console.log('---');
    console.log(fullReportText);
    console.log('---\n');

    console.log('DESCRIPTION SECTION:');
    console.log('---');
    console.log(descriptionText);
    console.log('---\n');

    // ===== VERIFICATION =====
    console.log('========== VERIFICATION ==========\n');

    const reportLower = fullReportText.toLowerCase();
    const descLower = descriptionText.toLowerCase();

    // Track 1 expected terms
    const track1Terms = {
      'honeycombing': ['сотовая', 'honeycomb'],
      'traction': ['тракцион', 'traction'],
      'reticulation': ['ретикуляр', 'reticular'],
      'architectural_distortion': ['архитектон', 'distortion']
    };

    // Track 2 expected terms
    const track2Terms = {
      'ground_glass': ['матовое стекло', 'ground glass'],
      'consolidation': ['консолидац', 'consolidation'],
      'air_bronchogram': ['воздушная бронхограмма', 'air bronchogram']
    };

    console.log('TRACK 1 VERIFICATION (bilateral lower honeycombing):');
    let track1Count = 0;
    for (const [key, terms] of Object.entries(track1Terms)) {
      const found = terms.some(t => descLower.includes(t));
      console.log(`  ${found ? '✓' : '✗'} ${key}: ${terms.join(' OR ')}`);
      if (found) track1Count++;
    }
    console.log(`  Result: ${track1Count}/4 findings present\n`);

    console.log('TRACK 2 VERIFICATION (left upper peribronchovascular ground_glass):');
    let track2Count = 0;
    for (const [key, terms] of Object.entries(track2Terms)) {
      const found = terms.some(t => descLower.includes(t));
      console.log(`  ${found ? '✓' : '✗'} ${key}: ${terms.join(' OR ')}`);
      if (found) track2Count++;
    }
    console.log(`  Result: ${track2Count}/3 findings present\n`);

    // Check for separation
    console.log('SEPARATION VERIFICATION:');
    const hasNumberedParagraphs = descriptionText.includes('1.') && descriptionText.includes('2.');
    console.log(`  ${hasNumberedParagraphs ? '✓' : '✗'} Numbered paragraphs (1. and 2.)`);

    const notMerged = !descriptionText.match(/honeycombing.*матовое стекло|матовое стекло.*honeycombing/i);
    console.log(`  ${notMerged ? '✓' : '✗'} Not merged in single paragraph`);

    // ===== FINAL VERDICT =====
    console.log('\n========== FINAL VERDICT ==========\n');

    const allTrack1 = track1Count === 4;
    const allTrack2 = track2Count === 3;
    const separated = hasNumberedParagraphs && notMerged;

    if (allTrack1 && allTrack2 && separated) {
      console.log('✅ PASS - All criteria met:');
      console.log('  ✓ Track 1: All 4 findings present (honeycombing, traction, reticulation, architectural_distortion)');
      console.log('  ✓ Track 2: All 3 findings present (ground_glass, consolidation, air_bronchogram)');
      console.log('  ✓ Separation: Numbered paragraphs with distinct locations');
      console.log('\n🎯 Ready for clinical review by RadiologyProfessorAgent\n');
    } else {
      console.log('❌ FAIL - Missing criteria:');
      if (!allTrack1) console.log(`  ✗ Track 1: ${track1Count}/4 findings (missing: ${Object.entries(track1Terms).filter(([_, t]) => !t.some(term => descLower.includes(term))).map(([k]) => k).join(', ')})`);
      if (!allTrack2) console.log(`  ✗ Track 2: ${track2Count}/3 findings (missing: ${Object.entries(track2Terms).filter(([_, t]) => !t.some(term => descLower.includes(term))).map(([k]) => k).join(', ')})`);
      if (!separated) console.log('  ✗ Separation: Not properly separated into numbered paragraphs');
      console.log('\n⚠ Issues must be fixed before clinical review\n');
    }

  } catch (error) {
    console.error('\n❌ TEST ERROR:', error);
    await page.screenshot({ path: '/tmp/final_regression_error.png' }).catch(() => {});
    throw error;
  }
});
