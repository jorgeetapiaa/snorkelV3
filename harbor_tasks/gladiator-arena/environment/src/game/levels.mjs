import { clone } from "../util/clone.mjs";

// Per-level configuration. Each level fixes the troupe size and level, the length
// of the opponent gauntlet, how fast opponent levels climb, the stamina recovery
// rules, the score weights, and the score bar. Troupes and opponents are drawn
// deterministically from the roster using the run seed.
const LEVELS = {
  1: {
    level: 1,
    name: "Sand Court Trials",
    troupe_size: 3,
    troupe_level: 52,
    opponents: 8,
    opp_level_start: 44,
    opp_level_step: 2,
    heal_fraction_between_bouts: 0.5,
    brace_regen_fraction: 0.45,
    opponent_brace_fraction: 0.2,
    scoring: { defeat_points: 120, level_points: 4, clear_bonus: 40, survivor_bonus: 150, hp_bonus: 80 },
    minimum_score: 4200,
  },
  2: {
    level: 2,
    name: "Bronze Ring Circuit",
    troupe_size: 4,
    troupe_level: 54,
    opponents: 12,
    opp_level_start: 48,
    opp_level_step: 1,
    heal_fraction_between_bouts: 0.45,
    brace_regen_fraction: 0.42,
    opponent_brace_fraction: 0.22,
    scoring: { defeat_points: 140, level_points: 5, clear_bonus: 50, survivor_bonus: 170, hp_bonus: 90 },
    minimum_score: 9000,
  },
  3: {
    level: 3,
    name: "Grand Colosseum Siege",
    troupe_size: 5,
    troupe_level: 58,
    opponents: 16,
    opp_level_start: 50,
    opp_level_step: 1,
    heal_fraction_between_bouts: 0.4,
    brace_regen_fraction: 0.4,
    opponent_brace_fraction: 0.24,
    scoring: { defeat_points: 160, level_points: 6, clear_bonus: 60, survivor_bonus: 200, hp_bonus: 100 },
    minimum_score: 16000,
  },
};

export function levelConfig(level) {
  const base = LEVELS[Number(level)];
  if (!base) throw new Error(`unknown Gladiator Arena level ${level}`);
  return clone(base);
}
