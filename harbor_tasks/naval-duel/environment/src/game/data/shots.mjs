// Shot families and hull rates form a small rock-paper-scissors triangle. Each
// hull rate is cracked open by exactly one shot family and shrugs off exactly
// one, so loading the shot that counters the enemy hull (and fielding a hull
// rate that resists the enemy's loadout) is the core matchup decision.
export const SHOTS = ["round", "bar", "grape"];
export const RATES = ["light", "medium", "heavy"];

// Attacking shot-family multiplier against a defending hull rate.
// round cracks heavy, bar dismasts medium, grape shreds light.
const CHART = {
  round: { light: 1.0, medium: 0.5, heavy: 1.5 },
  bar: { light: 0.5, medium: 1.5, heavy: 1.0 },
  grape: { light: 1.5, medium: 1.0, heavy: 0.5 },
};

export function shotMultiplier(shot, rate) {
  const row = CHART[shot];
  if (!row) throw new Error(`unknown shot family ${shot}`);
  const mult = row[rate];
  if (mult === undefined) throw new Error(`unknown hull rate ${rate}`);
  return mult;
}
