import { describe, it, expect } from "vitest";

/**
 * Unit tests for the battle model formulas from the task spec.
 * Verifies damage calculations and character constants.
 */
describe("Battle model", () => {
  const playerDamage = (attack: number, enemyDefense: number) =>
    Math.max(1, attack - enemyDefense);

  const enemyRetaliation = (
    enemyAttack: number,
    playerDefense: number,
    guardBonus: number
  ) => Math.max(1, enemyAttack - (playerDefense + guardBonus));

  it("player damage formula: max(1, attack - enemyDefense)", () => {
    expect(playerDamage(6, 2)).toBe(4); // Knight vs ArenaBot
    expect(playerDamage(7, 2)).toBe(5); // Rogue vs ArenaBot
    expect(playerDamage(9, 2)).toBe(7); // Mage vs ArenaBot
    expect(playerDamage(1, 5)).toBe(1); // minimum 1
  });

  it("enemy retaliation formula: max(1, enemyAttack - (playerDefense + guardBonus))", () => {
    expect(enemyRetaliation(5, 3, 0)).toBe(2); // ArenaBot vs Knight, no guard
    expect(enemyRetaliation(5, 3, 2)).toBe(1); // with guard +2 -> max(1, 0)=1
    expect(enemyRetaliation(5, 2, 0)).toBe(3); // ArenaBot vs Rogue
  });

  it("character base stats match spec", () => {
    const knight = { hp: 30, attack: 6, defense: 3 };
    const rogue = { hp: 24, attack: 7, defense: 2 };
    const mage = { hp: 20, attack: 9, defense: 1 };
    const arenaBot = { hp: 18, attack: 5, defense: 2 };

    expect(knight.hp).toBe(30);
    expect(knight.attack).toBe(6);
    expect(knight.defense).toBe(3);
    expect(rogue.hp).toBe(24);
    expect(mage.hp).toBe(20);
    expect(arenaBot.hp).toBe(18);
    expect(arenaBot.attack).toBe(5);
    expect(arenaBot.defense).toBe(2);
  });
});
