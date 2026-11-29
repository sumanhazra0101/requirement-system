import { expect, test } from "@playwright/test";

// Against the API serving the fixture case: sign in, open the case, see the live flow, open the BRD.
test("sign in, open the case, see the flow, read the BRD", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("button", { name: "Sign in as Riya Reviewer" }).click();
  await expect(page.getByTestId("who")).toHaveText(/Riya Reviewer · Requirement owner/);
  await page.getByRole("link", { name: "RC-2026-0142" }).click();
  await expect(page.getByTestId("node-orchestrator")).toBeVisible();
  await expect(page.getByTestId("node-agents")).toHaveAttribute("data-status", "failed");
  await expect(page.getByTestId("event-log")).toContainText("review.request");
  await page.getByRole("navigation").getByRole("link", { name: "Documents" }).click();
  await expect(page.getByRole("heading", { name: "Business requirements: RC-2026-0142" })).toBeVisible();
});
