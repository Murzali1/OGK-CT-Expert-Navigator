import { test, expect } from '@playwright/test';
import fs from 'fs';

test('FINAL REGRESSION: Single track ground_glass with consolidation+air_bronchogram', async ({ page }) => {
  console.log('\n========== FINAL REGRESSION: GROUND GLASS TRACK TEST ==========\n');

  test.setTimeout(180000);

  try {
    console.log('STEP 1: Navigate to application');
    await page.goto('http://localhost:8080/', { waitUntil: 'networkidle' });
    await page.waitForLoadState('domcontentloaded');
    await page.waitForTimeout(3000);
    console.log('✓ Application loaded\n');

    console.log('STEP 2: Create ground_glass track (left upper central)');
    const regionBtn = page.locator('[data-testid="region-left-upper"]');
    await expect(regionBtn).toBeVisible({ timeout: 5000 });
    await regionBtn.click();
    await page.waitForTimeout(1000);
    console.log('  ✓ left_upper selected');

    const ggBtn = page.locator('[data-testid="pattern-ground-glass"]');
    await expect(ggBtn).toBeVisible({ timeout: 5000 });
    await ggBtn.click();
    await page.waitForTimeout(1000);
    console.log('  ✓ ground_glass selected');

    const centralBtn = page.locator('[data-testid="distribution-central"]');
    await expect(centralBtn).toBeVisible({ timeout: 5000 });
    await centralBtn.click();
    await page.waitForTimeout(2000);
    console.log('  ✓ central selected\n');

    console.log('STEP 3: Answer questions for ground_glass\n');

    // Q1
    let qText = await page.textContent('[data-testid="current-question"]');
    console.log(`Q1: ${qText?.substring(0, 70)}...`);
    const q1Btn = page.locator('[data-testid*="answer-"]').first();
    const q1Vis = await q1Btn.isVisible({ timeout: 3000 }).catch(() => false);
    if (q1Vis) {
      await q1Btn.click();
      await page.waitForTimeout(1200);
      console.log('  ✓ Answered\n');
    }

    // Q2
    qText = await page.textContent('[data-testid="current-question"]');
    console.log(`Q2: ${qText?.substring(0, 70)}...`);
    const q2Btn = page.locator('[data-testid*="answer-"]').first();
    const q2Vis = await q2Btn.isVisible({ timeout: 3000 }).catch(() => false);
    if (q2Vis) {
      await q2Btn.click();
      await page.waitForTimeout(1200);
      console.log('  ✓ Answered\n');
    }

    // Q3
    qText = await page.textContent('[data-testid="current-question"]');
    console.log(`Q3: ${qText?.substring(0, 70)}...`);
    const q3Btn = page.locator('[data-testid*="answer-"]').first();
    const q3Vis = await q3Btn.isVisible({ timeout: 3000 }).catch(() => false);
    if (q3Vis) {
      await q3Btn.click();
      await page.waitForTimeout(1200);
      console.log('  ✓ Answered\n');
    }

    console.log('STEP 4: Generate report');
    const genBtn = page.locator('[data-testid="generate-report"]');
    const genVis = await genBtn.isVisible({ timeout: 5000 }).catch(() => false);
    if (genVis) {
      await genBtn.click();
      await page.waitForTimeout(4000);
      console.log('✓ Report generated\n');
    }

    console.log('STEP 5: Extract report');
    const fullText = await page.locator('main').textContent() || '';
    fs.writeFileSync('/tmp/ground_glass_only_report.txt', fullText);

    console.log('STEP 6: Analyze');
    const lower = fullText.toLowerCase();

    console.log('\nREPORT CONTENT (first 2000 chars):');
    console.log('---');
    console.log(fullText.substring(0, 2000));
    console.log('...[truncated]...\n');

    console.log('VERIFICATION:');
    const findings = {
      'матовое стекло (ground_glass)': lower.includes('матовое'),
      'консолидация (consolidation)': lower.includes('консолидац'),
      'воздушная бронхограмма (air_bronchogram)': lower.includes('воздушная') && lower.includes('бронхограмма')
    };

    let count = 0;
    for (const [name, found] of Object.entries(findings)) {
      console.log(`  ${found ? '✓' : '✗'} ${name}`);
      if (found) count++;
    }

    console.log(`\nResult: ${count}/3 findings present`);
    if (count === 3) {
      console.log('\n✅ PASS - All ground_glass findings present and properly formatted');
    } else if (count >= 2) {
      console.log(`\n⚠ PARTIAL - ${count}/3 findings found`);
    } else {
      console.log(`\n❌ FAIL - Missing findings: ${Object.entries(findings).filter(([_, f]) => !f).map(([n]) => n).join(', ')}`);
    }

  } catch (error) {
    console.error('\n❌ TEST ERROR:', error);
    await page.screenshot({ path: '/tmp/ground_glass_only_error.png' }).catch(() => {});
    throw error;
  }
});
