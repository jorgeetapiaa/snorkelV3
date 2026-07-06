// The three stances form a rock-paper-scissors triangle. A strike thrown from a
// stance that beats the stance the defender is committed to lands cleanly, a
// strike into the same stance is neutral, and a strike into the stance that
// beats it is turned aside. High beats mid, mid beats low, low beats high. This
// triangle is the core read of the duel: pick a strike stance that beats the
// opponent's committed stance, and guard in the stance that beats the strike you
// expect.
export const STANCES = ["high", "mid", "low"];

// Multiplier applied to a strike thrown from attackStance against a defender
// committed to defendStance.
const CHART = {
  high: { high: 1.0, mid: 1.5, low: 0.5 },
  mid: { high: 0.5, mid: 1.0, low: 1.5 },
  low: { high: 1.5, mid: 0.5, low: 1.0 },
};

export function stanceMultiplier(attackStance, defendStance) {
  const row = CHART[attackStance];
  if (!row) throw new Error(`unknown stance ${attackStance}`);
  const mult = row[defendStance];
  if (mult === undefined) throw new Error(`unknown stance ${defendStance}`);
  return mult;
}

// True when a strike from attackStance is beaten by (turned aside by) a defender
// committed to defendStance. Used to detect a clean parry.
export function stanceParries(defendStance, attackStance) {
  return stanceMultiplier(attackStance, defendStance) < 1;
}
