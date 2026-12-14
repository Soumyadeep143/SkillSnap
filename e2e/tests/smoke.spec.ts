import { test, expect } from "@playwright/test";

test.describe("the page itself", () => {
  test("loads with the hero, the measured chip and the evaluation panel", async ({ page }) => {
    const consoleErrors: string[] = [];
    page.on("console", (message) => {
      if (message.type() === "error") consoleErrors.push(message.text());
    });
    page.on("pageerror", (error) => consoleErrors.push(String(error)));

    await page.goto("/");
    await expect(page).toHaveTitle(/SkillSnap/);
    await expect(page.getByRole("heading", { level: 1 })).toContainText("prove");

    // The header chip and the panel are both served from /api/evaluation.
    await expect(page.locator(".chip--proof")).toContainText("measured accuracy");
    await expect(page.locator(".chip--proof")).toContainText("5 pairs");

    const panel = page.locator(".card", { hasText: "Measured on a labelled test set" });
    await expect(panel).toBeVisible();
    await expect(panel.locator(".eval-stat__value").first()).toHaveText("94.9%");
    await expect(panel.locator(".eval-stat__value").nth(3)).toHaveText("5/5");
    await expect(panel.locator(".method").last()).toContainText("written alongside the skill dictionary");

    // The one pair it fails is shown, not hidden.
    await expect(panel.locator(".mismatch").first()).toBeVisible();

    expect(consoleErrors).toEqual([]);
  });

  test("states that nothing is stored, next to the inputs", async ({ page }) => {
    await page.goto("/");
    const note = page.locator(".privacy-note");
    await expect(note).toBeVisible();
    await expect(note).toContainText("Neither document is stored");
    await expect(note).toContainText("no copy to delete and none to leak");
  });

  test("states its limits in the footer and links the repository", async ({ page }) => {
    await page.goto("/");
    const footer = page.locator("footer");
    await expect(footer).toContainText("No language model is involved in the score");
    await expect(footer).toContainText("single-letter language names");
    await expect(footer.getByRole("link", { name: "Repository" })).toHaveAttribute(
      "href",
      "https://github.com/Soumyadeep143/SkillSnap",
    );
  });
});
