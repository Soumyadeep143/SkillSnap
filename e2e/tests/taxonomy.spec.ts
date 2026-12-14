import { readFileSync } from "node:fs";
import path from "node:path";
import { test, expect } from "@playwright/test";

const fixtures = path.join(__dirname, "..", "fixtures");
const analysis = readFileSync(path.join(fixtures, "analysis-sample.json"), "utf8");
const resumeText = readFileSync(path.join(fixtures, "sample-resume.txt"), "utf8");
const jdText = readFileSync(path.join(fixtures, "sample-jd.txt"), "utf8");

test("the dictionary is inspectable, and an unknown skill is reported as unknown", async ({ page }) => {
  await page.goto("/");
  const card = page.locator(".card", { hasText: "What it can recognise" });
  await expect(card).toBeVisible();
  await card.getByRole("button", { name: /show the dictionary/i }).click();

  // Counts come from the API, not from the markup.
  await expect(card.locator(".eval-stat__value").first()).toHaveText(/^\d+$/);
  const skills = Number(await card.locator(".eval-stat__value").first().innerText());
  expect(skills).toBeGreaterThan(50);

  // A skill the dictionary knows is findable by name and by alias.
  await card.getByLabel(/filter the dictionary/i).fill("kubernetes");
  await expect(card.locator("tbody tr")).toHaveCount(1);
  await expect(card.locator("tbody tr").first()).toContainText("Kubernetes");

  await card.getByLabel(/filter the dictionary/i).fill("k8s");
  await expect(card.locator("tbody tr")).toHaveCount(1);

  // A skill it does not know says so, rather than silently scoring zero.
  await card.getByLabel(/filter the dictionary/i).fill("cobol");
  await expect(card.locator("tbody tr")).toHaveCount(0);
  await expect(card.locator(".method").last()).toContainText("cannot see it");
});

test("the score states its bands, so the number is readable without the docs", async ({ page }) => {
  await page.route("**/api/analyze", (route) =>
    route.fulfill({ status: 200, contentType: "application/json", body: analysis }),
  );
  await page.goto("/");
  await page.locator("#text-Resume").fill(resumeText);
  await page.locator("#text-Job-description").fill(jdText);
  await page.getByRole("button", { name: /analyse match/i }).click();
  await expect(page.locator(".score__value")).toBeVisible();

  const bands = page.locator(".method", { hasText: "Bands:" });
  await expect(bands).toContainText("75 and above reads strong");
  await expect(bands).toContainText("55 and above reads partial");
  await expect(bands).toContainText("below that reads weak");
  await expect(bands).toContainText("nothing else");
});
