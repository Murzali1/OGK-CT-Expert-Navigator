/**
 * SPRINT 13A: Honeycombing Selector Smoke Test
 * Verifies honeycombing pattern button is accessible after location selection
 */

import { test, expect } from '@playwright/test';

const BASE_URL = 'http://localhost:8080';

test('Honeycombing selector smoke test', async ({ page }) => {
  console.log('\n=== HONEYCOMBING SELECTOR SMOKE TEST ===\n');

  // Step 1: Open app
  console.log('[1] Opening app...');
  await page.goto(BASE_URL, { waitUntil: 'networkidle' });
  await page.waitForTimeout(1000);
  console.log('✓ App loaded');

  // Step 2: Click left-lower region
  console.log('[2] Clicking left-lower region...');
  const locationBtn = page.locator('[data-testid="region-left-lower"]');
  const locVisible = await locationBtn.isVisible({ timeout: 5000 }).catch(() => false);
  expect(locVisible).toBe(true);
  console.log('✓ Location button visible');
  
  await locationBtn.click();
  await page.waitForTimeout(1000);
  console.log('✓ Location clicked');

  // Step 3: Verify honeycombing button exists
  console.log('[3] Verifying honeycombing button exists...');
  const honeycombBtn = page.locator('[data-testid="pattern-honeycombing"]');
  const btnExists = await page.locator('[data-testid="pattern-honeycombing"]').count();
  expect(btnExists).toBe(1);
  console.log('✓ Honeycombing button exists in DOM');

  // Step 4: Verify button is visible
  console.log('[4] Checking visibility...');
  const isVisible = await honeycombBtn.isVisible({ timeout: 3000 }).catch(() => false);
  expect(isVisible).toBe(true);
  console.log('✓ Honeycombing button visible');

  // Step 5: Verify button is enabled
  console.log('[5] Checking if button is enabled...');
  const isEnabled = await honeycombBtn.isEnabled();
  expect(isEnabled).toBe(true);
  console.log('✓ Honeycombing button enabled');

  // Step 6: Click honeycombing button
  console.log('[6] Clicking honeycombing button...');
  await honeycombBtn.click();
  await page.waitForTimeout(1000);
  console.log('✓ Honeycombing button clicked');

  // Step 7: Verify distribution selection card appears
  console.log('[7] Checking distribution selection card...');
  const distCard = page.locator('[data-testid*="distribution"]').first();
  const distVisible = await distCard.isVisible({ timeout: 3000 }).catch(() => false);
  expect(distVisible).toBe(true);
  console.log('✓ Distribution selection card appeared');

  console.log('\n=== SMOKE TEST PASSED ===\n');
});
