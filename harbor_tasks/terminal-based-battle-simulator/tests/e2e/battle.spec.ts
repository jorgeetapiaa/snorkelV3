import { expect, test, type Page } from "@playwright/test";
import { existsSync, readFileSync } from "node:fs";

const summaryPath = "/app/output/battle_summary.json";

async function selectKnightAndStart(page: Page) {
  await page.getByTestId("character-select").selectOption("Knight");
  await page.getByTestId("start-battle-btn").click();
}

test("renders terminal battle simulator UI contract", async ({ page }) => {
  await page.goto("/");

  await expect(page.getByTestId("app-title")).toHaveText("Terminal Battle Simulator");
  await expect(page.getByTestId("character-select")).toBeVisible();
  await expect(page.getByTestId("start-battle-btn")).toBeVisible();
  await expect(page.getByTestId("player-hp")).toBeVisible();
  await expect(page.getByTestId("enemy-hp")).toBeVisible();
  await expect(page.getByTestId("player-attack")).toBeVisible();
  await expect(page.getByTestId("player-defense")).toBeVisible();
  await expect(page.getByTestId("upgrade-points")).toHaveText("0");
  await expect(page.getByTestId("battle-log")).toBeVisible();
});

test("battle actions are deterministic and victory grants points", async ({ page }) => {
  await page.goto("/");
  await selectKnightAndStart(page);

  await expect(page.getByTestId("player-hp")).toHaveText("30");
  await expect(page.getByTestId("enemy-hp")).toHaveText("18");
  await expect(page.getByTestId("player-attack")).toHaveText("6");
  await expect(page.getByTestId("player-defense")).toHaveText("3");

  await page.getByTestId("action-attack").click();
  await expect(page.getByTestId("enemy-hp")).toHaveText("14");
  await expect(page.getByTestId("player-hp")).toHaveText("28");

  await page.getByTestId("action-attack").click();
  await page.getByTestId("action-attack").click();
  await page.getByTestId("action-attack").click();
  await page.getByTestId("action-attack").click();

  await expect(page.getByTestId("enemy-hp")).toHaveText("0");
  await expect(page.getByTestId("battle-result")).toHaveText("Victory");
  await expect(page.getByTestId("upgrade-points")).toHaveText("2");
  await expect(page.getByTestId("battle-log")).toContainText("Player attack dealt 4");
});

test("attack upgrade applies and summary file is persisted", async ({ page }) => {
  await page.goto("/");
  await selectKnightAndStart(page);

  for (let i = 0; i < 5; i += 1) {
    await page.getByTestId("action-attack").click();
  }
  await expect(page.getByTestId("battle-result")).toHaveText("Victory");
  await expect(page.getByTestId("upgrade-points")).toHaveText("2");

  await page.getByTestId("upgrade-attack-btn").click();
  await expect(page.getByTestId("player-attack")).toHaveText("7");
  await expect(page.getByTestId("upgrade-points")).toHaveText("1");

  await page.getByTestId("start-battle-btn").click();
  await page.getByTestId("action-attack").click();
  await expect(page.getByTestId("enemy-hp")).toHaveText("13");

  await page.getByTestId("save-summary-btn").click();

  await expect
    .poll(() => existsSync(summaryPath), {
      message: "Expected /app/output/battle_summary.json to exist after saving summary",
    })
    .toBeTruthy();

  const summaryRaw = readFileSync(summaryPath, "utf8");
  const summary = JSON.parse(summaryRaw) as {
    selectedCharacter: string;
    wins: number;
    upgradesApplied: { attack: number };
    finalStats: { hp: number; attack: number; defense: number };
    battleLogLength: number;
  };

  expect(summary.selectedCharacter).toBe("Knight");
  expect(summary.wins).toBeGreaterThanOrEqual(1);
  expect(summary.upgradesApplied.attack).toBe(1);
  expect(summary.finalStats.attack).toBe(7);
  expect(summary.finalStats.defense).toBe(3);
  expect(summary.battleLogLength).toBeGreaterThan(0);
});
