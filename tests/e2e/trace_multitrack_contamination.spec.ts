import { test } from '@playwright/test';

test('MULTITRACK CONTAMINATION TRACE: Real Doctor Case', async ({ browser }) => {
  const context = await browser.newContext();
  const page = await context.newPage();

  console.log('\n' + '='.repeat(100));
  console.log('CRITICAL MULTITRACK CONTAMINATION INVESTIGATION');
  console.log('='.repeat(100) + '\n');

  // Intercept API calls to capture exact builder inputs
  const apiCalls: any[] = [];

  page.on('response', async (response) => {
    if (response.url().includes('/analyze') || response.url().includes('/report')) {
      try {
        const json = await response.json();
        apiCalls.push({
          url: response.url(),
          status: response.status(),
          body: json
        });
      } catch (e) {
        // ignore
      }
    }
  });

  try {
    console.log('[NAVIGATE] Opening http://localhost:8080');
    await page.goto('http://localhost:8080', { waitUntil: 'networkidle' });
    await page.waitForTimeout(1000);

    // ==================== TRACK 1: HONEYCOMBING ====================
    console.log('\n' + '='.repeat(100));
    console.log('TRACK 1: HONEYCOMBING + TRACTION + RETICULATION + ARCH_DISTORTION');
    console.log('='.repeat(100) + '\n');

    console.log('[TRACK 1] Selecting region: right-lower');
    await page.locator('[data-testid="region-right-lower"]').click();
    await page.waitForTimeout(500);

    console.log('[TRACK 1] Selecting pattern: honeycombing');
    await page.locator('[data-testid="pattern-honeycombing"]').click();
    await page.waitForTimeout(500);

    console.log('[TRACK 1] Selecting distribution: subpleural');
    await page.locator('[data-testid="distribution-subpleural"]').click();
    await page.waitForTimeout(500);

    // Answer questions for UIP pattern
    console.log('[TRACK 1] Answering Q1: traction_bronchiectasis = YES');
    let btn = await page.locator('button:has-text("Есть")').first();
    if (await btn.isVisible({ timeout: 2000 }).catch(() => false)) {
      await btn.click();
      await page.waitForTimeout(500);
    }

    console.log('[TRACK 1] Answering Q2: reticulation = YES');
    btn = await page.locator('button:has-text("Есть")').first();
    if (await btn.isVisible({ timeout: 2000 }).catch(() => false)) {
      await btn.click();
      await page.waitForTimeout(500);
    }

    console.log('[TRACK 1] Answering Q3: architectural_distortion = YES');
    btn = await page.locator('button:has-text("Есть")').first();
    if (await btn.isVisible({ timeout: 2000 }).catch(() => false)) {
      await btn.click();
      await page.waitForTimeout(500);
    }

    console.log('[TRACK 1] FINDINGS: honeycombing, traction_bronchiectasis, reticulation, architectural_distortion');
    console.log('[TRACK 1] Marking Track 1 as complete...\n');

    // Mark Track 1 as complete
    const markCompleteBtn = await page.locator('#markCompleteBtn');
    if (await markCompleteBtn.isVisible({ timeout: 2000 }).catch(() => false)) {
      await markCompleteBtn.click();
      await page.waitForTimeout(1000);
      console.log('[TRACK 1] ✓ Marked complete\n');
    }

    // Click "Add Another Finding" button to start Track 2
    console.log('[MULTITRACK] Clicking "Add Another Finding" button...');
    const addAnotherBtn = await page.locator('#addAnotherFindingBtn');
    if (await addAnotherBtn.isVisible({ timeout: 2000 }).catch(() => false)) {
      await addAnotherBtn.click();
      await page.waitForTimeout(1000);
      console.log('[MULTITRACK] ✓ Ready to add Track 2\n');
    } else {
      console.log('[MULTITRACK] ⚠ "Add Another Finding" button not found\n');
    }

    // ==================== TRACK 2: GROUND GLASS + CONSOLIDATION ====================
    console.log('\n' + '='.repeat(100));
    console.log('TRACK 2: GROUND GLASS + CONSOLIDATION + AIR_BRONCHOGRAM');
    console.log('='.repeat(100) + '\n');

    console.log('[TRACK 2] Selecting region: left-upper');
    await page.locator('[data-testid="region-left-upper"]').click();
    await page.waitForTimeout(500);

    console.log('[TRACK 2] Selecting pattern: ground_glass');
    const patBtn = await page.locator('[data-testid="pattern-ground_glass"]');
    if (await patBtn.isVisible({ timeout: 2000 }).catch(() => false)) {
      await patBtn.click();
      await page.waitForTimeout(500);
    }

    console.log('[TRACK 2] Selecting distribution: peribronchovascular');
    const distBtn = await page.locator('[data-testid="distribution-peribronchovascular"]');
    if (await distBtn.isVisible({ timeout: 2000 }).catch(() => false)) {
      await distBtn.click();
      await page.waitForTimeout(500);
    }

    console.log('[TRACK 2] FINDINGS: ground_glass, consolidation, air_bronchogram');
    console.log('[TRACK 2] Answering questions to complete Track 2...\n');

    // Answer at least one question for Track 2 to ensure it's recorded
    console.log('[TRACK 2] Answering Q1 for track 2');
    let qBtn2 = await page.locator('button:has-text("Есть")').first();
    if (await qBtn2.isVisible({ timeout: 2000 }).catch(() => false)) {
      await qBtn2.click();
      await page.waitForTimeout(500);
    }

    // ==================== GENERATE REPORT ====================
    console.log('\n' + '='.repeat(100));
    console.log('GENERATING REPORT');
    console.log('='.repeat(100) + '\n');

    const genBtn = await page.locator('[data-testid="generate-report"]');
    if (await genBtn.isVisible({ timeout: 3000 }).catch(() => false)) {
      console.log('[REPORT] Clicking Generate Report button');
      await genBtn.click();
      await page.waitForTimeout(3000);

      const modal = await page.locator('[data-testid="report-modal"]').first();
      if (await modal.isVisible({ timeout: 5000 }).catch(() => false)) {
        const reportText = await page.locator('#reportContent').textContent().catch(() => '');

        console.log('\n' + '='.repeat(100));
        console.log('REPORT OUTPUT');
        console.log('='.repeat(100) + '\n');
        console.log(reportText.substring(0, 1000));

        // ==================== CONTAMINATION CHECK ====================
        console.log('\n' + '='.repeat(100));
        console.log('CONTAMINATION ANALYSIS');
        console.log('='.repeat(100) + '\n');

        const track1Findings = ['сотовое', 'тракционные', 'ретикулярные', 'деформация архитектоники'];
        const track2Findings = ['матовое стекло', 'консолидация', 'воздушная бронхограмма'];

        console.log('TRACK 1 FINDINGS (should appear in Track 1 section):');
        track1Findings.forEach(f => {
          const hasIt = reportText.includes(f);
          console.log(`  [${hasIt ? '✓' : '✗'}] ${f}`);
        });

        console.log('\nTRACK 2 FINDINGS (should appear in Track 2 section):');
        track2Findings.forEach(f => {
          const hasIt = reportText.includes(f);
          console.log(`  [${hasIt ? '✓' : '✗'}] ${f}`);
        });

        // Check for contamination
        console.log('\n' + '-'.repeat(100));
        console.log('CONTAMINATION CHECK:');
        console.log('-'.repeat(100));

        // Find Track 2 section
        const lines = reportText.split('\n');
        let track2Start = -1;
        for (let i = 0; i < lines.length; i++) {
          if (lines[i].includes('левое') || lines[i].includes('верхней')) {
            track2Start = i;
            break;
          }
        }

        if (track2Start >= 0) {
          const track2Section = lines.slice(track2Start, track2Start + 10).join('\n');
          console.log('\nTRACK 2 DESCRIPTION SECTION:');
          console.log(track2Section);

          // Check if track 1 findings are in track 2 section
          console.log('\n✓✓✓ CONTAMINATION CHECK ✓✓✓');
          track1Findings.forEach(f => {
            if (track2Section.includes(f)) {
              console.log(`  ❌ CONTAMINATION FOUND: "${f}" appears in Track 2 description!`);
            }
          });
        }
      }
    }

    // ==================== API TRACE ====================
    console.log('\n' + '='.repeat(100));
    console.log('API CALLS TRACE');
    console.log('='.repeat(100) + '\n');

    apiCalls.forEach((call, idx) => {
      console.log(`\n[API CALL ${idx + 1}] ${call.url}`);
      console.log(`Status: ${call.status}`);
      if (call.body.findings) {
        console.log(`Findings: ${JSON.stringify(call.body.findings)}`);
      }
      if (call.body.structured_findings) {
        console.log(`Structured Findings Count: ${call.body.structured_findings.length}`);
        call.body.structured_findings.forEach((sf: any, i: number) => {
          console.log(`  [${i}] Pattern: ${sf.pattern}, Findings: ${JSON.stringify(sf.findings)}`);
        });
      }
    });

    await page.screenshot({ path: '/tmp/multitrack_report.png' });
    console.log('\n[SCREENSHOT] Saved to /tmp/multitrack_report.png');

    await context.close();

  } catch (error) {
    console.error('\n[ERROR]', error);
    throw error;
  }
});
