import { defineConfig, devices } from "@playwright/test";

export default defineConfig({
  testDir: "./e2e",
  timeout: 90_000,
  retries: 0,
  use: {
    baseURL: "http://127.0.0.1:8010",
    trace: "retain-on-failure",
  },
  webServer: {
    command: "python -m uvicorn app.main:app --host 127.0.0.1 --port 8010",
    cwd: "../backend",
    url: "http://127.0.0.1:8010/api/health",
    env: { DATABASE_URL: "sqlite:///./e2e.db" },
    reuseExistingServer: false,
    timeout: 30_000,
  },
  projects: [{ name: "chromium", use: { ...devices["Desktop Chrome"] } }],
});
