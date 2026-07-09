import { clone } from "../util/clone.mjs";

// Per-level configuration. Each level fixes the number of raids, the round cap of a
// single raid, the brood the colony starts with, the queen's health pool and her
// between-raid recovery, the starting forage and food, the between-raid income
// model, the food spoilage rate and granary storage cap, the enemy scaling, the
// score weights, and the score bar. Enemy archetypes and stats are drawn
// deterministically from the run seed and the raid index (see data/raids.mjs), so
// each seed is a different but fully reproducible run.
const LEVELS = {
  1: {
    level: 1,
    name: "The Hollow Log",
    raids: 12,
    round_cap: 10,
    start: { foragers: 6, soldiers: 10, majors: 2 },
    queen_max: 120,
    queen_regen: 40,
    start_forage: 6,
    start_food: 8,
    income: { forage_base: 3, forage_k: 4, food_base: 4, food_per_major: 2 },
    spoilage: 0.25,
    food_cap: 26,
    enemy: {
      hp_base: 105,
      hp_grow: 48,
      hp_var: 0.2,
      atk_base: 58,
      atk_grow: 25,
      atk_var: 0.2,
      armor_base: 4,
      armor_grow: 2.0,
      speed_base: 10,
      speed_grow: 0.7,
    },
    score: { raid_base: 100, raid_grow: 20 },
    minimum_score: 2780,
  },
  2: {
    level: 2,
    name: "The Riverbank Warren",
    raids: 16,
    round_cap: 10,
    start: { foragers: 6, soldiers: 10, majors: 2 },
    queen_max: 140,
    queen_regen: 44,
    start_forage: 6,
    start_food: 8,
    income: { forage_base: 3, forage_k: 4, food_base: 4, food_per_major: 2 },
    spoilage: 0.25,
    food_cap: 30,
    enemy: {
      hp_base: 125,
      hp_grow: 56,
      hp_var: 0.2,
      atk_base: 70,
      atk_grow: 30,
      atk_var: 0.2,
      armor_base: 5,
      armor_grow: 2.5,
      speed_base: 11,
      speed_grow: 0.8,
    },
    score: { raid_base: 120, raid_grow: 24 },
    minimum_score: 5100,
  },
};

export function levelConfig(level) {
  const base = LEVELS[Number(level)];
  if (!base) throw new Error(`unknown Ant Colony Architect level ${level}`);
  return clone(base);
}
