import { expect, test } from "@playwright/test";

test("winning guess updates feedback for seeded game", async ({ page }) => {
  await page.goto("/");
  await expect(page.locator("#mastermind-app")).toBeVisible();
  await page.locator("#mastermind-seed").fill("42");
  await page.locator("#mastermind-new-game").click();
  await expect(page.locator("#mastermind-feedback")).toContainText("Game started");
  await page.locator("#mastermind-guess-input").fill("3,0,1,1");
  await page.locator("#mastermind-submit-guess").click();
  await expect(page.locator("#mastermind-feedback")).toContainText("You won");
});
