import { defineConfig } from "@playwright/test";

// The smoke test runs the UI against the API serving a fixture case (tests/api/serve_fixture.py), on ports of its own.
export default defineConfig({
  testDir: "e2e",
  outputDir: "node_modules/.playwright-results",
  reporter: "list",
  use: { baseURL: "http://localhost:5174" },
  webServer: [
    { command: "cd .. && REQAGENT_TEST_DB=reqagent_test_api uv run python -m tests.api.serve_fixture --port 8010",
      url: "http://localhost:8010/api/people", reuseExistingServer: false, timeout: 60_000 },
    { command: "REQAGENT_API=http://localhost:8010 npx vite --port 5174 --strictPort",
      url: "http://localhost:5174", reuseExistingServer: false, timeout: 60_000 },
  ],
});
