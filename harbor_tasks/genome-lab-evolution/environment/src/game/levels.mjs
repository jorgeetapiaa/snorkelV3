import { clone } from "../util/clone.mjs";

const LEVELS = {
  1: {
    level: 1,
    name: "The Baseline Flask",
    generations: 12,
    round_cap: 10,
    start: { collectors: 6, defenders: 10, curators: 2 },
    viability_max: 120,
    viability_regen: 40,
    start_rp: 6,
    start_nutrients: 8,
    income: { rp_base: 3, rp_k: 4, nutrient_base: 4, nutrient_per_curator: 2 },
    drift: 0.25,
    nutrient_cap: 26,
    inbreeding_safe: 0.15,
    inbreeding_penalty: 0.35,
    inbreeding_floor: 0.55,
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
    score: { generation_base: 100, generation_grow: 20 },
    minimum_score: 2780,
  },
  2: {
    level: 2,
    name: "The Selection Gauntlet",
    generations: 16,
    round_cap: 10,
    start: { collectors: 6, defenders: 10, curators: 2 },
    viability_max: 140,
    viability_regen: 44,
    start_rp: 6,
    start_nutrients: 8,
    income: { rp_base: 3, rp_k: 4, nutrient_base: 4, nutrient_per_curator: 2 },
    drift: 0.25,
    nutrient_cap: 30,
    inbreeding_safe: 0.15,
    inbreeding_penalty: 0.35,
    inbreeding_floor: 0.55,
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
    score: { generation_base: 120, generation_grow: 24 },
    minimum_score: 5100,
  },
};

export function levelConfig(level) {
  const base = LEVELS[Number(level)];
  if (!base) throw new Error(`unknown Genome Lab Evolution level ${level}`);
  return clone(base);
}
