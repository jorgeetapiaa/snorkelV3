import { defineConfig, devices } from "@playwright/test";

export default defineConfig({
  testDir: "./e2e",
  fullyParallel: false,
  forbidOnly: true,
  retries: 0,
  workers: 1,
  reporter: "list",
  use: {
    baseURL: `http://127.0.0.1:3000`,
    trace: "off",
  },
  projects: [{ name: "chromium", use: { ...devices["Desktop Chrome"] } }],
  webServer: [
    {
      command: "python3 /app/clues_api.py",
      url: "http://127.0.0.1:5000/health",
      reuseExistingServer: true,
      timeout: 10000,
      env: { PORT: "5000" },
    },
    {
      command: "node /app/server.js",
      url: "http://127.0.0.1:3000",
      reuseExistingServer: true,
      timeout: 15000,
      env: {
        PORT: "3000",
        API_BASE_URL: "http://127.0.0.1:5000",
      },
    },
  ],
});
