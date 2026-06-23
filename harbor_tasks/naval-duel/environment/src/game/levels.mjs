import { clone } from "../util/clone.mjs";

// Per-level configuration. Each level fixes the squadron size and rate level,
// the length of the enemy gauntlet, how fast enemy levels climb, the crew
// recovery rules, the cost of a maneuver, the score weights, and the score bar.
// Squadrons and enemies are drawn deterministically from the roster using the
// run seed.
const LEVELS = {
  1: {
    level: 1,
    name: "Coastal Blockade",
    squadron_size: 3,
    squadron_level: 52,
    opponents: 8,
    opp_level_start: 44,
    opp_level_step: 2,
    heal_fraction_between_duels: 0.5,
    brace_regen_fraction: 0.45,
    opponent_brace_fraction: 0.2,
    maneuver_crew_cost: 10,
    scoring: { defeat_points: 120, level_points: 4, clear_bonus: 40, survivor_bonus: 150, hull_bonus: 80 },
    minimum_score: 4200,
  },
  2: {
    level: 2,
    name: "Open-Water Squadron Action",
    squadron_size: 4,
    squadron_level: 54,
    opponents: 12,
    opp_level_start: 48,
    opp_level_step: 1,
    heal_fraction_between_duels: 0.45,
    brace_regen_fraction: 0.42,
    opponent_brace_fraction: 0.22,
    maneuver_crew_cost: 10,
    scoring: { defeat_points: 140, level_points: 5, clear_bonus: 50, survivor_bonus: 170, hull_bonus: 90 },
    minimum_score: 9000,
  },
  3: {
    level: 3,
    name: "Grand Fleet Engagement",
    squadron_size: 5,
    squadron_level: 58,
    opponents: 16,
    opp_level_start: 50,
    opp_level_step: 1,
    heal_fraction_between_duels: 0.4,
    brace_regen_fraction: 0.4,
    opponent_brace_fraction: 0.24,
    maneuver_crew_cost: 10,
    scoring: { defeat_points: 160, level_points: 6, clear_bonus: 60, survivor_bonus: 200, hull_bonus: 100 },
    minimum_score: 16000,
  },
};

export function levelConfig(level) {
  const base = LEVELS[Number(level)];
  if (!base) throw new Error(`unknown Naval Duel level ${level}`);
  return clone(base);
}
