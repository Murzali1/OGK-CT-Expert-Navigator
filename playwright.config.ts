import { defineConfig, devices } from '@playwright/test';

// OGK Visible Testing Configuration
// IMPORTANT: All tests run with headless=false and slowMo for clinical visibility
// See CLAUDE.md for visible testing discipline requirements

export default defineConfig({
  testDir: './tests/e2e',
  fullyParallel: false,
  forbidOnly: !!process.env.CI,
  retries: 0,
  workers: 1,
  reporter: [['html', { outputFolder: 'playwright-report-fresh' }]],

  // Global timeout for visible tests (1.5s per action + overhead)
  timeout: 120000,

  // Global use configuration for all tests
  use: {
    baseURL: 'http://localhost:8080',

    // ================================================================
    // VISIBLE TESTING DISCIPLINE (DO NOT CHANGE)
    // ================================================================
    // headless: false — Browser window MUST be visible
    // slowMo: 1500 — 1.5 second pause after each action for doctor observation
    // video: 'on' — Record full test video for evidence
    // screenshot: 'on' — Capture screenshots at critical points
    // trace: 'on' — Capture Playwright trace for debugging
    // ================================================================
    headless: false,      // MANDATORY: visible browser
    slowMo: 1500,        // MANDATORY: 1.5s pause for observation
    trace: 'on',         // MANDATORY: full trace for debugging
    screenshot: 'on',    // MANDATORY: screenshot evidence
    video: 'on',         // MANDATORY: video proof
  },

  projects: [
    {
      name: 'chromium',
      use: {
        ...devices['Desktop Chrome'],
        headless: false,  // MANDATORY: visible browser
        slowMo: 1500,    // MANDATORY: 1.5s pause per action
        video: 'on',     // MANDATORY: record video
        screenshot: 'on', // MANDATORY: capture screenshots
        trace: 'on',     // MANDATORY: capture trace
      },
    },
  ],

  // NOTE: webServer configuration below is DISABLED in favor of visible server management
  // See scripts/dev_reset.sh and scripts/run_visible_test.sh for proper server handling
  // Servers MUST be started manually in visible terminals, not via Playwright
  webServer: [
    {
      command: 'python3 -m http.server 8080 --directory frontend',
      url: 'http://localhost:8080',
      reuseExistingServer: true,
      timeout: 30000,
      stderr: 'ignore', // Frontend server errors are expected if already running
    },
    {
      command: 'uvicorn src.api.main:app --host localhost --port 8000',
      url: 'http://localhost:8000/docs',
      reuseExistingServer: true,
      timeout: 30000,
      stderr: 'ignore', // Backend server errors are expected if already running
    },
  ],
});
