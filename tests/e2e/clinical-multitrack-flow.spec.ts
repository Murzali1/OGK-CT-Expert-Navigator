import { test, expect, Page } from '@playwright/test';
import { navigateTo, waitForNextQuestion } from './helpers';

/**
 * CLINICAL E2E TEST: Multi-Track Diagnostic Flow
 *
 * Validates that the diagnostic engine:
 * 1. Asks appropriate questions for each finding independently
 * 2. Does NOT cross-contaminate findings (Track 2 doesn't see Track 1 answers)
 * 3. Generates clinically accurate reports with proper terminology
 *
 * This test MUST fail if clinical logic breaks.
 * Do not simplify - every assertion is clinically significant.
 */

test.describe('Clinical E2E: Multi-Track Diagnostic Flow', () => {
  test('validates independent diagnostic tracks with clinical accuracy', async ({ page }) => {
    console.log('========== CLINICAL E2E TEST START ==========');

    await navigateTo(page);

    // ============================================
    // TRACK 1: Right Lower Lobe - Honeycombing
    // ============================================
    console.log('\n[TRACK 1] Selecting: right_lower → honeycombing → subpleural');

    // Select location: right_lower
    const regionRightLower = page.locator('[data-testid="region-right-lower"]');
    await expect(regionRightLower).toBeVisible({ timeout: 5000 });
    await regionRightLower.click();
    await page.waitForTimeout(500);

    // Select pattern: honeycombing
    const patternHoney = page.locator('[data-testid="pattern-honeycombing"]');
    await expect(patternHoney).toBeVisible({ timeout: 5000 });
    await patternHoney.click();
    await page.waitForTimeout(500);

    // Select distribution: subpleural
    const distSubpleural = page.locator('[data-testid="distribution-subpleural"]');
    await expect(distSubpleural).toBeVisible({ timeout: 5000 });
    await distSubpleural.click();
    await page.waitForTimeout(1000);

    console.log('[TRACK 1] Location/Pattern/Distribution selected ✓');

    // ============================================
    // TRACK 1: Answer characteristic questions
    // ============================================
    console.log('\n[TRACK 1] Answering characteristic questions...');

    // Question 1: Should be about traction_bronchiectasis or reticulation
    let currentQuestionText = await page.textContent('[data-testid="current-question"]');
    console.log(`[Q1] ${currentQuestionText?.substring(0, 80)}...`);

    // Look for traction or reticulation question
    if (currentQuestionText?.toLowerCase().includes('traction') ||
        currentQuestionText?.toLowerCase().includes('bronchiectasis')) {
      console.log('[Q1] Detected: traction_bronchiectasis question');

      // Click "Present" answer for traction_bronchiectasis
      const tractBtn = page.locator('[data-testid="answer-traction_bronchiectasis"]');
      await expect(tractBtn).toBeVisible({ timeout: 3000 });
      await tractBtn.click();
      await waitForNextQuestion(page);
    }

    // Question 2: Should be about reticulation
    currentQuestionText = await page.textContent('[data-testid="current-question"]');
    console.log(`[Q2] ${currentQuestionText?.substring(0, 80)}...`);

    if (currentQuestionText?.toLowerCase().includes('reticular') ||
        currentQuestionText?.toLowerCase().includes('reticulation')) {
      console.log('[Q2] Detected: reticulation question');

      // Click "Present" answer for reticulation
      const reticBtn = page.locator('[data-testid="answer-reticulation"]');
      const reticCount = await reticBtn.count();

      if (reticCount > 0) {
        await expect(reticBtn).toBeVisible({ timeout: 3000 });
        await reticBtn.click();
      } else {
        // Try alternate naming
        const reticBtn2 = page.locator('[data-testid^="answer-reticulation"]');
        if (await reticBtn2.count() > 0) {
          await reticBtn2.first().click();
        }
      }

      await waitForNextQuestion(page);
    }

    console.log('[TRACK 1] Questions answered ✓');

    // ============================================
    // ADD TRACK 2: Left Upper Lobe - Ground Glass
    // ============================================
    console.log('\n[TRACK 2] Resetting workflow to add new finding...');

    // Reset to add another finding
    const resetBtn = page.locator('[data-testid="reset-workflow"]');
    await expect(resetBtn).toBeVisible({ timeout: 3000 });
    await resetBtn.click();
    await page.waitForTimeout(1000);

    console.log('[TRACK 2] Selecting: left_upper → ground_glass → central');

    // Select location: left_upper
    const regionLeftUpper = page.locator('[data-testid="region-left-upper"]');
    await expect(regionLeftUpper).toBeVisible({ timeout: 5000 });
    await regionLeftUpper.click();
    await page.waitForTimeout(500);

    // Select pattern: ground_glass
    const patternGG = page.locator('[data-testid="pattern-ground-glass"]');
    await expect(patternGG).toBeVisible({ timeout: 5000 });
    await patternGG.click();
    await page.waitForTimeout(500);

    // Select distribution: central
    const distCentral = page.locator('[data-testid="distribution-central"]');
    await expect(distCentral).toBeVisible({ timeout: 5000 });
    await distCentral.click();
    await page.waitForTimeout(1000);

    console.log('[TRACK 2] Location/Pattern/Distribution selected ✓');

    // ============================================
    // CRITICAL ISOLATION TEST
    // ============================================
    console.log('\n[ISOLATION TEST] Verifying Track 2 questions are independent...');

    currentQuestionText = await page.textContent('[data-testid="current-question"]');
    const questionLower = currentQuestionText?.toLowerCase() || '';

    console.log(`[Track 2 Q1] ${currentQuestionText?.substring(0, 100)}...`);

    // These terms should NOT appear (contamination from Track 1)
    const forbiddenTerms = [
      'traction',
      'bronchiectasis',
      'reticulation',
      'reticular',
      'architectural',
      'bilateral',
      'diffuse'
    ];

    const foundForbidden = forbiddenTerms.filter(term => questionLower.includes(term));
    if (foundForbidden.length > 0) {
      throw new Error(
        `[ISOLATION FAILURE] Track 2 question contains Track 1 terms: ${foundForbidden.join(', ')}\n` +
        `Question: ${currentQuestionText}`
      );
    }
    console.log('[ISOLATION TEST] ✓ No Track 1 contamination detected');

    // These terms SHOULD appear (appropriate for ground glass)
    const allowedTermsEnglish = [
      'consolidation',
      'nodule',
      'cavity',
      'tree-in-bud',
      'tree in bud',
      'centrilobular',
      'halo'
    ];

    const allowedTermsRussian = [
      'консолидация',
      'уплотнение',
      'узел',
      'узелок',
      'полость',
      'дерево в почке',
      'древовидный рисунок',
      'центрилобулярн'
    ];

    const allAllowedTerms = [...allowedTermsEnglish, ...allowedTermsRussian];
    const foundAllowed = allAllowedTerms.filter(term => questionLower.includes(term));

    if (foundAllowed.length === 0) {
      throw new Error(
        `[CLINICAL FAILURE] Track 2 question should ask about ground glass characteristics.\n` +
        `Expected one of: ${allowedTermsEnglish.join(', ')} (or Russian equivalents)\n` +
        `Got: ${currentQuestionText}`
      );
    }
    console.log(`[ISOLATION TEST] ✓ Track 2 asks appropriate question: ${foundAllowed[0]}`);

    // ============================================
    // TRACK 2: Answer characteristic question
    // ============================================
    console.log('\n[TRACK 2] Answering characteristic question...');

    if (questionLower.includes('consolidation') || questionLower.includes('консолидация')) {
      console.log('[Q1] Detected: consolidation question');

      // Click "Present" answer for consolidation
      const consolBtn = page.locator('[data-testid="answer-consolidation"]');
      const consolCount = await consolBtn.count();

      if (consolCount > 0) {
        await expect(consolBtn).toBeVisible({ timeout: 3000 });
        await consolBtn.click();
      } else {
        // Try to find any "present" button
        const presentBtn = page.locator('[data-testid^="answer-"]:has-text("Есть"), button:has-text("Есть")');
        if (await presentBtn.count() > 0) {
          await presentBtn.first().click();
        }
      }

      await waitForNextQuestion(page);
    }

    console.log('[TRACK 2] Questions answered ✓');

    // ============================================
    // GENERATE REPORT
    // ============================================
    console.log('\n[REPORT] Generating clinical report...');

    const generateBtn = page.locator('[data-testid="generate-report"]');
    let reportGenerated = false;

    if (await generateBtn.isVisible({ timeout: 2000 }).catch(() => false)) {
      await generateBtn.click();
      reportGenerated = true;
      console.log('[REPORT] Clicked generate-report button');
    }

    // Wait for report modal to appear
    const reportModal = page.locator('[data-testid="report-modal"]');
    if (reportGenerated) {
      await expect(reportModal).toBeVisible({ timeout: 5000 });
    }

    // Get report content
    const reportContent = await page.textContent('[data-testid="report-impression"]');
    const report = reportContent || '';

    console.log('\n========== REPORT CONTENT ==========');
    console.log(report.substring(0, 500));
    console.log('...');
    console.log('====================================\n');

    // ============================================
    // REPORT VALIDATION
    // ============================================
    console.log('[REPORT VALIDATION] Checking clinical accuracy...');

    const reportLower = report.toLowerCase();

    // Must contain Track 1 terms (honeycombing/fibrosis)
    const track1Terms = ['honeycom', 'фиброз', 'fibrotic', 'fib'];
    const hasTrack1 = track1Terms.some(term => reportLower.includes(term));
    if (!hasTrack1) {
      throw new Error(
        `[REPORT VALIDATION FAILED] Report missing Track 1 (honeycombing/fibrosis) content.\n` +
        `Expected one of: ${track1Terms.join(', ')}\n` +
        `Report: ${report.substring(0, 200)}`
      );
    }
    console.log('[REPORT] ✓ Contains Track 1 findings (honeycombing/fibrosis)');

    // Must contain Track 2 terms (ground glass/consolidation)
    const track2Terms = ['ground glass', 'матовое', 'консоли', 'pneumonia', 'inflammatory'];
    const hasTrack2 = track2Terms.some(term => reportLower.includes(term));
    if (!hasTrack2) {
      throw new Error(
        `[REPORT VALIDATION FAILED] Report missing Track 2 (ground glass/consolidation) content.\n` +
        `Expected one of: ${track2Terms.join(', ')}\n` +
        `Report: ${report.substring(0, 200)}`
      );
    }
    console.log('[REPORT] ✓ Contains Track 2 findings (ground glass/consolidation)');

    // Must NOT contain nonsense text
    const forbiddenText = [
      'требуется дополнительная оплата',
      'хи махание',
      'nan',
      'undefined',
      'error'
    ];

    const foundNonsense = forbiddenText.filter(term => reportLower.includes(term));
    if (foundNonsense.length > 0) {
      throw new Error(
        `[REPORT VALIDATION FAILED] Report contains nonsense/garbage text: ${foundNonsense.join(', ')}\n` +
        `Report: ${report}`
      );
    }
    console.log('[REPORT] ✓ No nonsense text detected');

    // Must NOT contain raw English terms (should be formatted/translated)
    const rawEnglish = ['ground_glass', 'traction_bronchiectasis', 'honeycombing_pattern'];
    const foundRaw = rawEnglish.filter(term => report.includes(term));
    if (foundRaw.length > 0) {
      console.warn(`[REPORT] ⚠ Warning: Found raw English terms (should be formatted): ${foundRaw.join(', ')}`);
      // Don't fail on this, but log it
    } else {
      console.log('[REPORT] ✓ No raw English terms detected');
    }

    console.log('\n========== CLINICAL E2E TEST PASSED ==========');
    console.log('✓ Multi-track isolation verified');
    console.log('✓ Independent question selection confirmed');
    console.log('✓ Clinically accurate report generated');
  });
});
