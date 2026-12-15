import { readFileSync, mkdirSync } from "node:fs";
import path from "node:path";
import { test, expect, type Page } from "@playwright/test";

/**
 * The twelve viewports the project is measured at, small phone to desktop.
 * The analysis response is replayed from a real captured one (fixtures/analysis-sample.json)
 * so this file measures layout, not the API, and does not spend the live rate limit.
 */
const VIEWPORTS: [number, number, string][] = [
  [320, 568, "small mobile"],
  [360, 800, "standard mobile"],
  [375, 812, "mobile"],
  [390, 844, "mobile"],
  [430, 932, "large mobile"],
  [600, 960, "small tablet"],
  [768, 1024, "tablet"],
  [1024, 768, "large tablet"],
  [1280, 800, "laptop"],
  [1366, 768, "laptop"],
  [1440, 900, "desktop"],
  [1920, 1080, "desktop"],
];

const fixtures = path.join(__dirname, "..", "fixtures");
const analysis = readFileSync(path.join(fixtures, "analysis-sample.json"), "utf8");
const resumeText = readFileSync(path.join(fixtures, "sample-resume.txt"), "utf8");
const jdText = readFileSync(path.join(fixtures, "sample-jd.txt"), "utf8");
const screens = path.join(__dirname, "..", "results", "screens");

async function expectNoHorizontalOverflow(page: Page, label: string) {
  const result = await page.evaluate(() => {
    const viewportWidth = window.innerWidth;
    const offenders: string[] = [];
    // A visually-hidden helper box (the screen-reader table header, the skip
    // link) keeps its children laid out at full width inside a 1px clipped
    // container. They are not on screen, so they are not overflow.
    const insideHiddenBox = (element: Element): boolean => {
      let node: Element | null = element;
      while (node && node !== document.body) {
        const style = getComputedStyle(node);
        if (style.position === "absolute" || style.position === "fixed") {
          const box = node.getBoundingClientRect();
          if (box.width <= 2 || box.height <= 2) return true;
        }
        node = node.parentElement;
      }
      return false;
    };
    for (const element of Array.from(document.querySelectorAll("body *"))) {
      if (element.classList.contains("sr-only") || element.closest(".sr-only")) continue;
      if (insideHiddenBox(element)) continue;
      // A deliberately scrollable table is allowed to be wider than its box;
      // anything else past the right edge is a layout bug.
      const scroller = element.closest(".table-scroll") as HTMLElement | null;
      if (scroller && scroller.scrollWidth > scroller.clientWidth + 1) continue;
      const rect = element.getBoundingClientRect();
      if (rect.width === 0 && rect.height === 0) continue;
      if (rect.right > viewportWidth + 1 || rect.left < -1) {
        offenders.push(
          `${element.tagName.toLowerCase()}.${String(element.className).slice(0, 40)} right=${Math.round(rect.right)}`,
        );
      }
    }
    return {
      overflow: document.documentElement.scrollWidth - viewportWidth,
      offenders: offenders.slice(0, 6),
    };
  });
  expect(result.overflow, `${label}: page is ${result.overflow}px wider than the viewport`).toBeLessThanOrEqual(0);
  expect(result.offenders, `${label}: elements past the edge`).toEqual([]);
}

for (const [width, height, name] of VIEWPORTS) {
  test(`${name} ${width}x${height}: no horizontal overflow, empty and with results`, async ({ page }) => {
    mkdirSync(screens, { recursive: true });
    await page.setViewportSize({ width, height });
    await page.route("**/api/analyze", (route) =>
      route.fulfill({ status: 200, contentType: "application/json", body: analysis }),
    );

    await page.goto("/");
    await expect(page.locator(".hero__title")).toBeVisible();
    await expectNoHorizontalOverflow(page, `${width}x${height} empty`);

    await page.locator("#text-Resume").fill(resumeText);
    await page.locator("#text-Job-description").fill(jdText);
    await page.getByRole("button", { name: /analyse match/i }).click();
    await expect(page.locator(".score__value")).toBeVisible();
    await expect(page.locator(".parse-doc")).toHaveCount(2);
    await expectNoHorizontalOverflow(page, `${width}x${height} with results`);

    await page.screenshot({ path: path.join(screens, `${width}x${height}.png`), fullPage: true });

    if (width <= 760) {
      // Touch targets: every visible control is at least 40px tall.
      const tooSmall = await page.evaluate(() =>
        Array.from(document.querySelectorAll("button, a.chip, input[type=file]"))
          .filter((element) => {
            // The file input is a screen-reader-only 1px box; the button next to
            // it is the thing a thumb presses.
            if (element.classList.contains("sr-only")) return false;
            const rect = element.getBoundingClientRect();
            return rect.width > 1 && rect.height > 1 && rect.height < 40;
          })
          .map((element) => `${element.tagName.toLowerCase()}:${(element.textContent || "").trim().slice(0, 24)}`),
      );
      expect(tooSmall, `${width}x${height}: controls under 40px tall`).toEqual([]);

      // Standalone links (the repository and the API contract) are not buttons:
      // WCAG 2.2 AA 2.5.8 gives them a 24px floor, and the footer and API note
      // are where a 19px and a 15px link used to sit.
      const thinLinks = await page.evaluate(() =>
        Array.from(document.querySelectorAll(".footer a, .api-note a"))
          .filter((element) => {
            const rect = element.getBoundingClientRect();
            return rect.width > 1 && rect.height > 1 && rect.height < 24;
          })
          .map((element) => `${element.tagName.toLowerCase()}:${(element.textContent || "").trim().slice(0, 24)}`),
      );
      expect(thinLinks, `${width}x${height}: links under 24px tall`).toEqual([]);
    }
  });
}

test("390x844: the evaluation table becomes labelled cards, not a sideways scroll", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.route("**/api/analyze", (route) =>
    route.fulfill({ status: 200, contentType: "application/json", body: analysis }),
  );
  await page.goto("/");

  const table = page.locator(".table--stack");
  await expect(table).toBeVisible();
  const headerHidden = await page.evaluate(() => {
    const head = document.querySelector(".table--stack thead");
    return head ? getComputedStyle(head).position : "none";
  });
  expect(headerHidden).toBe("absolute");

  const label = await page.evaluate(() => {
    const cell = document.querySelector(".table--stack td[data-label]");
    return cell ? getComputedStyle(cell, "::before").content : "";
  });
  expect(label).toContain("Pair");

  const scroll = await page.evaluate(() => {
    const box = document.querySelector(".table-scroll") as HTMLElement | null;
    return box ? box.scrollWidth - box.clientWidth : 0;
  });
  expect(scroll).toBeLessThanOrEqual(1);
});
