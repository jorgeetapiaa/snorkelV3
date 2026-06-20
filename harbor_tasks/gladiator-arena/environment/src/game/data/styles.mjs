// Weapon damage types and armor classes form a small rock-paper-scissors
// triangle. Each armor class is beaten by exactly one weapon type and resists
// exactly one, so picking a technique whose weapon counters the opponent's armor
// (and fielding armor that resists the opponent's weapons) is the core matchup
// decision.
export const WEAPONS = ["slash", "pierce", "blunt"];
export const ARMORS = ["light", "medium", "heavy"];

// Attacking-weapon multiplier against a defending armor class.
// slash beats light, pierce beats heavy, blunt beats medium.
const CHART = {
  slash: { light: 1.5, medium: 1.0, heavy: 0.5 },
  pierce: { light: 1.0, medium: 0.5, heavy: 1.5 },
  blunt: { light: 0.5, medium: 1.5, heavy: 1.0 },
};

export function weaponMultiplier(weapon, armor) {
  const row = CHART[weapon];
  if (!row) throw new Error(`unknown weapon ${weapon}`);
  const mult = row[armor];
  if (mult === undefined) throw new Error(`unknown armor ${armor}`);
  return mult;
}
