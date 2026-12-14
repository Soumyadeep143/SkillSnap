import { test, expect } from "@playwright/test";

test.describe("the developer API", () => {
  test("the section lists exactly the endpoints the contract serves", async ({ page, request }) => {
    const response = await request.get("/api/openapi.json");
    expect(response.status()).toBe(200);
    const spec = await response.json();
    expect(spec.openapi).toMatch(/^3\.1/);
    expect(Object.keys(spec.paths)).toContain("/api/analyze");

    await page.goto("/");
    const section = page.locator("section", { has: page.getByRole("heading", { name: "Use it from a script" }) });
    await expect(section).toBeVisible();

    const listed = await section.locator(".api-table tbody tr td[data-label='Path']").allInnerTexts();
    expect(listed.map((path) => path.trim()).sort()).toEqual(Object.keys(spec.paths).sort());

    await expect(section.getByRole("link", { name: "OpenAPI contract" })).toHaveAttribute("href", /\/api\/openapi\.json$/);
  });

  test("the section says what the API does not do", async ({ page }) => {
    await page.goto("/");
    const section = page.locator("section", { has: page.getByRole("heading", { name: "Use it from a script" }) });
    const text = (await section.innerText()).toLowerCase();
    expect(text).toContain("nothing is stored");
    expect(text).toContain("not a hiring decision");
    expect(text).toContain("do not use it to rank or reject candidates");
    // The cold-start caveat has to be visible, or the first call looks broken.
    expect(text).toContain("cold start");
  });

  test("the documented call actually works", async ({ request }) => {
    const sample = await (await request.get("/api/sample")).json();
    const response = await request.post("/api/analyze", {
      data: { resume_text: sample.resume_text, jd_text: sample.jd_text },
    });
    expect(response.status()).toBe(200);
    const body = await response.json();
    expect(body.score.value).toBeGreaterThan(0);
    expect(body.score.method).toBeTruthy();
    expect(body.proven[0].evidence.length).toBeGreaterThan(0);
    expect(response.headers()["cache-control"]).toBe("no-store");
  });
});
