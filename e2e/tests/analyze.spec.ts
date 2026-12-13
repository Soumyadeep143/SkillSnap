import { test, expect } from "@playwright/test";

test.describe("the analysis flow", () => {
  test("sample pair produces a score, disjoint buckets and a quoted line per proven skill", async ({ page }) => {
    await page.goto("/");
    await page.getByRole("button", { name: /load a sample pair/i }).click();
    await expect(page.locator("#text-Resume")).not.toHaveValue("");
    await expect(page.locator("#text-Job-description")).not.toHaveValue("");

    await page.getByRole("button", { name: /analyse match/i }).click();
    await expect(page.locator(".score__value")).toBeVisible();

    // The published score is exactly the arithmetic printed next to it.
    const shown = parseFloat(await page.locator(".score__value").innerText());
    const formula = await page.locator(".formula").innerText();
    const parts = formula.match(/100 × \(([\d.]+) earned\) ÷ \(([\d.]+) available\)/);
    expect(parts, `formula not found in: ${formula}`).not.toBeNull();
    const computed = Math.round((100 * Number(parts![1])) / Number(parts![2]) * 10) / 10;
    expect(shown).toBeCloseTo(computed, 1);

    // Every proven skill quotes a resume line and names where it came from.
    const provenBucket = page.locator(".bucket", { has: page.locator("#proven-heading") });
    const proven = provenBucket.locator(".match--proven");
    const provenCount = await proven.count();
    expect(provenCount).toBeGreaterThan(0);
    for (let index = 0; index < provenCount; index += 1) {
      await expect(proven.nth(index).locator(".quote")).not.toBeEmpty();
      await expect(proven.nth(index).locator(".quote__where")).toContainText(/resume line \d+/);
      await expect(proven.nth(index).locator(".jd-line")).toContainText("Job asks:");
    }

    // The two buckets are disjoint and cover every requirement.
    const provenSkills = (await proven.locator(".match__skill").allInnerTexts()).map((text) => text.trim());
    const gapBucket = page.locator(".bucket", { has: page.locator("#gap-heading") });
    const gaps = gapBucket.locator(".match--gap");
    const gapSkills = (await gaps.locator(".match__skill").allInnerTexts()).map((text) => text.trim());
    expect(provenSkills.filter((skill) => gapSkills.includes(skill))).toEqual([]);

    const counts = await page.locator(".count__value").allInnerTexts();
    expect(Number(counts[0])).toBe(provenSkills.length);
    expect(Number(counts[1]) + Number(counts[2])).toBe(gapSkills.length);

    // A not-proven card says why: a bare skills list, or no line at all.
    const gapTags = await gaps.locator(".tag").allInnerTexts();
    expect(gapTags.some((tag) => /no line|listed only/i.test(tag))).toBe(true);

    // The evidence ledger repeats each proven line with its line number.
    const ledger = page.locator(".ledger__row");
    expect(await ledger.count()).toBe(provenSkills.length);
    await expect(ledger.first().locator(".ledger__num")).toContainText(/line \d+/);
    await expect(ledger.first().locator(".ledger__line")).not.toBeEmpty();
  });

  test("a job description the dictionary cannot read is refused with a reason", async ({ page }) => {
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
    await expect(error.getByRole("button", { name: /try again/i })).toBeVisible();
    // No score is shown for a pair that was never scored.
    await expect(page.locator(".score__value")).toHaveCount(0);
  });

  test("clear empties both documents and the results", async ({ page }) => {
    await page.goto("/");
    await page.getByRole("button", { name: /load a sample pair/i }).click();
    await page.getByRole("button", { name: /analyse match/i }).click();
    await expect(page.locator(".score__value")).toBeVisible();

    await page.getByRole("button", { name: /^clear$/i }).click();
    await expect(page.locator("#text-Resume")).toHaveValue("");
    await expect(page.locator("#text-Job-description")).toHaveValue("");
    await expect(page.locator(".score__value")).toHaveCount(0);
    await expect(page.getByRole("button", { name: /analyse match/i })).toBeDisabled();
  });
});
