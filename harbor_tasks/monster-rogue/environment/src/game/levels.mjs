import { clone } from "../util/clone.mjs";

// Per-level configuration. Each level fixes the player's party size and level,
// the length of the enemy gauntlet, how fast enemy levels climb, the score
// weights, and the score bar. Teams and enemies are drawn deterministically from
// the species roster using the run seed.
const LEVELS = {
  1: {
    level: 1,
    name: "Route Rookie Run",
    party_size: 4,
    party_level: 52,
    waves: 8,
    enemy_level_start: 44,
    enemy_level_step: 2,
    heal_fraction_between_waves: 0.5,
    scoring: { faint_points: 120, level_points: 4, wave_clear_bonus: 40, survivor_bonus: 150, hp_bonus: 80 },
    minimum_score: 3500,
  },
  2: {
    level: 2,
    name: "Gym Circuit Gauntlet",
    party_size: 5,
    party_level: 54,
    waves: 12,
    enemy_level_start: 48,
    enemy_level_step: 1,
    heal_fraction_between_waves: 0.45,
    scoring: { faint_points: 140, level_points: 5, wave_clear_bonus: 50, survivor_bonus: 170, hp_bonus: 90 },
    minimum_score: 7000,
  },
  3: {
    level: 3,
    name: "Elite Endless Siege",
    party_size: 6,
    party_level: 58,
    waves: 16,
    enemy_level_start: 50,
    enemy_level_step: 1,
    heal_fraction_between_waves: 0.4,
    scoring: { faint_points: 160, level_points: 6, wave_clear_bonus: 60, survivor_bonus: 200, hp_bonus: 100 },
    minimum_score: 12500,
  },
};

export function levelConfig(level) {
  const base = LEVELS[Number(level)];
  if (!base) throw new Error(`unknown Monster Rogue level ${level}`);
  return clone(base);
}
