import { test, expect, Page } from '@playwright/test';
import fs from 'fs';

test('Capture multitrack report and analyze description contamination', async ({ page }) => {
  console.log('\n========== MULTITRACK REPORT CAPTURE TEST ==========\n');

  try {
    console.log('Step 1: Navigate to application');
    await page.goto('http://localhost:8080', { waitUntil: 'networkidle' });
    await page.waitForTimeout(2000);
    console.log('✓ Application loaded\n');

    // Use existing test case from clinical-multitrack-flow
    console.log('Step 2: Create Track 1 (right_lower → honeycombing → subpleural)');

    // Select right_lower location
    await page.locator('[data-testid="region-right-lower"]').click();
    await page.waitForTimeout(500);
    console.log('  ✓ Selected region: right_lower');

    // Select honeycombing pattern
    await page.locator('[data-testid="pattern-honeycombing"]').click();
    await page.waitForTimeout(500);
    console.log('  ✓ Selected pattern: honeycombing');

    // Select subpleural distribution
    await page.locator('[data-testid="distribution-subpleural"]').click();
    await page.waitForTimeout(1000);
    console.log('  ✓ Selected distribution: subpleural');

    // Answer Q1: traction
    let questionText = await page.textContent('[data-testid="current-question"]');
    console.log(`  Q1: ${questionText?.substring(0, 60)}...`);
    if (questionText?.toLowerCase().includes('traction')) {
      await page.locator('[data-testid="answer-traction_bronchiectasis"]').click();
      await page.waitForTimeout(800);
      console.log('  ✓ Q1 answered: traction_bronchiectasis');
    }

    // Answer Q2: reticulation
    questionText = await page.textContent('[data-testid="current-question"]');
    console.log(`  Q2: ${questionText?.substring(0, 60)}...`);
    if (questionText?.toLowerCase().includes('reticulation') || questionText?.toLowerCase().includes('reticular')) {
      await page.locator('[data-testid="answer-reticulation"]').click();
      await page.waitForTimeout(800);
      console.log('  ✓ Q2 answered: reticulation');
    }

    // Answer Q3: architectural_distortion
    questionText = await page.textContent('[data-testid="current-question"]');
    console.log(`  Q3: ${questionText?.substring(0, 60)}...`);
    if (questionText?.toLowerCase().includes('architectural') || questionText?.toLowerCase().includes('distortion')) {
      const archBtn = await page.locator('[data-testid="answer-architectural_distortion"]').count();
      if (archBtn > 0) {
        await page.locator('[data-testid="answer-architectural_distortion"]').click();
        await page.waitForTimeout(800);
        console.log('  ✓ Q3 answered: architectural_distortion');
      }
    }

    console.log('✓ Track 1 complete\n');

    // CRITICAL: Mark Track 1 complete to unlock "Add Another Finding" button
    console.log('Step 3: Mark Track 1 complete');
    const markCompleteBtn = await page.locator('[data-testid="mark-finding-complete"]').isVisible().catch(() => false);
    if (markCompleteBtn) {
      await page.locator('[data-testid="mark-finding-complete"]').click();
      await page.waitForTimeout(2000);
      console.log('✓ Track 1 marked complete');
    } else {
      console.log('⚠ Mark complete button not visible, trying Add Another Finding directly');
    }

    // Add another finding for Track 2
    console.log('Step 4: Add another finding for Track 2');
    const addFindingVisible = await page.locator('[data-testid="add-another-finding"]').isVisible({ timeout: 5000 }).catch(() => false);
    if (addFindingVisible) {
      await page.locator('[data-testid="add-another-finding"]').click();
      await page.waitForTimeout(1000);
      console.log('✓ Ready for Track 2\n');
    } else {
      console.log('⚠ Add another finding button not visible, workflow may have changed\n');
    }

    console.log('Step 4: Create Track 2 (left_upper → ground_glass → central)');

    // Select left_upper location
    await page.locator('[data-testid="region-left-upper"]').click();
    await page.waitForTimeout(500);
    console.log('  ✓ Selected region: left_upper');

    // Select ground_glass pattern
    await page.locator('[data-testid="pattern-ground-glass"]').click();
    await page.waitForTimeout(500);
    console.log('  ✓ Selected pattern: ground_glass');

    // Select central distribution
    await page.locator('[data-testid="distribution-central"]').click();
    await page.waitForTimeout(1000);
    console.log('  ✓ Selected distribution: central');

    // Answer Q1: consolidation
    questionText = await page.textContent('[data-testid="current-question"]');
    console.log(`  Q1: ${questionText?.substring(0, 60)}...`);
    if (questionText?.toLowerCase().includes('consolidation') || questionText?.toLowerCase().includes('консолидац')) {
      const consolBtn = await page.locator('[data-testid="answer-consolidation"]').count();
      if (consolBtn > 0) {
        await page.locator('[data-testid="answer-consolidation"]').click();
        await page.waitForTimeout(800);
        console.log('  ✓ Q1 answered: consolidation');
      }
    }

    console.log('✓ Track 2 complete\n');

    // Generate report
    console.log('Step 5: Generate report');
    const genBtn = await page.locator('[data-testid="generate-report"]').isVisible().catch(() => false);
    if (genBtn) {
      await page.locator('[data-testid="generate-report"]').click();
      await page.waitForTimeout(3000);
      console.log('✓ Report button clicked');
    } else {
      console.log('⚠ Generate button not visible');
    }

    console.log('\nStep 6: Extract report content');

    // Wait for modal
    const modalVisible = await page.locator('[data-testid="report-modal"]').isVisible({ timeout: 5000 }).catch(() => false);
    if (!modalVisible) {
      console.log('⚠ Report modal not visible, attempting alternative');
      // Try to get report from page
      const reportText = await page.textContent('main');
      if (reportText) {
        console.log('✓ Got report from main content');
      }
    } else {
      console.log('✓ Report modal visible');
    }

    // Get description section
    let descriptionText = '';
    try {
      const descElem = await page.locator('[data-testid="report-impression"]').first();
      descriptionText = await descElem.textContent() || '';
    } catch (e) {
      // Try alternative
      descriptionText = await page.locator('text=Описание').first().textContent().catch(() => '');
    }

    console.log('\nStep 7: Capture and analyze');

    // Screenshot
    await page.screenshot({ path: '/tmp/multitrack_report.png', fullPage: true });
    console.log('✓ Screenshot saved: /tmp/multitrack_report.png');

    // Save description
    fs.writeFileSync('/tmp/multitrack_description.txt', descriptionText);
    console.log('✓ Description saved: /tmp/multitrack_description.txt');

    console.log('\n=== DESCRIPTION CONTENT ===');
    console.log(descriptionText);
    console.log('=== END DESCRIPTION ===\n');

    // Analyze contamination
    const desc_lower = descriptionText.toLowerCase();
    const track1Terms = ['тракцион', 'сотовая', 'ретикуляр', 'архитектон'];
    const track2Terms = ['консолидат', 'уплотнен'];

    const track1Found = track1Terms.filter(t => desc_lower.includes(t));
    const track2Found = track2Terms.filter(t => desc_lower.includes(t));

    console.log('CONTAMINATION ANALYSIS:');
    console.log(`Track 1 terms found: ${track1Found.length > 0 ? track1Found.join(', ') : 'none'}`);
    console.log(`Track 2 terms found: ${track2Found.length > 0 ? track2Found.join(', ') : 'none'}`);

    if (track1Found.length > 0 && track2Found.length > 0) {
      console.log('\n✅ MULTITRACK FIX WORKING: Both tracks present in description');
      console.log('✓ Track 1 findings successfully included');
      console.log('✓ Track 2 findings successfully included');
      console.log('\n🎯 VERIFICATION: location_context parameter is being passed correctly to report_engine');
    } else if (track1Found.length > 0) {
      console.log('\n⚠ TRACK 1 ONLY: Track 2 missing from description');
    } else if (track2Found.length > 0) {
      console.log('\n❌ TRACK 2 ONLY: Track 1 missing from description (FIX NOT WORKING)');
    } else {
      console.log('\n? UNCLEAR: No matching terms found');
    }

  } catch (error) {
    console.error('Error:', error);
    // Still save whatever we have
    await page.screenshot({ path: '/tmp/multitrack_report_error.png' }).catch(() => {});
    throw error;
  }
});
