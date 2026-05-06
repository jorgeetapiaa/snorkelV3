import { expect, test } from "@playwright/test";

const API_BOARD = "http://127.0.0.1:5000/api/board";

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
  request,
}) => {
  const boardResponse = await request.get(API_BOARD);
  expect(boardResponse.ok()).toBeTruthy();
  const data = await boardResponse.json();
  expect(Array.isArray(data.row_patterns)).toBe(true);
  expect(data.row_patterns.length).toBeGreaterThan(0);
  expect(Array.isArray(data.col_patterns)).toBe(true);
  expect(data.col_patterns.length).toBeGreaterThan(0);

  await page.goto("/");

  await expect(page.getByTestId("crossword-grid")).toBeVisible();
  for (const pattern of data.row_patterns) {
    await expect(page.locator("body")).toContainText(pattern, {
      timeout: 15000,
    });
  }
  for (const pattern of data.col_patterns) {
    await expect(page.locator("body")).toContainText(pattern, {
      timeout: 15000,
    });
  }
});

test("solve button populates grid with correct solution", async ({
  page,
  request,
}) => {
  test.setTimeout(30000);
  const boardResponse = await request.get(API_BOARD);
  expect(boardResponse.ok()).toBeTruthy();
  const board = await boardResponse.json();

  await page.goto("/");
  await expect(page.getByTestId("crossword-grid")).toBeVisible();
  await expect(page.getByTestId("solution-display")).toBeVisible();
  for (let r = 0; r < 6; r++) {
    for (let c = 0; c < 7; c++) {
      await expect(page.getByTestId(`cell-${r}-${c}`)).toBeVisible();
    }
  }

  const requiredTestIds = [
    "crossword-grid",
    "solve-btn",
    "solution-display",
    ...Array.from({ length: 6 }, (_row, r) =>
      Array.from({ length: 7 }, (_col, c) => `cell-${r}-${c}`)
    ).flat(),
  ];
  const beforeDom = await page.evaluate((testIds) => {
    const grid = document.querySelector('[data-testid="crossword-grid"]');
    return {
      gridChildCount: grid?.childElementCount ?? -1,
      counts: testIds.map((testId) => ({
        testId,
        count: document.querySelectorAll(`[data-testid="${testId}"]`).length,
      })),
    };
  }, requiredTestIds);

  await page.getByTestId("solve-btn").click();

  await expect(page.getByTestId("cell-0-0")).toHaveText(/./, { timeout: 15000 });

  const afterDom = await page.evaluate((testIds) => {
    const grid = document.querySelector('[data-testid="crossword-grid"]');
    return {
      gridChildCount: grid?.childElementCount ?? -1,
      counts: testIds.map((testId) => ({
        testId,
        count: document.querySelectorAll(`[data-testid="${testId}"]`).length,
      })),
    };
  }, requiredTestIds);
  expect(afterDom).toEqual(beforeDom);
  await expect(page.getByTestId("solution-display")).toBeVisible();

  const gridRows = await page.evaluate(() => {
    const parts: string[] = [];
    for (let r = 0; r < 6; r++) {
      let row = "";
      for (let c = 0; c < 7; c++) {
        const el = document.querySelector(`[data-testid="cell-${r}-${c}"]`);
        const raw = (el?.textContent ?? "").trim();
        row += raw.length > 0 ? raw[0] : "";
      }
      parts.push(row);
    }
    return parts;
  });

  expect(gridRows.length).toBe(6);
  for (let i = 0; i < 6; i++) {
    expect(gridRows[i].length).toBe(7);
    const rowForMatch = gridRows[i].replace(/-/g, " ");
    expect(rowForMatch).toMatch(
      new RegExp(`^(?:${board.row_patterns[i]})$`)
    );
  }
  for (let c = 0; c < 7; c++) {
    const col = gridRows
      .map((row) => (row[c] === "-" ? " " : row[c]))
      .join("");
    expect(col).toMatch(new RegExp(`^(?:${board.col_patterns[c]})$`));
  }
});
