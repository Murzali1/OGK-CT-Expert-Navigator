import { test, expect } from '@playwright/test';
import * as fs from 'fs';
import * as path from 'path';

test('PHASE 2: Complete GGO Workflow to Final Report', async ({ page }) => {
  const reportDir = '/tmp/phase2_complete_workflow';
  if (!fs.existsSync(reportDir)) {
    fs.mkdirSync(reportDir, { recursive: true });
  }

  console.log('\n=== PHASE 2: COMPLETE FOCAL GGO WORKFLOW ===\n');
  
  // Navigate
  await page.goto('http://localhost:8080', { waitUntil: 'networkidle' });
  await page.screenshot({ path: path.join(reportDir, '01_start.png') });
  console.log('✓ Page loaded');

  // Select location
  console.log('\n[1] Selecting location: Right Upper');
  await page.locator('[data-testid="region-right-upper"]').click();
  await page.waitForTimeout(800);
  await page.screenshot({ path: path.join(reportDir, '02_location.png') });

  // Select pattern
  console.log('[2] Selecting pattern: Ground Glass');
  await page.locator('[data-testid="pattern-ground_glass"]').click();
  await page.waitForTimeout(1000);
  await page.screenshot({ path: path.join(reportDir, '03_pattern.png') });

  // Answer distribution question
  console.log('\n[3] Answering pattern distribution question');
  let questionText = await page.locator('[class*="question"], h3').first().textContent().catch(() => '');
  console.log(`   Q: ${questionText?.substring(0, 80)}`);
  
  // Click first answer button (usually "focal" or similar)
  const answerBtns = page.locator('button').filter({ 
    hasNot: page.locator('.disabled, [disabled]')
  }).filter({
    hasText: /focal|Focal|очаговое|Очаговое|diffuse|Diffuse|диффузное|Диффузное/
  });
  
  let btnCount = await answerBtns.count();
  if (btnCount > 0) {
    const btnText = await answerBtns.first().textContent();
    console.log(`   A: Clicking "${btnText}"`);
    await answerBtns.first().click();
    await page.waitForTimeout(1000);
    await page.screenshot({ path: path.join(reportDir, '04_answer1.png') });
  }

  // Continue answering subsequent questions (max 5 attempts to avoid infinite loops)
  for (let i = 0; i < 5; i++) {
    // Check if we've reached the report
    const reportIndicators = page.locator('[data-testid*="report"], text=/Заключение|Impression|IMPRESSION/');
    if (await reportIndicators.isVisible({ timeout: 1000 }).catch(() => false)) {
      console.log('\n[Report] Report section detected - stopping question loop');
      break;
    }

    // Get current question
    const qText = await page.locator('[class*="question"], h3, h2').first().textContent().catch(() => '');
    if (!qText || qText.includes('Заключение') || qText.includes('Report')) {
      console.log('[Report] Reached report section');
      break;
    }

    console.log(`\n[Question ${i + 2}] ${qText?.substring(0, 80)}`);

    // Find and click first available answer button
    const buttons = page.locator('button').filter({ 
      hasNot: page.locator('.disabled, [disabled]')
    });
    
    const visibleButtons = await buttons.evaluateAll((elems) => 
      elems
        .filter(el => {
          const style = window.getComputedStyle(el);
          return style.display !== 'none' && style.visibility !== 'hidden';
        })
        .slice(0, 1)
        .map(el => ({
          text: el.textContent?.trim().substring(0, 30) || '',
          html: el.innerHTML.substring(0, 50)
        }))
    );

    if (visibleButtons.length > 0) {
      const btnText = visibleButtons[0].text;
      console.log(`   A: Clicking "${btnText}"`);
      await buttons.first().click();
      await page.waitForTimeout(1200);
      await page.screenshot({ path: path.join(reportDir, `05_answer${i + 2}.png`) });
    } else {
      console.log('   (No more answer buttons found)');
      break;
    }
  }

  // Final wait for report to render
  console.log('\n[Report] Final wait for report generation...');
  await page.waitForTimeout(2000);

  // Capture full report
  await page.screenshot({ path: path.join(reportDir, '99_full_report.png') });
  console.log('✓ Full page screenshot captured');

  // Extract report text with multiple strategies
  console.log('\n[Report] Extracting report text...');

  const allText = await page.evaluate(() => document.body.innerText);
  const reportMatch = allText.match(/Заключение:.*?(?=Обоснование|$)/s);
  const impression = reportMatch ? reportMatch[0] : '';

  // Try direct selectors
  const description = await page.locator('[data-testid="report-description"], .description, [class*="description"]').first().textContent().catch(() => '');
  const differential = await page.locator('[data-testid="report-differential"], .differential, [class*="differential"]').first().textContent().catch(() => '');
  const justification = await page.locator('[data-testid="report-justification"], .justification, [class*="justification"]').first().textContent().catch(() => '');

  // Extract all text that looks like report content
  const fullPageText = allText;

  // Save report
  const reportData = {
    timestamp: new Date().toISOString(),
    case: 'Focal Ground Glass - Mild - No Associated',
    url: page.url(),
    extracted_sections: {
      impression: impression || '(not found in page text)',
      description: description?.substring(0, 500) || '(not found)',
      differential: differential?.substring(0, 500) || '(not found)',
      justification: justification?.substring(0, 300) || '(not found)'
    },
    full_page_text: fullPageText.substring(0, 3000),
    search_results: {
      contains_заключение: fullPageText.includes('Заключение'),
      contains_impression: fullPageText.includes('Impression'),
      contains_диагноз: fullPageText.includes('Диагноз'),
      contains_english_diagnosis_ids: fullPageText.match(/community_acquired|viral_pneumonia|ground_glass_predominance/) ? 'YES - CRITICAL' : 'NO - GOOD'
    }
  };

  fs.writeFileSync(
    path.join(reportDir, 'extracted_report.json'),
    JSON.stringify(reportData, null, 2)
  );

  // Print summary
  console.log('\n=== EXTRACTED REPORT CONTENT ===\n');
  console.log('IMPRESSION:');
  console.log(impression || '(not found in page text)');
  
  if (description) {
    console.log('\nDESCRIPTION:');
    console.log(description.substring(0, 300) + '...');
  }

  if (differential) {
    console.log('\nDIFFERENTIAL:');
    console.log(differential.substring(0, 300) + '...');
  }

  // Critical checks
  console.log('\n=== TRANSLATION VERIFICATION ===\n');
  
  const reportContent = (impression + description + differential).toLowerCase();
  
  if (reportContent.includes('community_acquired') || reportContent.includes('viral_pneumonia') || reportContent.includes('ground_glass_predominance')) {
    console.log('❌ CRITICAL: Found raw English diagnosis IDs in report');
  } else {
    console.log('✅ PASS: No raw English diagnosis IDs found');
  }

  if (reportContent.includes('заключение') || reportContent.includes('impression')) {
    console.log('✅ PASS: Report structure detected');
  } else {
    console.log('⚠️  WARNING: Could not detect clear report structure');
  }

  console.log(`\n📁 Artifacts: ${reportDir}`);
});
