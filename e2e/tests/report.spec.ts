import { readFileSync } from "node:fs";
import path from "node:path";
import { test, expect } from "@playwright/test";

const fixtures = path.join(__dirname, "..", "fixtures");
const analysis = readFileSync(path.join(fixtures, "analysis-sample.json"), "utf8");
const resumeText = readFileSync(path.join(fixtures, "sample-resume.txt"), "utf8");
const jdText = readFileSync(path.join(fixtures, "sample-jd.txt"), "utf8");

async function runFixture(page: import("@playwright/test").Page) {
  await page.route("**/api/analyze", (route) =>
    route.fulfill({ status: 200, contentType: "application/json", body: analysis }),
  );
  await page.goto("/");
  await page.locator("#text-Resume").fill(resumeText);
  await page.locator("#text-Job-description").fill(jdText);
  await page.getByRole("button", { name: /analyse match/i }).click();
  await expect(page.locator(".score__value")).toBeVisible();
}

test("the downloaded report repeats what is on the page and says what the score is not", async ({ page }) => {
  await runFixture(page);

  const [download] = await Promise.all([
    page.waitForEvent("download"),
    page.getByRole("button", { name: /download report/i }).click(),
  ]);
  expect(download.suggestedFilename()).toMatch(/^skillsnap-match-report-\d{4}-\d{2}-\d{2}\.md$/);

  const file = await download.path();
  const report = readFileSync(file, "utf8");

  // The score and its arithmetic, exactly as displayed.
  const shown = (await page.locator(".score__value").innerText()).trim();
  expect(report).toContain(`**Score: ${shown} / 100`);
  expect(report).toMatch(/100 × \([\d.]+ earned\) ÷ \([\d.]+ available\)/);

  // Every proven skill appears with its quoted line.
  const proven = page.locator(".match--proven");
  const count = await proven.count();
  expect(count).toBeGreaterThan(0);
  for (let index = 0; index < count; index += 1) {
    const skill = (await proven.nth(index).locator(".match__skill").innerText()).trim();
    const quote = (await proven.nth(index).locator(".quote").innerText()).trim();
    expect(report).toContain(`### ${skill}`);
    expect(report).toContain(`> ${quote}`);
  }

  // It does not present the score as a judgement of a person.
  expect(report).toContain("not an assessment of the person");
  expect(report).toContain("not a hiring decision");
  expect(report).toContain("Neither document was stored");
});

test("section coverage counts the quoted lines by the section they came from", async ({ page }) => {
  await runFixture(page);

  const coverage = page.locator(".coverage");
  await expect(coverage).toBeVisible();
  const rows = coverage.locator(".coverage__row");
  expect(await rows.count()).toBeGreaterThan(0);

  // The counts add up to the number of proven skills, and nothing is invented.
  const provenCount = await page.locator(".match--proven").count();
  const counts = (await coverage.locator(".coverage__count").allInnerTexts()).map((text) => Number(text.match(/\d+/)?.[0] ?? 0));
  expect(counts.reduce((total, value) => total + value, 0)).toBe(provenCount);
});

test("the gap arithmetic adds up and is labelled as arithmetic", async ({ page }) => {
  await runFixture(page);

  const cards = page.locator(".match--gap .gap-value");
  const count = await cards.count();
  expect(count).toBeGreaterThan(0);

  const perCard = await cards.allInnerTexts();
  const values = perCard.map((text) => Number(text.match(/([\d.]+) points/)?.[1] ?? 0));
  expect(values.every((value) => value > 0 && value <= 100)).toBe(true);

  // The total is the sum of the cards, capped at what is left of 100.
  const total = await page.locator(".gap-total b").innerText();
  const shown = Number(total.match(/([\d.]+)/)?.[1]);
  const score = Number((await page.locator(".score__value").innerText()).trim());
  const expected = Math.min(100 - score, values.reduce((sum, value) => sum + value, 0));
  // The total is computed from full precision; each card is rounded for display,
  // so summing the rounded cards can differ by a few tenths.
  expect(Math.abs(shown - expected)).toBeLessThanOrEqual(0.5);

  // It does not promise an outcome.
  await expect(page.locator(".gap-total")).toContainText("not a prediction");
});
