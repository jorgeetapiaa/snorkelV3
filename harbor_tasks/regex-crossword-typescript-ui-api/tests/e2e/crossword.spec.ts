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

test("displays clues from API - page has regex pattern content", async ({
  page,
}) => {
  await page.goto("/");
  await expect(page.getByTestId("crossword-grid")).toBeVisible();

  const content = await page.content();
  expect(content.length).toBeGreaterThan(500);
  expect(
    content.includes("[") ||
      content.includes("(") ||
      content.includes("pattern") ||
      content.includes("clue")
  ).toBe(true);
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
