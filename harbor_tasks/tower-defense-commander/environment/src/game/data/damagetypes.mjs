// Damage types and armor types form a small rock-paper-scissors triangle. Each
// damage type is strong against exactly one armor type and weak against exactly
// one, so matching a tower's damage type to the creeps coming down the lane is
// the core build decision.
export const DAMAGE_TYPES = ["physical", "explosive", "magic"];
export const ARMOR_TYPES = ["light", "heavy", "shielded"];

// Multiplier applied to a tower's damage given its damage type against a creep's
// armor type. physical shreds light, explosive cracks heavy, magic pierces
// shielded; each is resisted by the armor its counterpart shreds.
const CHART = {
  physical: { light: 1.5, heavy: 0.75, shielded: 1.0 },
  explosive: { light: 1.0, heavy: 1.5, shielded: 0.75 },
  magic: { light: 0.75, heavy: 1.0, shielded: 1.5 },
};

export function damageMultiplier(damageType, armorType) {
  const row = CHART[damageType];
  if (!row) throw new Error(`unknown damage type ${damageType}`);
  const mult = row[armorType];
  if (mult === undefined) throw new Error(`unknown armor type ${armorType}`);
  return mult;
}
