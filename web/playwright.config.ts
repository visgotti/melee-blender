import { defineConfig } from "@playwright/test";

export default defineConfig({
  testDir: "./tests",
  timeout: 15 * 60 * 1000,
  globalSetup: "./tests/global-setup.ts",
  expect: {
    timeout: 5 * 60 * 1000,
  },
  use: {
    baseURL: "http://127.0.0.1:5175",
    trace: "retain-on-failure",
    video: "retain-on-failure",
  },
  webServer: {
    command: "VITE_E2E=1 npm run dev -- --host 127.0.0.1 --port 5175",
    url: "http://127.0.0.1:5175",
    reuseExistingServer: true,
    timeout: 120 * 1000,
  },
});
