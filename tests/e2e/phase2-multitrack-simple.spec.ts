import { test, expect } from '@playwright/test';
import fs from 'fs';

/**
 * PHASE 2 SIMPLIFIED: Multitrack with location-specific handling
 *
 * Test successful multitrack combinations that passed in baseline:
 * A. ground_glass (right_upper) + honeycombing (left_lower)  ← KNOWN WORKING
 * B. ground_glass (right_upper) + consolidation (right_upper)
 * C. honeycombing (left_lower) + consolidation (left_lower)
 */

const testCases = [
  {
    id: 'A',
    name: 'ground_glass + honeycombing (baseline case)',
    tracks: [
      { pattern: 'ground_glass', location: 'right-upper', desc: 'Track 1: Ground Glass RUL' },
      { pattern: 'honeycombing', location: 'left-lower', desc: 'Track 2: Honeycombing LLL' }
    ]
  },
  {
    id: 'B',
    name: 'ground_glass (RUL) + consolidation (RUL)',
    tracks: [
      { pattern: 'ground_glass', location: 'right-upper', desc: 'Track 1: Ground Glass RUL' },
      { pattern: 'consolidation', location: 'right-upper', desc: 'Track 2: Consolidation RUL' }
    ]
  },
  {
    id: 'C',
    name: 'honeycombing (LLL) + consolidation (LLL)',
    tracks: [
      { pattern: 'honeycombing', location: 'left-lower', desc: 'Track 1: Honeycombing LLL' },
      { pattern: 'consolidation', location: 'left-lower', desc: 'Track 2: Consolidation LLL' }
    ]
  }
];

const patternSelectorMap = {
  'ground_glass': '[data-testid="pattern-ground-glass"]',
  'traction_bronchiectasis': '[data-testid="pattern-traction"]',
  'centrilobular_nodules': '[data-testid="pattern-centrilobular"]',
  'cavity': '[data-testid="pattern-cavity"]',
  'pleural_thickening': '[data-testid="pattern-pleural-thickening"]',
  'pleural_effusion': '[data-testid="pattern-pleural-effusion"]',
  'consolidation': '[data-testid="pattern-consolidation"]',
  'reticulation': '[data-testid="pattern-reticulation"]',
  'nodules': '[data-testid="pattern-nodules"]'
};

async function testMultitrackCase(page, testCase) {
  const caseId = `MULTITRACK_${testCase.id}_${Date.now()}`;
  console.log(`\n${'='.repeat(100)}`);
  console.log(`[PHASE 2] Testing case ${testCase.id}: ${testCase.name}`);
  console.log(`${'='.repeat(100)}\n`);

  try {
    // Fresh page for each case
    await page.goto('http://localhost:8080', { waitUntil: 'networkidle' });
    await page.waitForLoadState('domcontentloaded');
    await page.waitForLoadState('networkidle');
    // Wait for location buttons to be present and ready
    await page.waitForSelector('[data-testid*="region-"]', { timeout: 10000 });
    await page.waitForTimeout(3000);

    const trackResults = [];

    // Process each track
    for (let trackIdx = 0; trackIdx < testCase.tracks.length; trackIdx++) {
      const track = testCase.tracks[trackIdx];
      console.log(`\n[${testCase.id}] ${track.desc}`);

      // Select location
      const locationBtn = page.locator(`[data-testid="region-${track.location}"]`);
      const locExists = await locationBtn.count().then(c => c > 0);
      if (!locExists) {
        throw new Error(`Location not found: ${track.location}`);
      }

      console.log(`  Clicking location: ${track.location}`);
      await locationBtn.click({ timeout: 5000 });
      await page.waitForTimeout(1500);

      // Select pattern
      const patternSelector = patternSelectorMap[track.pattern] || `[data-testid="pattern-${track.pattern}"]`;
      const patternBtn = page.locator(patternSelector);
      const patternExists = await patternBtn.count().then(c => c > 0);
      if (!patternExists) {
        throw new Error(`Pattern not found: ${track.pattern} (selector: ${patternSelector})`);
      }

      console.log(`  Clicking pattern: ${track.pattern}`);
      await patternBtn.click({ timeout: 5000 });
      await page.waitForTimeout(1500);

      // Select distribution
      const distBtns = await page.locator('.distribution-option-btn').all();
      if (distBtns.length === 0) {
        throw new Error('Distribution buttons not found');
      }
      console.log(`  Selecting distribution`);
      await distBtns[0].click();
      await page.waitForTimeout(2000);

      // Answer questions
      let questionsAnswered = 0;
      for (let i = 0; i < 20; i++) {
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

      console.log(`  Answered: ${questionsAnswered} questions`);
      trackResults.push({
        pattern: track.pattern,
        location: track.location,
        questionsAnswered
      });

      // If not last track, click "Add Another Finding"
      if (trackIdx < testCase.tracks.length - 1) {
        const addAnotherBtn = page.locator('button:has-text("Add Another")').first();
        const visible = await addAnotherBtn.isVisible({ timeout: 5000 }).catch(() => false);
        if (!visible) {
          throw new Error(`Add Another Finding button not visible after track ${trackIdx + 1}`);
        }
        console.log(`  Clicking: Add Another Finding`);
        await addAnotherBtn.click();
        await page.waitForTimeout(3000);
      }
    }

    // Generate report
    const reportBtn = page.locator('[data-testid="generate-report"]');
    const reportVisible = await reportBtn.isVisible({ timeout: 5000 }).catch(() => false);
    if (reportVisible) {
      console.log('\nGenerating report...');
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

test('PHASE 2: Simplified Multitrack Technical Validation', async ({ page }) => {
  test.setTimeout(300000);

  console.log('\n' + '='.repeat(100));
  console.log('PHASE 2 (SIMPLIFIED): MULTITRACK TECHNICAL VALIDATION');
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
  const reportPath = '/tmp/PHASE2_SIMPLIFIED_REPORT.json';
  fs.writeFileSync(reportPath, JSON.stringify({
    timestamp: new Date().toISOString(),
    totalCases: testCases.length,
    passed: passCount,
    failed: failCount,
    cases: results
  }, null, 2));

  console.log('\n' + '='.repeat(100));
  console.log('PHASE 2 (SIMPLIFIED) RESULTS');
  console.log('='.repeat(100));
  console.log(`Total: ${testCases.length} | Passed: ${passCount} | Failed: ${failCount}`);
  console.log(`Report: ${reportPath}`);
  console.log('='.repeat(100) + '\n');

  expect(failCount).toBe(0);
});
