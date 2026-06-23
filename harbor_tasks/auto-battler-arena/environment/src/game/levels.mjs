import { clone } from "../util/clone.mjs";

// Build per-round enemy schedules from compact knobs. For each round (0-based):
//   size  = size_start + floor(round / size_step), capped at size_cap
//   ceil  = min(5, 1 + floor(round / tier_step))   (highest enemy tier allowed)
//   floor = max(1, ceil - tier_spread)             (lowest enemy tier allowed)
//   star  = min(3, 1 + floor(round / star_step))   (enemy star level)
// The enemy gauntlet therefore fields larger, higher-tier, higher-star squads as
// the run goes on, so a board that coasts on early-game units falls behind.
function buildSchedule(rounds, knobs) {
  const schedule = [];
  for (let round = 0; round < rounds; round += 1) {
    const size = Math.min(knobs.size_cap, knobs.size_start + Math.floor(round / knobs.size_step));
    const ceil = Math.min(5, 1 + Math.floor(round / knobs.tier_step));
    const floor = Math.max(1, ceil - knobs.tier_spread);
    const star = Math.min(3, 1 + Math.floor(round / knobs.star_step));
    schedule.push({ size, tier_ceil: ceil, tier_floor: floor, star });
  }
  return schedule;
}

const ECONOMY = {
  base_income: 5,
  interest_cap: 5,
  streak_table: [
    [2, 1],
    [4, 2],
    [6, 3],
  ],
  roll_cost: 2,
  xp_cost: 4,
  xp_per_buy: 4,
  passive_xp: 2,
  shop_size: 5,
  max_roster: 12,
  combat_tick_cap: 120,
  loss_base_damage: 3,
  loss_per_survivor: 2,
  level_xp: { 2: 2, 3: 4, 4: 8, 5: 14, 6: 24, 7: 36 },
  start_level: 2,
  start_gold: 10,
  start_health: 30,
};

const LEVELS = {
  1: {
    level: 1,
    name: "Bronze Circuit",
    rounds: 12,
    max_level: 7,
    enemy_knobs: { size_start: 2, size_step: 3, size_cap: 5, tier_step: 4, tier_spread: 2, star_step: 7 },
    scoring: { win_points: 50, round_points: 12, health_bonus: 8, win_bonus: 25 },
    minimum_score: 1500,
  },
  2: {
    level: 2,
    name: "Silver Conclave",
    rounds: 15,
    max_level: 8,
    enemy_knobs: { size_start: 2, size_step: 4, size_cap: 6, tier_step: 4, tier_spread: 2, star_step: 8 },
    scoring: { win_points: 55, round_points: 14, health_bonus: 9, win_bonus: 28 },
    minimum_score: 2600,
  },
  3: {
    level: 3,
    name: "Gilded Coliseum",
    rounds: 18,
    max_level: 8,
    enemy_knobs: { size_start: 2, size_step: 4, size_cap: 7, tier_step: 4, tier_spread: 2, star_step: 7 },
    scoring: { win_points: 60, round_points: 16, health_bonus: 10, win_bonus: 30 },
    minimum_score: 3200,
  },
};

export function levelConfig(level) {
  const base = LEVELS[Number(level)];
  if (!base) throw new Error(`unknown Auto-Battler level ${level}`);
  const cfg = clone({ ...ECONOMY, ...base });
  cfg.enemy_schedule = buildSchedule(cfg.rounds, cfg.enemy_knobs);
  return cfg;
}
