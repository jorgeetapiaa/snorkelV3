import { clone } from "../util/clone.mjs";

// Per-level configuration. Each level fixes the lane length, the number of build
// slots, the wave count and how the waves scale, the gold economy, the score
// weights, and the score bar. Waves and creep types are drawn deterministically
// from the run seed (see index.mjs), so each seed is a different but reproducible
// scenario.
// Shared economy defaults. Individual levels may override any of these (for
// example base_income) in their own config below.
const ECONOMY = {
  base_income: 40,
  interest_div: 15,
  interest_cap: 6,
  spawn_interval: 8,
  combat_tick_cap: 6000,
  start_lives: 20,
};

const LEVELS = {
  1: {
    level: 1,
    name: "Border Outpost",
    path_length: 24,
    slots: 6,
    waves: 12,
    start_gold: 200,
    base_income: 28,
    wave_knobs: { base_count: 6, count_growth: 1, count_cap: 16, hp_growth: 0.26, tier_step: 3, boss_every: 6, boss_count: 1 },
    scoring: { clear_points: 40, wave_points: 10, kill_points: 2, life_bonus: 20, wave_bonus: 15 },
    minimum_score: 1950,
  },
  2: {
    level: 2,
    name: "River Crossing",
    path_length: 28,
    slots: 8,
    waves: 16,
    start_gold: 220,
    base_income: 30,
    wave_knobs: { base_count: 7, count_growth: 1, count_cap: 20, hp_growth: 0.32, tier_step: 2, boss_every: 5, boss_count: 1 },
    scoring: { clear_points: 45, wave_points: 12, kill_points: 2, life_bonus: 22, wave_bonus: 18 },
    minimum_score: 3350,
  },
  3: {
    level: 3,
    name: "Capital Approach",
    path_length: 32,
    slots: 10,
    waves: 20,
    start_gold: 260,
    base_income: 32,
    wave_knobs: { base_count: 8, count_growth: 1, count_cap: 24, hp_growth: 0.3, tier_step: 2, boss_every: 4, boss_count: 2 },
    scoring: { clear_points: 50, wave_points: 14, kill_points: 2, life_bonus: 24, wave_bonus: 20 },
    minimum_score: 5000,
  },
};

export function levelConfig(level) {
  const base = LEVELS[Number(level)];
  if (!base) throw new Error(`unknown Tower Defense level ${level}`);
  return clone({ ...ECONOMY, ...base });
}
