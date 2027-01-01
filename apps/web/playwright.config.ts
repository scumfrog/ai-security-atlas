import { defineConfig, devices } from '@playwright/test';

const PORT = 4330;

// Runs against the production build: `pnpm build` first.
export default defineConfig({
  testDir: 'e2e',
  fullyParallel: true,
  timeout: 15_000,
  expect: { timeout: 3_000 },
  forbidOnly: Boolean(process.env['CI']),
  reporter: 'list',
  use: { actionTimeout: 4_000, baseURL: `http://localhost:${PORT}`, trace: 'retain-on-failure' },
  webServer: {
    command: `pnpm exec astro preview --ignore-lock --port ${PORT}`,
    url: `http://localhost:${PORT}`,
    reuseExistingServer: false,
  },
  projects: [
    { name: 'desktop', use: { ...devices['Desktop Chrome'] } },
    { name: 'mobile', use: { ...devices['Pixel 7'] }, testMatch: 'pages.spec.ts' },
  ],
});
