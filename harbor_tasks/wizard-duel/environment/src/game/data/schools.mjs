// Elements and wards form a small rock-paper-scissors triangle. A spell's element
// is checked against the defending mage's ward: each element burns through exactly
// one ward and is shrugged off by exactly one, so casting the element that
// counters the enemy ward (and fielding a ward that resists the enemy's element)
// is the core matchup decision.
export const ELEMENTS = ["ember", "frost", "gale"];
export const WARDS = ["ember", "frost", "gale"];

// Attacking element multiplier against a defending ward.
// ember scorches frost, frost freezes gale, gale disperses ember.
const CHART = {
  ember: { ember: 1.0, frost: 1.5, gale: 0.5 },
  frost: { ember: 0.5, frost: 1.0, gale: 1.5 },
  gale: { ember: 1.5, frost: 0.5, gale: 1.0 },
};

export function schoolMultiplier(element, ward) {
  const row = CHART[element];
  if (!row) throw new Error(`unknown element ${element}`);
  const mult = row[ward];
  if (mult === undefined) throw new Error(`unknown ward ${ward}`);
  return mult;
}
