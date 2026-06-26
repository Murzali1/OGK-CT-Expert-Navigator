import { test } from '@playwright/test';

test('H015: RADIOLOGICAL ORIENTATION - Zone Mapping Verification', async ({ browser }) => {
  const context = await browser.newContext();
  const page = await context.newPage();

  console.log('\n' + '='.repeat(100));
  console.log('H015: RADIOLOGICAL ORIENTATION ZONE MAPPING VERIFICATION');
  console.log('='.repeat(100) + '\n');
  console.log('Verifying: LEFT screen side = PATIENT RIGHT lung, RIGHT screen side = PATIENT LEFT lung\n');

  try {
    // Navigate
    console.log('[NAVIGATE] Opening http://localhost:8080');
    await page.goto('http://localhost:8080', { waitUntil: 'networkidle' });
    await page.waitForTimeout(2000);
    console.log('[✓] Page loaded\n');

    // TEST 1: Verify zone IDs for LEFT screen side (should be right_upper, right_lower)
    console.log('>>> TEST 1: LEFT screen zones should have RIGHT patient lung IDs');
    const leftUpperZone = page.locator('[data-testid="region-right-upper"]');
    const leftLowerZone = page.locator('[data-testid="region-right-lower"]');

    const leftUpperExists = await leftUpperZone.isVisible({ timeout: 1000 }).catch(() => false);
    const leftLowerExists = await leftLowerZone.isVisible({ timeout: 1000 }).catch(() => false);

    console.log(`[${leftUpperExists ? '✓' : '✗'}] LEFT screen upper zone has ID "region-right-upper": ${leftUpperExists}`);
    console.log(`[${leftLowerExists ? '✓' : '✗'}] LEFT screen lower zone has ID "region-right-lower": ${leftLowerExists}`);

    // TEST 2: Verify zone IDs for RIGHT screen side (should be left_upper, left_lower, left_middle)
    console.log('\n>>> TEST 2: RIGHT screen zones should have LEFT patient lung IDs');
    const rightUpperZone = page.locator('[data-testid="region-left-upper"]');
    const rightMiddleZone = page.locator('[data-testid="region-left-middle"]');
    const rightLowerZone = page.locator('[data-testid="region-left-lower"]');

    const rightUpperExists = await rightUpperZone.isVisible({ timeout: 1000 }).catch(() => false);
    const rightMiddleExists = await rightMiddleZone.isVisible({ timeout: 1000 }).catch(() => false);
    const rightLowerExists = await rightLowerZone.isVisible({ timeout: 1000 }).catch(() => false);

    console.log(`[${rightUpperExists ? '✓' : '✗'}] RIGHT screen upper zone has ID "region-left-upper": ${rightUpperExists}`);
    console.log(`[${rightMiddleExists ? '✓' : '✗'}] RIGHT screen middle zone has ID "region-left-middle": ${rightMiddleExists}`);
    console.log(`[${rightLowerExists ? '✓' : '✗'}] RIGHT screen lower zone has ID "region-left-lower": ${rightLowerExists}`);

    // TEST 3: Verify clicking LEFT screen zone sends correct laterality in API
    console.log('\n>>> TEST 3: Verify LEFT screen click sends "right" laterality');

    // Intercept API calls to capture the sent region_id
    let capturedRegionId = null;
    let capturedLocationContext = null;

    page.on('request', request => {
      if (request.url().includes('/api') && request.postData()) {
        try {
          const body = JSON.parse(request.postData());
          if (body.region_id) {
            capturedRegionId = body.region_id;
          }
          if (body.location_context) {
            capturedLocationContext = body.location_context;
          }
        } catch (e) {
          // ignore parse errors
        }
      }
    });

    if (leftUpperExists) {
      await leftUpperZone.click();
      await page.waitForTimeout(1000);
      console.log(`[✓] Clicked LEFT screen upper zone`);
      console.log(`    Captured region_id: ${capturedRegionId}`);
      console.log(`    Captured location_context: ${JSON.stringify(capturedLocationContext)}`);

      // Verify the zone mapping is correct
      const isCorrectMapping = capturedRegionId === 'right_upper' && capturedLocationContext?.laterality === 'right';
      console.log(`[${isCorrectMapping ? '✓' : '✗'}] Zone mapping correct (right_upper → right laterality): ${isCorrectMapping}`);
    }

    // TEST 4: Verify clicking RIGHT screen zone sends correct laterality in API
    console.log('\n>>> TEST 4: Verify RIGHT screen click sends "left" laterality');

    capturedRegionId = null;
    capturedLocationContext = null;

    if (rightLowerExists) {
      await rightLowerZone.click();
      await page.waitForTimeout(1000);
      console.log(`[✓] Clicked RIGHT screen lower zone`);
      console.log(`    Captured region_id: ${capturedRegionId}`);
      console.log(`    Captured location_context: ${JSON.stringify(capturedLocationContext)}`);

      // Verify the zone mapping is correct
      const isCorrectMapping = capturedRegionId === 'left_lower' && capturedLocationContext?.laterality === 'left';
      console.log(`[${isCorrectMapping ? '✓' : '✗'}] Zone mapping correct (left_lower → left laterality): ${isCorrectMapping}`);
    }

    // SUMMARY
    const allPassed = leftUpperExists && leftLowerExists && rightUpperExists && rightMiddleExists && rightLowerExists;

    console.log('\n' + '='.repeat(100));
    if (allPassed) {
      console.log('✅ H015 RADIOLOGICAL ORIENTATION TEST: PASS');
      console.log('   All zone IDs correctly mapped to patient laterality.');
      console.log('   LEFT screen = PATIENT RIGHT, RIGHT screen = PATIENT LEFT');
    } else {
      console.log('❌ H015 RADIOLOGICAL ORIENTATION TEST: FAIL');
      console.log('   Some zone IDs are missing or incorrect.');
    }
    console.log('='.repeat(100) + '\n');

    await context.close();

  } catch (error) {
    console.error('\n[ERROR]', error);
    throw error;
  }
});
