// Weapon classes and chassis classes form a small rock-paper-scissors triangle.
// A weapon's class is checked against the defending mech's chassis class: each
// weapon class cracks exactly one chassis and is shrugged off by exactly one, so
// loading the weapon that counters the enemy chassis (and fielding a chassis that
// resists the enemy's weapons) is the core matchup decision.
export const WEAPON_CLASSES = ["ballistic", "energy", "missile"];
export const CHASSIS_CLASSES = ["light", "medium", "heavy"];

// Attacking weapon-class multiplier against a defending chassis class.
// ballistic punches through heavy, energy melts light, missile saturates medium.
const CHART = {
  ballistic: { light: 0.5, medium: 1.0, heavy: 1.5 },
  energy: { light: 1.5, medium: 0.5, heavy: 1.0 },
  missile: { light: 1.0, medium: 1.5, heavy: 0.5 },
};

export function classMultiplier(weaponClass, chassisClass) {
  const row = CHART[weaponClass];
  if (!row) throw new Error(`unknown weapon class ${weaponClass}`);
  const mult = row[chassisClass];
  if (mult === undefined) throw new Error(`unknown chassis class ${chassisClass}`);
  return mult;
}
