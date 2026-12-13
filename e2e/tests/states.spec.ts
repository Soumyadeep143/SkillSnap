import { test, expect } from "@playwright/test";

test.describe("empty, loading and error states", () => {
  test("empty state says what is needed and keeps the button disabled", async ({ page }) => {
    await page.goto("/");
    const button = page.getByRole("button", { name: /analyse match/i });
    await expect(button).toBeDisabled();
    await expect(page.locator(".status")).toContainText("Both documents need at least 40 characters, or a file.");
    await expect(page.locator(".score__value")).toHaveCount(0);
  });

  test("text that is too short is not enough", async ({ page }) => {
    await page.goto("/");
    await page.locator("#text-Resume").fill("Python, Flask");
    await page.locator("#text-Job-description").fill("Python wanted");
    await expect(page.getByRole("button", { name: /analyse match/i })).toBeDisabled();
    await page.locator("#text-Resume").fill("Built payment services in Python and Flask for three years.");
    await page.locator("#text-Job-description").fill("Requirements: strong Python experience in production.");
    await expect(page.getByRole("button", { name: /analyse match/i })).toBeEnabled();
  });

  test("a job description with no known skill is refused with a reason, not a score", async ({ page }) => {
    await page.goto("/");
    await page.locator("#text-Resume").fill(
      "EXPERIENCE\n- Six years maintaining warehouse equipment and delivery routes in Pune.\nEDUCATION\nDiploma, 2019",
    );
    await page.locator("#text-Job-description").fill(
      "Forklift operator wanted. Must weld aluminium, drive a delivery van and hold a valid licence.",
    );
    await page.getByRole("button", { name: /analyse match/i }).click();

    const error = page.locator(".state--error");
    await expect(error).toBeVisible();
    await expect(error.locator(".state__title")).toHaveText("Analysis failed");
    await expect(error.locator(".state__body")).toContainText("matched the skill dictionary");
    await expect(error.locator(".state__body")).toContainText("not a verdict on the job");
    await expect(error.getByRole("button", { name: /try again/i })).toBeVisible();
    await expect(page.locator(".score__value")).toHaveCount(0);
  });

  test("a scanned PDF is reported as unreadable instead of scoring nothing", async ({ page }) => {
    await page.goto("/");
    // A PDF with a page and no text layer: what a scan looks like to the parser.
    const blankPdf = Buffer.from(
      "%PDF-1.4\n1 0 obj<</Type/Catalog/Pages 2 0 R>>endobj\n2 0 obj<</Type/Pages/Kids[3 0 R]/Count 1>>endobj\n" +
        "3 0 obj<</Type/Page/Parent 2 0 R/MediaBox[0 0 595 842]>>endobj\ntrailer<</Root 1 0 R>>\n%%EOF\n",
    );
    await page.locator('input[type="file"]').first().setInputFiles({
      name: "scanned-resume.pdf",
      mimeType: "application/pdf",
      buffer: blankPdf,
    });
    await page.locator("#text-Job-description").fill("Requirements\n- Strong Python experience.\n- PostgreSQL");
    await page.getByRole("button", { name: /analyse match/i }).click();

    const error = page.locator(".state--error");
    await expect(error).toBeVisible();
    await expect(error.locator(".state__body")).toContainText(/scan|No text could be extracted|PDF/i);
    await expect(page.locator(".score__value")).toHaveCount(0);
  });

  test("the loading state names the work it is doing", async ({ page }) => {
    await page.goto("/");
    await page.getByRole("button", { name: /load a sample pair/i }).click();
    await page.getByRole("button", { name: /analyse match/i }).click();
    // The button and the status line both change while the request is open.
    await expect(page.getByRole("button", { name: /reading both documents/i })).toBeVisible();
    await expect(page.locator(".status")).toContainText(/Extracting lines, matching skills, scoring|Still working/);
    await expect(page.locator(".score__value")).toBeVisible();
  });
});
