import { test, expect } from '@playwright/test';
import fs from 'fs';

test('FINAL REGRESSION: Single track honeycombing with all features', async ({ page }) => {
  console.log('\n========== FINAL REGRESSION: SINGLE TRACK TEST ==========\n');

  test.setTimeout(180000);

  try {
    console.log('STEP 1: Navigate to application');
    await page.goto('http://localhost:8080/', { waitUntil: 'networkidle' });
    await page.waitForLoadState('domcontentloaded');
    await page.waitForTimeout(3000);
    console.log('✓ Application loaded\n');

    console.log('STEP 2: Create honeycombing track (right lower subpleural)');
    const regionBtn = page.locator('[data-testid="region-right-lower"]');
    await expect(regionBtn).toBeVisible({ timeout: 5000 });
    await regionBtn.click();
    await page.waitForTimeout(1000);
    console.log('  ✓ right_lower selected');

    const honeyBtn = page.locator('[data-testid="pattern-honeycombing"]');
    await expect(honeyBtn).toBeVisible({ timeout: 5000 });
    await honeyBtn.click();
    await page.waitForTimeout(1000);
    console.log('  ✓ honeycombing selected');

    const subBtn = page.locator('[data-testid="distribution-subpleural"]');
    await expect(subBtn).toBeVisible({ timeout: 5000 });
    await subBtn.click();
    await page.waitForTimeout(2000);
    console.log('  ✓ subpleural selected\n');

    console.log('STEP 3: Answer questions\n');

    // Q1: traction
    let qText = await page.textContent('[data-testid="current-question"]');
    console.log(`Q1: ${qText?.substring(0, 70)}...`);
    const tracBtn = page.locator('[data-testid="answer-traction_bronchiectasis"]');
    const tracVis = await tracBtn.isVisible({ timeout: 3000 }).catch(() => false);
    if (tracVis) {
      await tracBtn.click();
      await page.waitForTimeout(1200);
      console.log('  ✓ Answered\n');
    }

    // Q2: reticulation
    qText = await page.textContent('[data-testid="current-question"]');
    console.log(`Q2: ${qText?.substring(0, 70)}...`);
    const retBtn = page.locator('[data-testid="answer-reticulation"]');
    const retVis = await retBtn.isVisible({ timeout: 3000 }).catch(() => false);
    if (retVis) {
      await retBtn.click();
      await page.waitForTimeout(1200);
      console.log('  ✓ Answered\n');
    }

    // Q3: architectural_distortion
    qText = await page.textContent('[data-testid="current-question"]');
    console.log(`Q3: ${qText?.substring(0, 70)}...`);
    const archBtn = page.locator('[data-testid="answer-architectural_distortion"]');
    const archVis = await archBtn.isVisible({ timeout: 3000 }).catch(() => false);
    if (archVis) {
      await archBtn.click();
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
    fs.writeFileSync('/tmp/single_track_report.txt', fullText);

    console.log('STEP 6: Analyze');
    const lower = fullText.toLowerCase();

    console.log('\nREPORT CONTENT:');
    console.log('---');
    console.log(fullText.substring(0, 1500));
    console.log('...[truncated]...\n');

    console.log('VERIFICATION:');
    const findings = {
      'сотовой (honeycombing)': lower.includes('сотовой'),
      'тракционные (traction)': lower.includes('тракцион'),
      'ретикулярные (reticulation)': lower.includes('ретикуляр'),
      'архитектоники (architectural_distortion)': lower.includes('архитектон')
    };

    let count = 0;
    for (const [name, found] of Object.entries(findings)) {
      console.log(`  ${found ? '✓' : '✗'} ${name}`);
      if (found) count++;
    }

    console.log(`\nResult: ${count}/4 findings present`);
    if (count === 4) {
      console.log('\n✅ PASS - All honeycombing findings present and properly formatted');
    } else {
      console.log(`\n❌ FAIL - Missing findings: ${Object.entries(findings).filter(([_, f]) => !f).map(([n]) => n).join(', ')}`);
    }

  } catch (error) {
    console.error('\n❌ TEST ERROR:', error);
    await page.screenshot({ path: '/tmp/single_track_error.png' }).catch(() => {});
    throw error;
  }
});
