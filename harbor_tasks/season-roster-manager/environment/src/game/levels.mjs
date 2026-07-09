import { clone } from "../util/clone.mjs";

function buildSchedule(weeks, knobs) {
  const schedule = [];
  for (let week = 0; week < weeks; week += 1) {
    const size = Math.min(knobs.size_cap, knobs.size_start + Math.floor(week / knobs.size_step));
    const ceil = Math.min(5, 1 + Math.floor(week / knobs.tier_step));
    const floor = Math.max(1, ceil - knobs.tier_spread);
    const rank = Math.min(3, 1 + Math.floor(week / knobs.rank_step));
    const styleIndex = Math.floor(week / knobs.style_step) % 3;
    const styles = ["offense", "defense", "tempo"];
    schedule.push({
      size,
      tier_ceil: ceil,
      tier_floor: floor,
      rank,
      dominant_style: styles[styleIndex],
    });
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
  scout_cost: 2,
  develop_cost: 4,
  develop_xp: 4,
  passive_xp: 2,
  waiver_size: 5,
  max_roster: 12,
  possession_cap: 120,
  loss_base_damage: 1,
  loss_per_survivor: 1,
  salary_cap: 18,
  lineup_xp: { 2: 2, 3: 4, 4: 8, 5: 14, 6: 24, 7: 36 },
  start_lineup_cap: 2,
  start_budget: 10,
  start_fan_support: 45,
  fatigue_per_game: 20,
  fatigue_recovery: 34,
  injury_weeks_min: 1,
  injury_weeks_max: 2,
};

const LEVELS = {
  1: {
    level: 1,
    name: "Development League",
    weeks: 12,
    max_lineup_cap: 7,
    opponent_knobs: { size_start: 2, size_step: 3, size_cap: 5, tier_step: 4, tier_spread: 2, rank_step: 7, style_step: 2 },
    scoring: { win_points: 52, week_points: 13, fan_bonus: 8, win_bonus: 26 },
    minimum_score: 1460,
  },
  2: {
    level: 2,
    name: "Premier Circuit",
    weeks: 16,
    max_lineup_cap: 8,
    opponent_knobs: { size_start: 2, size_step: 4, size_cap: 6, tier_step: 4, tier_spread: 2, rank_step: 8, style_step: 2 },
    scoring: { win_points: 58, week_points: 15, fan_bonus: 9, win_bonus: 30 },
    minimum_score: 1750,
  },
};

export function levelConfig(level) {
  const base = LEVELS[Number(level)];
  if (!base) throw new Error(`unknown Season Roster level ${level}`);
  const cfg = clone({ ...ECONOMY, ...base });
  cfg.opponent_schedule = buildSchedule(cfg.weeks, cfg.opponent_knobs);
  return cfg;
}
