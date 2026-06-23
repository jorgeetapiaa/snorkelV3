// Battery catalogue. Each battery loadout has a shot family, base power,
// accuracy (percent), and a crew cost to work the guns. Heavier loadouts hit
// harder but tie up more crew; light loadouts let a ship keep up a steady
// rate of fire while the crew is thin. A battery can always be selected, but
// firing it without enough crew on hand lands a ragged, half-strength volley
// (see combat.mjs).
export const BATTERIES = {
  // round shot (anti-heavy)
  round_light: { name: "round_light", shot: "round", power: 45, accuracy: 100, crew_cost: 12 },
  round_heavy: { name: "round_heavy", shot: "round", power: 75, accuracy: 100, crew_cost: 22 },
  round_double: { name: "round_double", shot: "round", power: 110, accuracy: 90, crew_cost: 40 },
  // bar shot (anti-medium)
  bar_light: { name: "bar_light", shot: "bar", power: 45, accuracy: 100, crew_cost: 12 },
  bar_heavy: { name: "bar_heavy", shot: "bar", power: 75, accuracy: 100, crew_cost: 22 },
  bar_double: { name: "bar_double", shot: "bar", power: 105, accuracy: 95, crew_cost: 36 },
  // grape shot (anti-light)
  grape_light: { name: "grape_light", shot: "grape", power: 45, accuracy: 100, crew_cost: 12 },
  grape_heavy: { name: "grape_heavy", shot: "grape", power: 75, accuracy: 100, crew_cost: 22 },
  grape_double: { name: "grape_double", shot: "grape", power: 110, accuracy: 90, crew_cost: 40 },
};

export function batteryData(id) {
  const battery = BATTERIES[id];
  if (!battery) throw new Error(`unknown battery ${id}`);
  return battery;
}
