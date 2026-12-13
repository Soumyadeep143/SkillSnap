import { defineConfig } from "@playwright/test";

/**
 * Runs against a URL you name, so the same suite is used on a local server and
 * on the deployed one:
 *
 *   SKILLSNAP_BASE_URL=https://skillsnap-soumyadeep.vercel.app npx playwright test
 *
 * Timeouts are generous because the API is a free Render instance that sleeps
 * when idle: the first analysis after a quiet spell waits for a cold start.
 */
const baseURL = process.env.SKILLSNAP_BASE_URL ?? "http://127.0.0.1:5000";

export default defineConfig({
  testDir: "./tests",
  timeout: 180_000,
  expect: { timeout: 90_000 },
  fullyParallel: false,
  // One worker: the API allows 12 analyses per minute per address, and the
  // suite is about correctness, not throughput.
  workers: 1,
  retries: 1,
  reporter: [["list"], ["json", { outputFile: "results/report.json" }], ["html", { open: "never", outputFolder: "results/html" }]],
  use: {
    baseURL,
    browserName: "chromium",
    launchOptions: {
      // Use the machine's Chrome when one is installed, so no browser download is needed.
      executablePath: process.env.CHROME_PATH || undefined,
      args: ["--no-sandbox"],
    },
    trace: "retain-on-failure",
    screenshot: "only-on-failure",
  },
});
