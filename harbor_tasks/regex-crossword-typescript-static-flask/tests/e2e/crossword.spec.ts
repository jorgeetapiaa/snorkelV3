import { expect, test } from "@playwright/test";

const EXPECTED_ROWS = [
  "REVENGE",
  " HIS FO",
  "UL AND ",
  "MOST UN",
  "NATURAL",
  " MURDER",
];

test("renders crossword UI contract - 6x7 grid and required data-testids", async ({
  page,
}) => {
  await page.goto("/");

  await expect(page.getByTestId("crossword-grid")).toBeVisible();

  for (let r = 0; r < 6; r++) {
    for (let c = 0; c < 7; c++) {
      await expect(page.getByTestId(`cell-${r}-${c}`)).toBeVisible();
    }
  }
  await expect(page.getByTestId("solve-btn")).toBeVisible();
  await expect(page.getByTestId("solution-display")).toBeVisible();
});

test("displays clues from API - renders patterns from /api/board", async ({
  page,
}) => {
  const [boardResponse] = await Promise.all([
    page.waitForResponse(
      (r) => r.url().includes("/api/board") && r.status() === 200
    ),
    page.goto("/"),
  ]);
  const data = await boardResponse.json();
  expect(Array.isArray(data.row_patterns)).toBe(true);
  expect(data.row_patterns.length).toBeGreaterThan(0);
  expect(Array.isArray(data.col_patterns)).toBe(true);
  expect(data.col_patterns.length).toBeGreaterThan(0);

  await expect(page.getByTestId("crossword-grid")).toBeVisible();
  await expect(page.locator("body")).toContainText(data.row_patterns[0], {
    timeout: 10000,
  });
  await expect(page.locator("body")).toContainText(data.col_patterns[0], {
    timeout: 10000,
  });
});

test("solve button populates grid with correct solution", async ({ page }) => {
  test.setTimeout(20000);
  await page.goto("/");
  await expect(page.getByTestId("crossword-grid")).toBeVisible();

  await page.getByTestId("solve-btn").click();

  await page.waitForTimeout(1500);

  const gridRows = await page.evaluate(() => {
    const parts: string[] = [];
    for (let r = 0; r < 6; r++) {
      let row = "";
      for (let c = 0; c < 7; c++) {
        const el = document.querySelector(`[data-testid="cell-${r}-${c}"]`);
        const ch = el?.textContent?.trim() || "";
        row += ch === "" || ch === "_" ? " " : ch;
      }
      parts.push(row);
    }
    return parts;
  });

  expect(gridRows.length).toBe(6);
  for (let i = 0; i < 6; i++) {
    expect(gridRows[i].length).toBe(7);
    expect(gridRows[i]).toBe(EXPECTED_ROWS[i]);
  }
});
