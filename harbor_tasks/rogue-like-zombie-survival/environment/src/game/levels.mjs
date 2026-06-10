import { clone } from "../util/clone.mjs";

// Each level tunes the arena, the wave schedule, the relative scaling of the
// player and the enemy mobs, and the score weights. The simulation runs on a
// fixed time step so a given (level, seed, augment-choice) sequence is
// deterministic and reproducible.
const LEVELS = {
  1: {
    level: 1,
    name: "Backyard Outbreak",
    tick_seconds: 0.1,
    arena_radius: 8,
    wave_count: 14,
    melee_capacity: 4,
    player: { max_hp: 10, dmg: 1, range: 3, attacks_per_second: 3 },
    enemy: { hp: 1, dmg: 1, range: 1, attacks_per_second: 3, move_speed: 1 },
    player_scale: { max_hp: 2, dmg: 1, attacks_per_second: 1 },
    enemy_scale: { hp: 1, dmg: 0, attacks_per_second: 0 },
    waves: { start_amount: 24, start_step: 5, reinforcement: 5, reinforcement_step: 10, reinforcement_interval_seconds: 5, spawn_gap_seconds: 0.4, max_total: 55, max_step: 16 },
    scoring: { kill_points: 4, wave_clear_bonus: 60, survival_hp_bonus: 12 },
    minimum_score: 10000,
  },
  2: {
    level: 2,
    name: "Downtown Horde",
    tick_seconds: 0.1,
    arena_radius: 10,
    wave_count: 16,
    melee_capacity: 4,
    player: { max_hp: 10, dmg: 1, range: 3, attacks_per_second: 3 },
    enemy: { hp: 1, dmg: 1, range: 1, attacks_per_second: 3, move_speed: 1 },
    player_scale: { max_hp: 2, dmg: 1, attacks_per_second: 1 },
    enemy_scale: { hp: 1, dmg: 1, attacks_per_second: 0 },
    waves: { start_amount: 24, start_step: 6, reinforcement: 5, reinforcement_step: 12, reinforcement_interval_seconds: 5, spawn_gap_seconds: 0.4, max_total: 55, max_step: 18 },
    scoring: { kill_points: 5, wave_clear_bonus: 80, survival_hp_bonus: 14 },
    minimum_score: 17000,
  },
  3: {
    level: 3,
    name: "Necropolis Siege",
    tick_seconds: 0.1,
    arena_radius: 12,
    wave_count: 20,
    melee_capacity: 4,
    player: { max_hp: 10, dmg: 1, range: 3, attacks_per_second: 3 },
    enemy: { hp: 1, dmg: 1, range: 1, attacks_per_second: 3, move_speed: 1 },
    player_scale: { max_hp: 2, dmg: 1, attacks_per_second: 1 },
    enemy_scale: { hp: 1, dmg: 1, attacks_per_second: 0 },
    waves: { start_amount: 24, start_step: 6, reinforcement: 5, reinforcement_step: 12, reinforcement_interval_seconds: 5, spawn_gap_seconds: 0.4, max_total: 55, max_step: 20 },
    scoring: { kill_points: 6, wave_clear_bonus: 100, survival_hp_bonus: 16 },
    minimum_score: 33000,
  },
};

export function levelConfig(level) {
  const base = LEVELS[Number(level)];
  if (!base) throw new Error(`unknown zombie survival level ${level}`);
  return clone(base);
}
