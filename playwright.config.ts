import { defineConfig, devices } from '@playwright/test';

const externalUrl = process.env.STORE_PREVIEW_URL;
const baseURL = externalUrl || 'http://127.0.0.1:4173';

export default defineConfig({
  testDir: './tests',
  fullyParallel: true,
  forbidOnly: !!process.env.CI,
  retries: process.env.CI ? 1 : 0,
  reporter: [['list'], ['html', { open: 'never' }]],
  use: {
    baseURL,
    trace: 'on-first-retry',
  },
  projects: [
    {
      name: 'chromium-desktop',
      use: { ...devices['Desktop Chrome'] },
    },
    {
      name: 'chromium-mobile-320',
      use: {
        ...devices['Pixel 5'],
        viewport: { width: 320, height: 720 },
      },
    },
  ],
  webServer: externalUrl
    ? undefined
    : {
        command: 'node tests/mock-server.mjs',
        url: 'http://127.0.0.1:4173/',
        reuseExistingServer: !process.env.CI,
        timeout: 15000,
      },
});
