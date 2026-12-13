import { readFileSync } from "node:fs";
import path from "node:path";
import { test, expect } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";

/**
 * A real accessibility scan (axe-core, WCAG 2.1 A and AA) rather than a
 * Lighthouse score. Lighthouse reports one number; axe names the rule and the
 * element. Both the empty page and a page with an analysis rendered are scanned,
 * because most of the interface only exists after an analysis.
 */
const fixtures = path.join(__dirname, "..", "fixtures");
const analysis = readFileSync(path.join(fixtures, "analysis-sample.json"), "utf8");
const resumeText = readFileSync(path.join(fixtures, "sample-resume.txt"), "utf8");
const jdText = readFileSync(path.join(fixtures, "sample-jd.txt"), "utf8");

const TAGS = ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"];

function summarise(violations: { id: string; impact?: string | null; help: string; nodes: { target: unknown[] }[] }[]) {
  return violations.map((v) => `${v.id} (${v.impact}): ${v.help} — ${v.nodes.length} node(s), first: ${JSON.stringify(v.nodes[0]?.target)}`);
}

test("the page before an analysis has no WCAG A/AA violations", async ({ page }) => {
  await page.goto("/");
  await expect(page.locator(".hero__title")).toBeVisible();
  const results = await new AxeBuilder({ page }).withTags(TAGS).analyze();
  expect(summarise(results.violations), "axe violations on the empty page").toEqual([]);
});

test("the page with a result has no WCAG A/AA violations", async ({ page }) => {
  await page.route("**/api/analyze", (route) =>
    route.fulfill({ status: 200, contentType: "application/json", body: analysis }),
  );
  await page.goto("/");
  await page.locator("#text-Resume").fill(resumeText);
  await page.locator("#text-Job-description").fill(jdText);
  await page.getByRole("button", { name: /analyse match/i }).click();
  await expect(page.locator(".score__value")).toBeVisible();
  await expect(page.locator(".parse-doc")).toHaveCount(2);

  const results = await new AxeBuilder({ page }).withTags(TAGS).analyze();
  expect(summarise(results.violations), "axe violations with a result on screen").toEqual([]);
});

test("the error state has no WCAG A/AA violations", async ({ page }) => {
  await page.route("**/api/analyze", (route) =>
    route.fulfill({
      status: 422,
      contentType: "application/json",
      body: JSON.stringify({ error: "No skill in the job description matched the skill dictionary.", status: 422, field: null }),
    }),
  );
  await page.goto("/");
  await page.locator("#text-Resume").fill(resumeText);
  await page.locator("#text-Job-description").fill(jdText);
  await page.getByRole("button", { name: /analyse match/i }).click();
  await expect(page.locator(".state--error")).toBeVisible();

  const results = await new AxeBuilder({ page }).withTags(TAGS).analyze();
  expect(summarise(results.violations), "axe violations in the error state").toEqual([]);
});
