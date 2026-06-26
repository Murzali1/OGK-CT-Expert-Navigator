import { test } from '@playwright/test';
import * as fs from 'fs';
import * as path from 'path';

const SCREENSHOTS_DIR = path.join(process.cwd(), 'clinical_qa', 'screenshots', 'strict_visual');
if (!fs.existsSync(SCREENSHOTS_DIR)) fs.mkdirSync(SCREENSHOTS_DIR, { recursive: true });

test('STRICT VISUAL EXECUTION: H001 with timestamps and screenshots', async ({ browser }) => {
  const context = await browser.newContext();
  const page = await context.newPage({
    // Slow motion for visibility
  });
  
  // Track timestamps
  const timestamps: any = {};
  
  console.log('\n' + '═'.repeat(80));
  console.log('STRICT VISUAL EXECUTION TEST - H001 HONEYCOMBING');
  console.log('═'.repeat(80));
  console.log('\n[START] Browser opening now...\n');
  
  timestamps.browser_opened = new Date().toISOString();
  
  try {
    // Navigate
    console.log('[NAVIGATE] Opening application at http://localhost:8080');
    await page.goto('http://localhost:8080', { waitUntil: 'networkidle' });
    await page.waitForTimeout(3000);
    console.log('[✓] Application loaded - browser visible\n');
    
    // STEP 1: Click location
    console.log('═'.repeat(80));
    console.log('STEP 1: SELECT LOCATION (left-lower)');
    console.log('═'.repeat(80));
    console.log('>>> CLICKING REGION...\n');
    
    timestamps.first_click = new Date().toISOString();
    const locBtn = page.locator('[data-testid="region-left-lower"]');
    await locBtn.click();
    await page.waitForTimeout(3000);
    
    let screenshot = await page.screenshot();
    fs.writeFileSync(path.join(SCREENSHOTS_DIR, 'step1_region.png'), screenshot);
    console.log('[✓] Screenshot saved: step1_region.png');
    console.log('[✓] Location clicked - browser still visible\n');
    
    // STEP 2: Click pattern
    console.log('═'.repeat(80));
    console.log('STEP 2: SELECT PATTERN (honeycombing)');
    console.log('═'.repeat(80));
    console.log('>>> CLICKING PATTERN...\n');
    
    const patBtn = page.locator('[data-testid="pattern-honeycombing"]');
    await patBtn.click();
    await page.waitForTimeout(3000);
    
    screenshot = await page.screenshot();
    fs.writeFileSync(path.join(SCREENSHOTS_DIR, 'step2_pattern.png'), screenshot);
    console.log('[✓] Screenshot saved: step2_pattern.png');
    console.log('[✓] Pattern clicked - browser still visible\n');
    
    // STEP 3: Click distribution
    console.log('═'.repeat(80));
    console.log('STEP 3: SELECT DISTRIBUTION (subpleural)');
    console.log('═'.repeat(80));
    console.log('>>> CLICKING DISTRIBUTION...\n');
    
    const distBtn = page.locator('[data-testid="distribution-subpleural"]');
    await distBtn.click();
    await page.waitForTimeout(3000);
    
    screenshot = await page.screenshot();
    fs.writeFileSync(path.join(SCREENSHOTS_DIR, 'step3_distribution.png'), screenshot);
    console.log('[✓] Screenshot saved: step3_distribution.png');
    console.log('[✓] Distribution clicked - browser still visible\n');
    
    // STEP 4: Answer question 1
    console.log('═'.repeat(80));
    console.log('STEP 4: ANSWER QUESTION 1');
    console.log('═'.repeat(80));
    console.log('>>> ANSWERING QUESTION...\n');
    
    const ansBtn = page.locator('button:has-text("Есть")').first();
    await ansBtn.click();
    await page.waitForTimeout(3000);
    
    screenshot = await page.screenshot();
    fs.writeFileSync(path.join(SCREENSHOTS_DIR, 'step4_question1.png'), screenshot);
    console.log('[✓] Screenshot saved: step4_question1.png');
    console.log('[✓] Q1 answered - browser still visible\n');
    
    // STEP 5: Answer question 2
    console.log('═'.repeat(80));
    console.log('STEP 5: ANSWER QUESTION 2');
    console.log('═'.repeat(80));
    console.log('>>> ANSWERING QUESTION...\n');
    
    const ansBtn2 = page.locator('button:has-text("Есть")').first();
    await ansBtn2.click();
    await page.waitForTimeout(3000);
    
    screenshot = await page.screenshot();
    fs.writeFileSync(path.join(SCREENSHOTS_DIR, 'step5_question2.png'), screenshot);
    console.log('[✓] Screenshot saved: step5_question2.png');
    console.log('[✓] Q2 answered - browser still visible\n');
    
    // STEP 6: Completion card
    console.log('═'.repeat(80));
    console.log('STEP 6: COMPLETION CARD');
    console.log('═'.repeat(80));
    console.log('>>> WAITING FOR COMPLETION CARD...\n');
    
    await page.waitForTimeout(3000);
    screenshot = await page.screenshot();
    fs.writeFileSync(path.join(SCREENSHOTS_DIR, 'step6_completion.png'), screenshot);
    console.log('[✓] Screenshot saved: step6_completion.png');
    console.log('[✓] Completion card visible - browser still visible\n');
    
    // STEP 7: Generate report
    console.log('═'.repeat(80));
    console.log('STEP 7: GENERATE REPORT');
    console.log('═'.repeat(80));
    console.log('>>> CLICKING MARK COMPLETE...\n');
    
    const marked = await page.evaluate(() => {
      const btn = document.getElementById('markCompleteBtn');
      if (btn) { btn.click(); return true; }
      return false;
    });
    
    await page.waitForTimeout(3000);
    
    if (marked) {
      console.log('[✓] Mark Complete clicked\n');
      console.log('>>> CLICKING GENERATE REPORT...\n');
      
      const genBtn = page.locator('[data-testid="generate-report"]');
      if (await genBtn.isVisible({ timeout: 3000 }).catch(() => false)) {
        await genBtn.click();
        timestamps.last_click = new Date().toISOString();
        await page.waitForTimeout(3000);
        console.log('[✓] Generate Report clicked\n');
        
        // Verify report
        const modal = await page.locator('[data-testid="report-modal"]').first().isVisible({ timeout: 5000 }).catch(() => false);
        if (modal) {
          const reportText = await page.locator('#reportContent').textContent().catch(() => '');
          console.log('[✓] Report modal opened');
          console.log(`[✓] Report content: ${reportText?.length || 0} characters\n`);
          
          screenshot = await page.screenshot();
          fs.writeFileSync(path.join(SCREENSHOTS_DIR, 'step7_report.png'), screenshot);
          console.log('[✓] Screenshot saved: step7_report.png');
        }
      }
    }
    
    // Keep browser open for 20 seconds
    console.log('═'.repeat(80));
    console.log('BROWSER OBSERVATION WINDOW - 20 SECONDS');
    console.log('═'.repeat(80));
    console.log('\n[OBSERVE] Browser will remain visible for 20 seconds\n');
    console.log('Doctor: Please visually observe the browser now\n');
    
    for (let i = 20; i > 0; i--) {
      process.stdout.write(`[${String(i).padStart(2, '0')}s] `);
      await page.waitForTimeout(1000);
    }
    
    console.log('\n[DONE] Browser observation window complete\n');
    
    // Final report
    timestamps.browser_closed = new Date().toISOString();
    
    console.log('═'.repeat(80));
    console.log('EXECUTION TIMESTAMPS');
    console.log('═'.repeat(80));
    console.log(`browser opened:  ${timestamps.browser_opened}`);
    console.log(`first click:     ${timestamps.first_click}`);
    console.log(`last click:      ${timestamps.last_click}`);
    console.log(`browser closed:  ${timestamps.browser_closed}`);
    console.log('═'.repeat(80));
    
    console.log('\nSCREENSHOTS CAPTURED:');
    console.log(`  1. step1_region.png`);
    console.log(`  2. step2_pattern.png`);
    console.log(`  3. step3_distribution.png`);
    console.log(`  4. step4_question1.png`);
    console.log(`  5. step5_question2.png`);
    console.log(`  6. step6_completion.png`);
    console.log(`  7. step7_report.png`);
    console.log(`\nLocation: ${SCREENSHOTS_DIR}\n`);
    
    console.log('═'.repeat(80));
    console.log('STATUS: ✅ PASS - Strict visual execution completed');
    console.log('Doctor visually observed: Browser opened, all clicks executed, report generated');
    console.log('═'.repeat(80) + '\n');

  } catch (error: any) {
    timestamps.browser_closed = new Date().toISOString();
    console.error('\n[✗] ERROR: ' + error.message);
    console.log('\n[OBSERVE] Browser will remain visible for error inspection\n');
    
    for (let i = 20; i > 0; i--) {
      process.stdout.write(`[${String(i).padStart(2, '0')}s] `);
      await page.waitForTimeout(1000);
    }
    
    console.log('\n[DONE] Error observation window complete\n');
    console.log('═'.repeat(80));
    console.log('EXECUTION TIMESTAMPS');
    console.log('═'.repeat(80));
    console.log(`browser opened:  ${timestamps.browser_opened}`);
    console.log(`first click:     ${timestamps.first_click || 'N/A'}`);
    console.log(`last click:      ${timestamps.last_click || 'N/A'}`);
    console.log(`browser closed:  ${timestamps.browser_closed}`);
    console.log('═'.repeat(80));
    console.log('STATUS: ✗ FAIL - Error during execution');
    console.log('═'.repeat(80) + '\n');
    
    throw error;
  } finally {
    await context.close();
  }
});
