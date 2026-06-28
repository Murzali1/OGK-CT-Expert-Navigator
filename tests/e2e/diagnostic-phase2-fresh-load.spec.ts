import { test } from '@playwright/test';

test('DIAGNOSTIC: Fresh page load and location buttons', async ({ page }) => {
  await page.goto('http://localhost:8080', { waitUntil: 'networkidle' });
  await page.waitForLoadState('domcontentloaded');
  await page.waitForTimeout(3000);

  console.log('\n=== DIAGNOSTIC: Page Loaded ===');

  // Screenshot of fresh load
  await page.screenshot({ path: '/tmp/diagnostic-fresh-load.png' });
  console.log('Screenshot saved: /tmp/diagnostic-fresh-load.png');

  // Check location buttons
  const locationBtns = page.locator('[data-testid*="region-"]');
  const count = await locationBtns.count();
  console.log(`Location buttons found: ${count}`);

  if (count > 0) {
    // Try each button
    for (let i = 0; i < Math.min(count, 3); i++) {
      const btn = locationBtns.nth(i);
      const testid = await btn.getAttribute('data-testid');
      const visible = await btn.isVisible().catch(() => false);
      const enabled = await btn.isEnabled().catch(() => false);
      const bbox = await btn.boundingBox().catch(() => null);

      console.log(`Button ${i}: testid="${testid}" visible=${visible} enabled=${enabled} bbox=${bbox ? 'YES' : 'NO'}`);

      if (bbox) {
        console.log(`  Position: x=${bbox.x}, y=${bbox.y}, width=${bbox.width}, height=${bbox.height}`);
      }
    }
  }

  // Try to click first location button
  const firstBtn = locationBtns.first();
  console.log('\nAttempting click on first location button...');

  try {
    await firstBtn.click({ timeout: 5000 });
    console.log('✅ Click succeeded');
  } catch (e) {
    console.log(`❌ Click failed: ${e.message}`);

    // Try force click
    try {
      await firstBtn.click({ force: true, timeout: 5000 });
      console.log('✅ Force click succeeded');
    } catch (e2) {
      console.log(`❌ Force click also failed: ${e2.message}`);
    }
  }

  // Screenshot after click attempt
  await page.waitForTimeout(2000);
  await page.screenshot({ path: '/tmp/diagnostic-after-click.png' });
  console.log('Screenshot after click attempt: /tmp/diagnostic-after-click.png');

  console.log('=== DIAGNOSTIC COMPLETE ===\n');
});
