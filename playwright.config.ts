import { defineConfig, devices } from '@playwright/test';

export default defineConfig({
  testDir: './tests/e2e',
  fullyParallel: true,
  forbidOnly: !!process.env.CI,
  retries: process.env.CI ? 2 : 0,
  workers: process.env.CI ? 1 : undefined,
  reporter: 'html',
  use: {
    baseURL: 'http://localhost:8080',
    trace: 'on-first-retry',
    screenshot: 'only-on-failure',
  },

  projects: [
    {
      name: 'chromium',
      use: { ...devices['Desktop Chrome'] },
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
