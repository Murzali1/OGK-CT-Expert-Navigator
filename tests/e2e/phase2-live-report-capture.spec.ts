import { test, expect } from '@playwright/test';
import * as fs from 'fs';
import * as path from 'path';

test('PHASE 2: Live Report Capture - Focal GGO', async ({ page }) => {
  const reportDir = '/tmp/phase2_live_report';
  if (!fs.existsSync(reportDir)) {
    fs.mkdirSync(reportDir, { recursive: true });
  }

  // Navigate to app
  console.log('\n=== PHASE 2: LIVE REPORT CAPTURE ===\n');
  await page.goto('http://localhost:8080', { waitUntil: 'networkidle' });
  
  // Screenshot 1: Initial state
  await page.screenshot({ path: path.join(reportDir, '01_initial.png') });
  console.log('✓ Initial screenshot saved');

  // Step 1: Select location (Right Upper)
  console.log('\n[Step 1] Selecting location: Right Upper');
  const rightUpperBtn = page.locator('[data-testid="region-right-upper"]');
  if (await rightUpperBtn.isVisible()) {
    await rightUpperBtn.click();
    await page.waitForTimeout(800);
    await page.screenshot({ path: path.join(reportDir, '02_location_selected.png') });
    console.log('✓ Location selected');
  } else {
    console.log('⚠ Location button not found');
  }

  // Step 2: Select pattern (Ground Glass)
  console.log('\n[Step 2] Selecting pattern: Ground Glass');
  const ggPatternBtn = page.locator('[data-testid="pattern-ground_glass"], [data-testid*="ground"]').first();
  if (await ggPatternBtn.isVisible({ timeout: 2000 }).catch(() => false)) {
    await ggPatternBtn.click();
    await page.waitForTimeout(800);
    await page.screenshot({ path: path.join(reportDir, '03_pattern_selected.png') });
    console.log('✓ Ground Glass pattern selected');
  }

  // Step 3: Select extent (Focal)
  console.log('\n[Step 3] Selecting extent options');
  const extentBtns = page.locator('button').filter({ hasText: /focal|focal|мин/ });
  const extentCount = await extentBtns.count();
  if (extentCount > 0) {
    await extentBtns.first().click();
    await page.waitForTimeout(800);
    await page.screenshot({ path: path.join(reportDir, '04_extent_selected.png') });
    console.log('✓ Extent/characteristics selected');
  }

  // Step 4: Wait for report to generate
  console.log('\n[Step 4] Waiting for report generation...');
  await page.waitForTimeout(2000);

  // Step 5: Capture report text
  console.log('\n[Step 5] Extracting report text from page...');
  
  // Try multiple selectors for report sections
  const getReportText = async (selector: string) => {
    try {
      const elem = page.locator(selector).first();
      if (await elem.isVisible({ timeout: 1000 }).catch(() => false)) {
        return await elem.textContent();
      }
    } catch {}
    return '';
  };

  const description = await getReportText('[data-testid="report-description"]') || 
                      await getReportText('.description') ||
                      await getReportText('[class*="description"]');
  
  const impression = await getReportText('[data-testid="report-impression"]') ||
                     await getReportText('.impression') ||
                     await getReportText('[class*="impression"]');
  
  const differential = await getReportText('[data-testid="report-differential"]') ||
                       await getReportText('.differential') ||
                       await getReportText('[class*="differential"]');

  // Screenshot report area
  const mainContent = page.locator('main, [role="main"], .container').first();
  if (await mainContent.isVisible()) {
    await mainContent.screenshot({ path: path.join(reportDir, '05_report_full.png') });
    console.log('✓ Full report screenshot captured');
  }

  // Also get the full page
  await page.screenshot({ path: path.join(reportDir, '06_page_full.png') });
  console.log('✓ Full page screenshot captured');

  // Save extracted report text
  const reportData = {
    timestamp: new Date().toISOString(),
    case: 'Focal GGO - Mild - No Associated Features',
    url: page.url(),
    report_sections: {
      description: (description || '').substring(0, 1000),
      impression: (impression || '').substring(0, 1000),
      differential: (differential || '').substring(0, 1000)
    },
    full_report_text: {
      description: description || '(not found)',
      impression: impression || '(not found)',
      differential: differential || '(not found)'
    }
  };

  fs.writeFileSync(
    path.join(reportDir, 'extracted_report.json'),
    JSON.stringify(reportData, null, 2)
  );

  // Print extracted text
  console.log('\n=== EXTRACTED REPORT TEXT ===\n');
  console.log('DESCRIPTION (first 300 chars):');
  console.log(description?.substring(0, 300) || '(not found)');
  
  console.log('\nIMPRESSION:');
  console.log(impression || '(not found)');
  
  console.log('\nDIFFERENTIAL (first 300 chars):');
  console.log(differential?.substring(0, 300) || '(not found)');

  console.log('\n=== END REPORT ===');
  console.log(`\nArtifacts saved to: ${reportDir}`);
  console.log('  - 01_initial.png');
  console.log('  - 02_location_selected.png');
  console.log('  - 03_pattern_selected.png');
  console.log('  - 04_extent_selected.png');
  console.log('  - 05_report_full.png');
  console.log('  - 06_page_full.png');
  console.log('  - extracted_report.json');
});
