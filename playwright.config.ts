import { defineConfig, devices } from '@playwright/test';

export default defineConfig({
  testDir: './tests/e2e',
  fullyParallel: false,
  forbidOnly: !!process.env.CI,
  retries: 0,
  workers: 1,
  reporter: [['html', { outputFolder: 'playwright-report-fresh' }]],
  use: {
    baseURL: 'http://localhost:8080',
    trace: 'on',
    screenshot: 'on',
    video: 'on',
    headless: false,
  },

  projects: [
    {
      name: 'chromium',
      use: {
        ...devices['Desktop Chrome'],
        headless: false,
        video: 'on',
        screenshot: 'on',
        trace: 'on',
      },
    },
  ],

  webServer: [
    {
      // Frontend server (developer starts manually with: python3 -m http.server 8080 --directory frontend)
      url: 'http://localhost:8080',
      reuseExistingServer: true,
      timeout: 30000,
    },
    {
      // Backend API server (developer starts manually with: uvicorn src.api.main:app --host localhost --port 8000)
      url: 'http://localhost:8000/docs',
      reuseExistingServer: true,
      timeout: 30000,
    },
  ],
});
