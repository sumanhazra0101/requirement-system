import { expect, test } from "@playwright/test";

// Screenshots of the main screens, into ui/screenshots/.
const C = "/cases/RC-2026-0142";
const shot = (name: string) => ({ path: `screenshots/${name}.png`, fullPage: true });

test.use({ viewport: { width: 1440, height: 900 } });

test("main screens", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByRole("button", { name: "Sign in as Riya Reviewer" })).toBeVisible();
  await page.screenshot(shot("01-sign-in"));
  await page.getByRole("button", { name: "Sign in as Riya Reviewer" }).click();
  await expect(page.getByRole("link", { name: "RC-2026-0142" })).toBeVisible();
  await page.screenshot(shot("02-cases"));
  await page.goto(`${C}/flow`);
  await expect(page.getByTestId("node-orchestrator")).toBeVisible();
  await page.screenshot(shot("03-live-flow"));
  for (const group of ["Ingestion", "Agents", "Context", "Review and publishing"]) await page.getByLabel(`Open ${group}`).click();
  await page.getByRole("button", { name: "Fit View" }).click();
  await page.waitForTimeout(400);
  await page.screenshot(shot("04-live-flow-expanded"));
  await page.goto(C);
  await expect(page.getByTestId("timeline")).toBeVisible();
  await page.screenshot(shot("05-runs-and-timeline"));
  await page.goto(`${C}/documents`);
  await expect(page.getByRole("heading", { name: "Business requirements: RC-2026-0142" })).toBeVisible();
  await page.screenshot(shot("06-documents"));
  await page.goto(`${C}/review`);
  await expect(page.getByRole("button", { name: "Approve" })).toBeVisible();
  await page.screenshot(shot("07-review"));
  await page.goto(`${C}/traces`);
  await expect(page.getByRole("link", { name: "Open in Jaeger" })).toBeVisible();
  await page.screenshot(shot("08-traces"));
  await page.getByLabel("Switch user").selectOption("u-sub-1");
  await expect(page.getByTestId("who")).toHaveText(/Sam Submitter/);
  await page.goto("/submit");
  await expect(page.getByRole("button", { name: "Submit" })).toBeVisible();
  await page.screenshot(shot("09-submit"));
  await page.goto("/knowledge");
  await expect(page.getByRole("heading", { name: "Knowledge base" })).toBeVisible();
  await page.screenshot(shot("10-knowledge"));
});
