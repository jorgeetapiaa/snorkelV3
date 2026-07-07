import { clone } from "../util/clone.mjs";

// Per-level configuration. Each level fixes the number of waves, the round cap of a
// single wave, the swarm the hive starts with, the starting mutation points and
// larvae, the between-wave income model, the enemy scaling, the score weights, and
// the score bar. Enemy archetypes and stats are drawn deterministically from the
// run seed and the wave index (see data/enemies.mjs), so each seed is a different
// but fully reproducible campaign.
const LEVELS = {
  1: {
    level: 1,
    name: "The Encroaching Swarm",
    waves: 12,
    round_cap: 10,
    start: { workers: 6, soldiers: 10, queens: 2 },
    start_mp: 6,
    start_larvae: 8,
    income: { mp_base: 3, mp_k: 4, larvae_base: 4, larvae_per_queen: 2 },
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
    score: { wave_base: 100, wave_grow: 20 },
    minimum_score: 2400,
  },
  2: {
    level: 2,
    name: "The Devouring Tide",
    waves: 16,
    round_cap: 10,
    start: { workers: 6, soldiers: 10, queens: 2 },
    start_mp: 6,
    start_larvae: 8,
    income: { mp_base: 3, mp_k: 4, larvae_base: 4, larvae_per_queen: 2 },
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
    score: { wave_base: 120, wave_grow: 24 },
    minimum_score: 4500,
  },
};

export function levelConfig(level) {
  const base = LEVELS[Number(level)];
  if (!base) throw new Error(`unknown Hive Evolution level ${level}`);
  return clone(base);
}
