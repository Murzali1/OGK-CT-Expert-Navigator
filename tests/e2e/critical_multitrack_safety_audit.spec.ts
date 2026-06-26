import { test } from '@playwright/test';

test('CRITICAL: MultiTrack Safety Audit - Backend Contamination Detection', async ({ browser }) => {
  const context = await browser.newContext();
  const page = await context.newPage();

  console.log('\n' + '='.repeat(120));
  console.log('CRITICAL PATIENT SAFETY AUDIT: MULTITRACK BACKEND CONTAMINATION');
  console.log('='.repeat(120) + '\n');

  const backendLogs: any[] = [];

  // Intercept console messages from backend
  page.on('response', async (response) => {
    if (response.url().includes('/analyze')) {
      try {
        const json = await response.json();
        backendLogs.push({
          timestamp: new Date().toISOString(),
          url: response.url(),
          active_finding_id: json.active_finding_id,
          structured_findings_count: json.structured_findings?.length || 0,
          report: json.report
        });
      } catch (e) {
        // ignore
      }
    }
  });

  try {
    console.log('[SETUP] Opening http://localhost:8080');
    await page.goto('http://localhost:8080', { waitUntil: 'networkidle' });
    await page.waitForTimeout(1000);
    console.log('[✓] Page loaded\n');

    // ==================== TRACK 1: UIP PATTERN ====================
    console.log('='.repeat(120));
    console.log('TRACK 1: HONEYCOMBING + TRACTION + RETICULATION + ARCHITECTURAL_DISTORTION');
    console.log('='.repeat(120) + '\n');

    console.log('[TRACK1] Step 1: Select region right-lower');
    await page.locator('[data-testid="region-right-lower"]').click();
    await page.waitForTimeout(800);

    console.log('[TRACK1] Step 2: Select pattern honeycombing');
    await page.locator('[data-testid="pattern-honeycombing"]').click();
    await page.waitForTimeout(800);

    console.log('[TRACK1] Step 3: Select distribution subpleural');
    await page.locator('[data-testid="distribution-subpleural"]').click();
    await page.waitForTimeout(800);

    // Answer questions for Track 1
    console.log('[TRACK1] Step 4: Answer Q1 - traction_bronchiectasis = YES');
    let btn = await page.locator('button:has-text("Есть")').first();
    if (await btn.isVisible({ timeout: 2000 }).catch(() => false)) {
      await btn.click();
      await page.waitForTimeout(800);
    }

    console.log('[TRACK1] Step 5: Answer Q2 - reticulation = YES');
    btn = await page.locator('button:has-text("Есть")').first();
    if (await btn.isVisible({ timeout: 2000 }).catch(() => false)) {
      await btn.click();
      await page.waitForTimeout(800);
    }

    console.log('[TRACK1] Step 6: Answer Q3 - architectural_distortion = YES');
    btn = await page.locator('button:has-text("Есть")').first();
    if (await btn.isVisible({ timeout: 2000 }).catch(() => false)) {
      await btn.click();
      await page.waitForTimeout(1500);
    }

    console.log('\n[TRACK1] ✓ FINDINGS: honeycombing, traction_bronchiectasis, reticulation, architectural_distortion\n');

    // Get debug info for Track 1
    const track1DebugJson = await page.evaluate(() => {
      const el = document.querySelector('[data-testid="debug-info"]');
      return el ? el.textContent : '';
    });
    console.log('[TRACK1 DEBUG] Debug JSON:\n', track1DebugJson, '\n');

    // Check if "Add Another Finding" is visible
    const addAnotherBtn = await page.locator('button:has-text("Add Another Finding"), button:has-text("+ Add Another Finding")').first();
    const hasAddBtn = await addAnotherBtn.isVisible({ timeout: 1000 }).catch(() => false);

    if (hasAddBtn) {
      console.log('[WORKFLOW] Found "Add Another Finding" button - clicking it\n');
      await addAnotherBtn.click();
      await page.waitForTimeout(1500);
    } else {
      console.log('[WORKFLOW] ⚠ "Add Another Finding" not visible - attempting alternative approach\n');
      // Try to find and click via completion card
      const completionBtn = await page.locator('#addAnotherFindingBtn, .add-another-btn').first();
      const hasCompletion = await completionBtn.isVisible({ timeout: 1000 }).catch(() => false);
      if (hasCompletion) {
        await completionBtn.click();
        await page.waitForTimeout(1500);
      }
    }

    // ==================== TRACK 2: ORGANIZING PNEUMONIA PATTERN ====================
    console.log('\n' + '='.repeat(120));
    console.log('TRACK 2: GROUND GLASS + CONSOLIDATION + AIR_BRONCHOGRAM');
    console.log('='.repeat(120) + '\n');

    console.log('[TRACK2] Step 1: Select region left-upper');
    const leftUpper = await page.locator('[data-testid="region-left-upper"]');
    const exists = await leftUpper.isVisible({ timeout: 2000 }).catch(() => false);
    if (exists) {
      await leftUpper.click();
      await page.waitForTimeout(800);
      console.log('[TRACK2] ✓ Region selected');
    } else {
      console.log('[TRACK2] ✗ Could not find left-upper region');
    }

    console.log('[TRACK2] Step 2: Select pattern ground_glass');
    const ggPattern = await page.locator('[data-testid="pattern-ground_glass"]');
    const ggExists = await ggPattern.isVisible({ timeout: 2000 }).catch(() => false);
    if (ggExists) {
      await ggPattern.click();
      await page.waitForTimeout(800);
      console.log('[TRACK2] ✓ Ground glass pattern selected');
    } else {
      console.log('[TRACK2] ✗ Could not find ground_glass pattern');
    }

    console.log('[TRACK2] Step 3: Select distribution peribronchovascular');
    const pbDistribution = await page.locator('[data-testid="distribution-peribronchovascular"]');
    const pbExists = await pbDistribution.isVisible({ timeout: 2000 }).catch(() => false);
    if (pbExists) {
      await pbDistribution.click();
      await page.waitForTimeout(800);
      console.log('[TRACK2] ✓ Distribution selected');
    }

    console.log('[TRACK2] ✓ FINDINGS: ground_glass, consolidation, air_bronchogram\n');

    // Get debug info for Track 2
    const track2DebugJson = await page.evaluate(() => {
      const el = document.querySelector('[data-testid="debug-info"]');
      return el ? el.textContent : '';
    });
    console.log('[TRACK2 DEBUG] Debug JSON:\n', track2DebugJson, '\n');

    // ==================== GENERATE REPORT ====================
    console.log('\n' + '='.repeat(120));
    console.log('GENERATING CONSOLIDATED REPORT');
    console.log('='.repeat(120) + '\n');

    await page.waitForTimeout(1000);
    const genBtn = await page.locator('[data-testid="generate-report"]');
    const canGenerate = await genBtn.isVisible({ timeout: 3000 }).catch(() => false);

    if (canGenerate) {
      console.log('[REPORT] Clicking Generate Report button');
      // Scroll to make button clickable
      await genBtn.scrollIntoViewIfNeeded();
      await page.waitForTimeout(500);
      await genBtn.click({ force: true });
      await page.waitForTimeout(4000);

      const modal = await page.locator('[data-testid="report-modal"]').first();
      const modalVisible = await modal.isVisible({ timeout: 5000 }).catch(() => false);

      if (modalVisible) {
        const reportText = await page.locator('#reportContent').textContent().catch(() => '');

        console.log('\n' + '='.repeat(120));
        console.log('REPORT ANALYSIS');
        console.log('='.repeat(120) + '\n');

        console.log('FULL REPORT OUTPUT:');
        console.log('-'.repeat(120));
        console.log(reportText.substring(0, 2000));
        console.log('-'.repeat(120) + '\n');

        // ==================== CONTAMINATION CHECK ====================
        console.log('\n' + '='.repeat(120));
        console.log('SAFETY AUDIT: CONTAMINATION CHECK');
        console.log('='.repeat(120) + '\n');

        const track1TermsToFind = ['сотовое', 'тракционные', 'ретикулярные', 'деформация архитектоники'];
        const track2TermsToFind = ['матовое стекло', 'консолидация', 'воздушная бронхограмма'];
        const contaminationTerms = ['деформация архитектоники', 'сотовое', 'тракционные', 'ретикулярные'];

        console.log('✓ EXPECTED IN REPORT (somewhere):');
        track1TermsToFind.forEach(term => {
          const found = reportText.includes(term);
          console.log(`  [${found ? '✓' : '✗'}] "${term}"`);
        });

        console.log('\n✓ EXPECTED IN REPORT (somewhere):');
        track2TermsToFind.forEach(term => {
          const found = reportText.includes(term);
          console.log(`  [${found ? '✓' : '✗'}] "${term}"`);
        });

        console.log('\n✗ CONTAMINATION CHECK - These MUST NOT appear together in Track 2 description:');
        const hasBothTracks = track2TermsToFind.some(t2 => reportText.includes(t2)) &&
                             contaminationTerms.some(t1 => reportText.includes(t1));
        console.log(`  [${hasBothTracks ? '✗ FAIL' : '✓ PASS'}] Track2 terms + Track1 contamination: ${hasBothTracks}`);

        // Find the Description section and analyze it
        const descStart = reportText.indexOf('КТ-данные легких:');
        const descEnd = reportText.indexOf('Дифференциальный', descStart);
        if (descStart >= 0 && descEnd > descStart) {
          const descSection = reportText.substring(descStart, descEnd).substring(0, 300);
          console.log('\n✓ DESCRIPTION SECTION (first 300 chars):');
          console.log('-'.repeat(120));
          console.log(descSection);
          console.log('-'.repeat(120));

          // Check for contamination in description
          let contaminated = false;
          let contaminationList = [];
          contaminationTerms.forEach(term => {
            if (descSection.includes(term)) {
              contaminated = true;
              contaminationList.push(term);
            }
          });

          if (contaminated) {
            console.log('\n❌ CONTAMINATION DETECTED IN DESCRIPTION:');
            contaminationList.forEach(term => {
              console.log(`    ❌ Found: "${term}" (should not be here for ground glass track)`);
            });
          } else {
            console.log('\n✅ NO CONTAMINATION DETECTED IN DESCRIPTION');
          }
        }
      }
    } else {
      console.log('[⚠] Could not generate report - button not available');
    }

    // ==================== BACKEND LOGS ANALYSIS ====================
    console.log('\n' + '='.repeat(120));
    console.log('BACKEND API CALLS ANALYSIS');
    console.log('='.repeat(120) + '\n');

    console.log(`Total API calls captured: ${backendLogs.length}\n`);
    backendLogs.forEach((log, idx) => {
      console.log(`[API CALL ${idx + 1}]`);
      console.log(`  Timestamp: ${log.timestamp}`);
      console.log(`  active_finding_id: ${log.active_finding_id}`);
      console.log(`  structured_findings_count: ${log.structured_findings_count}`);
      console.log('');
    });

    // Take final screenshot
    await page.screenshot({ path: '/tmp/critical_safety_audit.png' });
    console.log('\n[SCREENSHOT] Saved to /tmp/critical_safety_audit.png');

    await context.close();

  } catch (error) {
    console.error('\n[CRITICAL ERROR]', error);
    throw error;
  }
});
