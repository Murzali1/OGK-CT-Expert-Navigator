import { test, expect } from '@playwright/test';
import fs from 'fs';

/**
 * PHASE 2: MULTITRACK TECHNICAL VALIDATION
 *
 * Tests pattern combinations with 2, 3, 4, 5 findings
 *
 * Required combinations:
 * A. ground_glass + honeycombing
 * B. ground_glass + consolidation
 * C. reticulation + honeycombing
 * D. nodules + cavitation
 * E. pleural_effusion + consolidation
 * F. ground_glass + honeycombing + pleural_effusion (3-track)
 * G. ground_glass + consolidation + nodules + cavitation (4-track)
 * H. ground_glass + honeycombing + reticulation + nodules + pleural_effusion (5-track)
 */

const testCases = [
  {
    id: 'A',
    name: 'ground_glass + honeycombing',
    tracks: [
      { pattern: 'ground_glass', location: 'right_upper' },
      { pattern: 'honeycombing', location: 'left_lower' }
    ]
  },
  {
    id: 'B',
    name: 'ground_glass + consolidation',
    tracks: [
      { pattern: 'ground_glass', location: 'right_upper' },
      { pattern: 'consolidation', location: 'left_lower' }
    ]
  },
  {
    id: 'C',
    name: 'reticulation + honeycombing',
    tracks: [
      { pattern: 'reticulation', location: 'right_upper' },
      { pattern: 'honeycombing', location: 'left_lower' }
    ]
  },
  {
    id: 'D',
    name: 'nodules + cavitation',
    tracks: [
      { pattern: 'nodules', location: 'right_upper' },
      { pattern: 'cavitation', location: 'left_lower' }
    ]
  },
  {
    id: 'E',
    name: 'pleural_effusion + consolidation',
    tracks: [
      { pattern: 'pleural_effusion', location: 'right_upper' },
      { pattern: 'consolidation', location: 'left_lower' }
    ]
  },
  {
    id: 'F',
    name: 'ground_glass + honeycombing + pleural_effusion (3-track)',
    tracks: [
      { pattern: 'ground_glass', location: 'right_upper' },
      { pattern: 'honeycombing', location: 'left_lower' },
      { pattern: 'pleural_effusion', location: 'right_lower' }
    ]
  },
  {
    id: 'G',
    name: 'ground_glass + consolidation + nodules + cavitation (4-track)',
    tracks: [
      { pattern: 'ground_glass', location: 'right_upper' },
      { pattern: 'consolidation', location: 'left_lower' },
      { pattern: 'nodules', location: 'right_lower' },
      { pattern: 'cavitation', location: 'left_upper' }
    ]
  },
  {
    id: 'H',
    name: 'ground_glass + honeycombing + reticulation + nodules + pleural_effusion (5-track)',
    tracks: [
      { pattern: 'ground_glass', location: 'right_upper' },
      { pattern: 'honeycombing', location: 'left_lower' },
      { pattern: 'reticulation', location: 'right_lower' },
      { pattern: 'nodules', location: 'left_upper' },
      { pattern: 'pleural_effusion', location: 'right_middle' }
    ]
  }
];

async function testMultitrackCase(page, testCase) {
  const caseId = `MULTITRACK_${testCase.id}_${Date.now()}`;
  console.log(`\n${'='.repeat(100)}`);
  console.log(`[PHASE 2] Testing case ${testCase.id}: ${testCase.name}`);
  console.log(`${'='.repeat(100)}\n`);

  try {
    // Navigate to fresh app
    await page.goto('http://localhost:8080', { waitUntil: 'networkidle' });
    await page.waitForLoadState('domcontentloaded');
    await page.waitForTimeout(2000);

    const trackResults = [];

    // Process each track
    for (let trackIdx = 0; trackIdx < testCase.tracks.length; trackIdx++) {
      const track = testCase.tracks[trackIdx];
      console.log(`\n[${testCase.id}] TRACK ${trackIdx + 1}/${testCase.tracks.length}: ${track.pattern} (${track.location})`);

      // Select location - try multiple times if not immediately visible
      const locationBtn = page.locator(`[data-testid="region-${track.location}"]`);
      let clicked = false;

      // Try with isVisible first
      try {
        if (await locationBtn.isVisible({ timeout: 3000 }).catch(() => false)) {
          await locationBtn.click();
          clicked = true;
        }
      } catch (e) {
        // If isVisible fails, try clicking anyway (might be off-screen but clickable)
        try {
          await locationBtn.click({ force: true, timeout: 5000 });
          clicked = true;
        } catch (clickErr) {
          const availLocs = await page.locator('[data-testid*="region-"]').all();
          throw new Error(`Cannot click location ${track.location}: ${clickErr.message} (available buttons: ${availLocs.length})`);
        }
      }

      if (!clicked) {
        throw new Error(`Failed to click location: ${track.location}`);
      }

      await page.waitForTimeout(1500);

      // Select pattern with selector mapping for hyphenated names
      let patternSelector = `[data-testid="pattern-${track.pattern}"]`;
      const selectorMap = {
        'ground_glass': '[data-testid="pattern-ground-glass"]',
        'traction_bronchiectasis': '[data-testid="pattern-traction"]',
        'centrilobular_nodules': '[data-testid="pattern-centrilobular"]',
        'cavity': '[data-testid="pattern-cavity"]',
        'pleural_thickening': '[data-testid="pattern-pleural-thickening"]',
        'pleural_effusion': '[data-testid="pattern-pleural-effusion"]'
      };

      if (selectorMap[track.pattern]) {
        patternSelector = selectorMap[track.pattern];
      }

      const patternBtn = page.locator(patternSelector);
      if (!await patternBtn.isVisible({ timeout: 5000 }).catch(() => false)) {
        throw new Error(`Pattern button not found: ${track.pattern} (selector: ${patternSelector})`);
      }
      await patternBtn.click();
      await page.waitForTimeout(1500);

      // Select distribution
      const distBtns = await page.locator('.distribution-option-btn').all();
      if (distBtns.length === 0) {
        throw new Error('Distribution buttons not found');
      }
      await distBtns[0].click();
      await page.waitForTimeout(2000);

      // Answer questions
      let questionsAnswered = 0;
      for (let i = 0; i < 15; i++) {
        const analysisComplete = await page.locator('#analysisCompleteSection').isVisible().catch(() => false);
        if (analysisComplete) {
          break;
        }

        const answerBtns = await page.locator('[data-testid*="answer-"]').all();
        if (answerBtns.length === 0) {
          break;
        }

        questionsAnswered++;
        try {
          await answerBtns[0].click({ timeout: 5000 });
          await page.waitForTimeout(1500);
        } catch (e) {
          break;
        }
      }

      console.log(`[${testCase.id}] Track ${trackIdx + 1} answered ${questionsAnswered} questions`);
      trackResults.push({
        track: `${track.pattern}/${track.location}`,
        questionsAnswered,
        completed: true
      });

      // If not last track, click "Add Another Finding"
      if (trackIdx < testCase.tracks.length - 1) {
        const addAnotherBtn = page.locator('button:has-text("Add Another")').first();
        const visible = await addAnotherBtn.isVisible({ timeout: 5000 }).catch(() => false);
        if (!visible) {
          throw new Error(`Add Another Finding button not visible after track ${trackIdx + 1}`);
        }
        console.log(`[${testCase.id}] Clicking Add Another Finding`);
        await addAnotherBtn.click();
        // Wait for UI to reset and location buttons to become visible
        await page.waitForTimeout(3000);
        // Explicitly wait for location buttons to be visible
        const locBtns = page.locator('[data-testid*="region-"]');
        await locBtns.first().waitFor({ state: 'visible', timeout: 10000 }).catch(() => {});
        await page.waitForTimeout(1000);
      }
    }

    // Generate final report
    const reportBtn = page.locator('[data-testid="generate-report"]');
    const reportVisible = await reportBtn.isVisible({ timeout: 5000 }).catch(() => false);
    if (reportVisible) {
      await reportBtn.click();
      await page.waitForTimeout(4000);
    }

    // Capture final state
    await page.screenshot({ path: `/tmp/${caseId}_final.png` });

    console.log(`\n[${testCase.id}] ✅ CASE PASSED`);

    return {
      caseId: testCase.id,
      name: testCase.name,
      status: 'PASS',
      trackCount: testCase.tracks.length,
      tracks: trackResults,
      screenshotPath: `/tmp/${caseId}_final.png`
    };

  } catch (error) {
    console.error(`\n[${testCase.id}] ❌ CASE FAILED: ${error.message}`);

    await page.screenshot({ path: `/tmp/${caseId}_error.png` }).catch(() => {});

    return {
      caseId: testCase.id,
      name: testCase.name,
      status: 'FAIL',
      error: error.message,
      screenshotPath: `/tmp/${caseId}_error.png`
    };
  }
}

test('PHASE 2: Multitrack Technical Validation - All Combinations', async ({ page }) => {
  test.setTimeout(900000); // 15 minutes

  console.log('\n' + '='.repeat(100));
  console.log('PHASE 2: MULTITRACK TECHNICAL VALIDATION');
  console.log('='.repeat(100));

  const results = [];
  let passCount = 0;
  let failCount = 0;

  for (const testCase of testCases) {
    const result = await testMultitrackCase(page, testCase);
    results.push(result);

    if (result.status === 'PASS') {
      passCount++;
    } else {
      failCount++;
    }

    await page.waitForTimeout(3000);
  }

  // Write results
  const reportPath = '/tmp/PHASE2_VALIDATION_REPORT.json';
  fs.writeFileSync(reportPath, JSON.stringify({
    timestamp: new Date().toISOString(),
    totalCases: testCases.length,
    passed: passCount,
    failed: failCount,
    cases: results
  }, null, 2));

  console.log('\n' + '='.repeat(100));
  console.log('PHASE 2 RESULTS SUMMARY');
  console.log('='.repeat(100));
  console.log(`Total: ${testCases.length} | Passed: ${passCount} | Failed: ${failCount}`);
  console.log(`Report saved to: ${reportPath}`);
  console.log('='.repeat(100) + '\n');

  expect(failCount).toBe(0);
});
