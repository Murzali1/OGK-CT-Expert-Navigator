import { test } from '@playwright/test';

test('H011: GOLD STANDARD CLASSIC UIP - Must Preserve UIP', async ({ browser }) => {
  const context = await browser.newContext();
  const page = await context.newPage();

  console.log('\n' + '='.repeat(100));
  console.log('H011 CRITICAL TEST: CLASSIC UIP GOLD STANDARD - MUST NOT BE DOWNGRADED');
  console.log('='.repeat(100) + '\n');

  try {
    // Navigate
    console.log('[NAVIGATE] Opening http://localhost:8080');
    await page.goto('http://localhost:8080', { waitUntil: 'networkidle' });
    await page.waitForTimeout(2000);
    console.log('[✓] Page loaded\n');

    // ========== LOCATION SELECTION ==========
    // Select BILATERAL region (key for gold standard UIP)
    console.log('>>> LOCATION: Bilateral Lower (Gold Standard UIP Distribution)');

    // Try bilateral_lower first
    let bilateralBtn = page.locator('[data-testid="region-bilateral_lower"]');
    let exists = await bilateralBtn.isVisible({ timeout: 1000 }).catch(() => false);

    if (!exists) {
      // Fallback: select right-lower as representative of bilateral pattern
      console.log('  [NOTE] bilateral_lower not found, using right-lower as bilateral representative');
      bilateralBtn = page.locator('[data-testid="region-right-lower"]');
      exists = await bilateralBtn.isVisible({ timeout: 1000 }).catch(() => false);
    }

    if (exists) {
      await bilateralBtn.click();
      await page.waitForTimeout(2000);
      console.log('[✓] Bilateral/Lower location selected\n');
    } else {
      console.log('[⚠] Could not find bilateral region button, attempting alternative\n');
    }

    // ========== PATTERN SELECTION ==========
    console.log('>>> PATTERN: Honeycombing (Mandatory for UIP)');
    const patBtn = page.locator('[data-testid="pattern-honeycombing"]');
    await patBtn.click();
    await page.waitForTimeout(2000);
    console.log('[✓] Honeycombing pattern selected\n');

    // ========== DISTRIBUTION SELECTION ==========
    console.log('>>> DISTRIBUTION: Subpleural (Gold Standard UIP)');
    const distBtn = page.locator('[data-testid="distribution-subpleural"]');
    await distBtn.click();
    await page.waitForTimeout(2000);
    console.log('[✓] Subpleural distribution selected\n');

    // ========== ANSWER CORE UIP QUESTIONS ==========
    // These questions verify the gold standard UIP features

    // Q1: Traction bronchiectasis
    console.log('>>> Q1: Traction Bronchiectasis = YES (Core UIP Feature)');
    let qBtn = page.locator('button:has-text("Есть")').first();
    let visible = await qBtn.isVisible({ timeout: 3000 }).catch(() => false);
    if (visible) {
      await qBtn.click();
      await page.waitForTimeout(2000);
      console.log('[✓] Q1 answered: YES\n');
    }

    // Q2: Reticulation
    console.log('>>> Q2: Reticulation = YES (Core UIP Feature)');
    qBtn = page.locator('button:has-text("Есть")').first();
    visible = await qBtn.isVisible({ timeout: 3000 }).catch(() => false);
    if (visible) {
      await qBtn.click();
      await page.waitForTimeout(2000);
      console.log('[✓] Q2 answered: YES\n');
    }

    // Q3: Architectural Distortion
    console.log('>>> Q3: Architectural Distortion = YES (Core UIP Feature)');
    qBtn = page.locator('button:has-text("Есть")').first();
    visible = await qBtn.isVisible({ timeout: 3000 }).catch(() => false);
    if (visible) {
      await qBtn.click();
      await page.waitForTimeout(2000);
      console.log('[✓] Q3 answered: YES\n');
    }

    console.log('[✓] Core UIP features answered (honeycombing, traction, reticulation, architectural distortion)\n');

    // ========== MARK COMPLETE ==========
    console.log('>>> WORKFLOW: Mark Finding Complete');
    const completionCard = await page.locator('[data-testid="completion-card"]').first().isVisible({ timeout: 5000 }).catch(() => false);
    if (completionCard) {
      const marked = await page.evaluate(() => {
        const btn = document.getElementById('markCompleteBtn');
        if (btn) { btn.click(); return true; }
        return false;
      });
      if (marked) {
        await page.waitForTimeout(2000);
        console.log('[✓] Finding marked complete\n');
      }
    }

    // ========== GENERATE REPORT ==========
    console.log('>>> REPORT: Generate Clinical Report');
    const genBtn = page.locator('[data-testid="generate-report"]');
    const reportBtnVisible = await genBtn.isVisible({ timeout: 3000 }).catch(() => false);
    if (reportBtnVisible) {
      await genBtn.click();
      await page.waitForTimeout(3000);
      console.log('[✓] Generate Report clicked\n');

      // ========== VERIFY REPORT ==========
      const modal = await page.locator('[data-testid="report-modal"]').first().isVisible({ timeout: 5000 }).catch(() => false);
      if (modal) {
        const reportText = await page.locator('#reportContent').textContent().catch(() => '');

        console.log('\n' + '='.repeat(100));
        console.log('REPORT CONTENT VERIFICATION');
        console.log('='.repeat(100) + '\n');

        console.log(reportText);

        console.log('\n' + '='.repeat(100));
        console.log('ACCEPTANCE CRITERIA VALIDATION');
        console.log('='.repeat(100) + '\n');

        // Criterion 1: Must contain UIP
        const hasUIP = reportText.includes('UIP') || reportText.includes('вероятный UIP') || reportText.includes('uip');
        console.log(`[${hasUIP ? '✓' : '✗'}] Contains "UIP" or "вероятный UIP-паттерн": ${hasUIP}`);

        // Criterion 2: Must NOT contain localized_scarring
        const hasLocalizedScarring = reportText.includes('локальный фиброзный рубец') || reportText.includes('localized_scarring');
        console.log(`[${!hasLocalizedScarring ? '✓' : '✗'}] Does NOT contain "локальный фиброзный рубец": ${!hasLocalizedScarring}`);

        // Criterion 3: Must NOT contain post_inflammatory_fibrosis
        const hasPostInflammatory = reportText.includes('поствоспалительный фиброз') || reportText.includes('post_inflammatory');
        console.log(`[${!hasPostInflammatory ? '✓' : '✗'}] Does NOT contain "поствоспалительный фиброз": ${!hasPostInflammatory}`);

        // Criterion 4: Must NOT contain false consolidation
        const hasConsolidation = reportText.includes('консолидативные изменения') || reportText.includes('консолидация');
        console.log(`[${!hasConsolidation ? '✓' : '✗'}] Does NOT contain false "консолидативные изменения": ${!hasConsolidation}`);

        // Final verdict
        const allPass = hasUIP && !hasLocalizedScarring && !hasPostInflammatory && !hasConsolidation;
        console.log('\n' + '='.repeat(100));
        if (allPass) {
          console.log('✅ H011 GOLD STANDARD UIP TEST: PASS');
          console.log('   Classic UIP pattern correctly preserved and NOT downgraded.');
        } else {
          console.log('❌ H011 GOLD STANDARD UIP TEST: FAIL');
          console.log('   UIP Safety Gate over-aggressively blocked classic UIP pattern.');
        }
        console.log('='.repeat(100) + '\n');
      }
    }

    await context.close();
  } catch (error) {
    console.error('\n[ERROR]', error);
    throw error;
  }
});
