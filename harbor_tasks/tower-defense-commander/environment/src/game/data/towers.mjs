// Tower catalogue. Each entry lists a gold cost to build, a damage type for the
// triangle, and base combat stats: damage per shot, range in tiles (a tower hits
// creeps whose lane position is within range of its slot), cooldown in ticks
// between shots, splash radius in tiles (0 means single target), and a slow that
// multiplies the speed of every creep it hits for slow_ticks ticks (1 means no
// slow). Each tower can be upgraded up to max_level; an upgrade multiplies damage
// and adds the per-level range and splash bonuses listed in upgrade.
export const TOWERS = {
  arrow: {
    name: "arrow", cost: 70, damage_type: "physical", max_level: 3,
    base: { damage: 30, range: 5, cooldown: 5, splash: 0, slow: 1, slow_ticks: 0 },
    upgrade: { damage_mult: 1.6, range_add: 0.5, splash_add: 0 },
  },
  cannon: {
    name: "cannon", cost: 110, damage_type: "explosive", max_level: 3,
    base: { damage: 70, range: 4, cooldown: 14, splash: 1.5, slow: 1, slow_ticks: 0 },
    upgrade: { damage_mult: 1.6, range_add: 0.5, splash_add: 0.5 },
  },
  arcane: {
    name: "arcane", cost: 100, damage_type: "magic", max_level: 3,
    base: { damage: 45, range: 6, cooldown: 8, splash: 0, slow: 1, slow_ticks: 0 },
    upgrade: { damage_mult: 1.6, range_add: 1, splash_add: 0 },
  },
  frost: {
    name: "frost", cost: 90, damage_type: "magic", max_level: 3,
    base: { damage: 18, range: 4, cooldown: 7, splash: 0, slow: 0.5, slow_ticks: 3 },
    upgrade: { damage_mult: 1.5, range_add: 0.5, splash_add: 0 },
  },
  ballista: {
    name: "ballista", cost: 140, damage_type: "physical", max_level: 3,
    base: { damage: 140, range: 7, cooldown: 24, splash: 0, slow: 1, slow_ticks: 0 },
    upgrade: { damage_mult: 1.7, range_add: 1, splash_add: 0 },
  },
};

export const TOWER_IDS = Object.keys(TOWERS);

export function towerData(id) {
  const entry = TOWERS[id];
  if (!entry) throw new Error(`unknown tower ${id}`);
  return entry;
}
