import { readFileSync } from "node:fs";
import path from "node:path";
import { test, expect } from "@playwright/test";

const fixtures = path.join(__dirname, "..", "fixtures");
const jdText = readFileSync(path.join(fixtures, "sample-jd.txt"), "utf8");
const resumeText = readFileSync(path.join(fixtures, "sample-resume.txt"), "utf8");

test.describe("documents in", () => {
  test("a PDF resume and a pasted job description reach the same buckets as text", async ({ page }) => {
    // Text path first, so the PDF result can be compared against it.
    await page.goto("/");
    await page.locator("#text-Resume").fill(resumeText);
    await page.locator("#text-Job-description").fill(jdText);
    await page.getByRole("button", { name: /analyse match/i }).click();
    await expect(page.locator(".score__value")).toBeVisible();
    const textSkills = await page.locator(".match__skill").allInnerTexts();
    const textScore = await page.locator(".score__value").innerText();

    await page.getByRole("button", { name: /^clear$/i }).click();

    // Now the same resume as a real PDF through the real extractor.
    await page.locator('input[type="file"]').first().setInputFiles(path.join(fixtures, "resume.pdf"));
    await expect(page.locator(".dropzone").first()).toContainText("resume.pdf");
    await page.locator("#text-Job-description").fill(jdText);
    await page.getByRole("button", { name: /analyse match/i }).click();
    await expect(page.locator(".score__value")).toBeVisible();

    expect((await page.locator(".score__value").innerText()).trim()).toBe(textScore.trim());
    expect((await page.locator(".match__skill").allInnerTexts()).sort()).toEqual([...textSkills].sort());

    // The parser reports what it read, with a score out of 100.
    const parse = page.locator(".card", { hasText: "What the parser read" });
    await expect(parse).toBeVisible();
    await expect(parse.locator(".parse-doc")).toHaveCount(2);
    await expect(parse.locator(".parse-doc__score").first()).toContainText("/100");
  });

  test("a DOCX resume reaches the same buckets as the same resume pasted as text", async ({ page }) => {
    await page.goto("/");
    await page.locator("#text-Resume").fill(resumeText);
    await page.locator("#text-Job-description").fill(jdText);
    await page.getByRole("button", { name: /analyse match/i }).click();
    await expect(page.locator(".score__value")).toBeVisible();
    const textScore = await page.locator(".score__value").innerText();
    const textSkills = await page.locator(".match__skill").allInnerTexts();
    const textParse = await page.locator(".parse-doc__score").first().innerText();

    await page.getByRole("button", { name: /^clear$/i }).click();

    // A real .docx: headings and list paragraphs stored the way Word stores them.
    await page.locator('input[type="file"]').first().setInputFiles(path.join(fixtures, "resume.docx"));
    await expect(page.locator(".dropzone").first()).toContainText("resume.docx");
    await page.locator("#text-Job-description").fill(jdText);
    await page.getByRole("button", { name: /analyse match/i }).click();
    await expect(page.locator(".score__value")).toBeVisible();

    expect((await page.locator(".score__value").innerText()).trim()).toBe(textScore.trim());
    expect((await page.locator(".match__skill").allInnerTexts()).sort()).toEqual([...textSkills].sort());
    expect((await page.locator(".parse-doc__score").first().innerText()).trim()).toBe(textParse.trim());
  });

  test("a file the picker does not accept is not attached", async ({ page }) => {
    await page.goto("/");
    await page.locator('input[type="file"]').first().setInputFiles({
      name: "photo.png",
      mimeType: "image/png",
      buffer: Buffer.from("not really a png"),
    });
    await expect(page.locator(".dropzone").first()).toContainText("Drop a PDF or DOCX here");
    await expect(page.getByRole("button", { name: /analyse match/i })).toBeDisabled();
  });

  test("attaching a file replaces pasted text and vice versa", async ({ page }) => {
    await page.goto("/");
    await page.locator("#text-Resume").fill(resumeText);
    await page.locator('input[type="file"]').first().setInputFiles(path.join(fixtures, "resume.pdf"));
    await expect(page.locator("#text-Resume")).toHaveValue("");
    await expect(page.locator(".dropzone").first()).toContainText("resume.pdf");

    await page.locator("#text-Resume").fill(resumeText);
    await expect(page.locator(".dropzone").first()).toContainText("Drop a PDF or DOCX here");
  });
});
