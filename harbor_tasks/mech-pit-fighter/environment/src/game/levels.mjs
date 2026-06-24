import { clone } from "../util/clone.mjs";

// Per-level configuration. Each level fixes the lance size and tonnage level, the
// length of the tournament gauntlet, how fast enemy levels climb, the heat and
// armor recovery rules, the enemy AI vent threshold, the score weights, and the
// score bar. Lances and enemy mechs are drawn deterministically from the roster
// using the run seed.
const LEVELS = {
  1: {
    level: 1,
    name: "Regional Circuit",
    lance_size: 3,
    lance_level: 52,
    opponents: 8,
    opp_level_start: 44,
    opp_level_step: 2,
    heal_fraction_between_bouts: 0.5,
    cool_fraction: 0.2,
    vent_fraction: 0.6,
    twist_fraction: 0.45,
    opponent_vent_fraction: 0.8,
    scoring: { defeat_points: 120, level_points: 4, clear_bonus: 40, survivor_bonus: 150, structure_bonus: 80 },
    minimum_score: 4200,
  },
  2: {
    level: 2,
    name: "National Championship",
    lance_size: 4,
    lance_level: 54,
    opponents: 12,
    opp_level_start: 48,
    opp_level_step: 1,
    heal_fraction_between_bouts: 0.45,
    cool_fraction: 0.2,
    vent_fraction: 0.6,
    twist_fraction: 0.42,
    opponent_vent_fraction: 0.8,
    scoring: { defeat_points: 140, level_points: 5, clear_bonus: 50, survivor_bonus: 170, structure_bonus: 90 },
    minimum_score: 9000,
  },
  3: {
    level: 3,
    name: "Grand Solaris Arena",
    lance_size: 5,
    lance_level: 58,
    opponents: 16,
    opp_level_start: 50,
    opp_level_step: 1,
    heal_fraction_between_bouts: 0.4,
    cool_fraction: 0.2,
    vent_fraction: 0.6,
    twist_fraction: 0.4,
    opponent_vent_fraction: 0.82,
    scoring: { defeat_points: 160, level_points: 6, clear_bonus: 60, survivor_bonus: 200, structure_bonus: 100 },
    minimum_score: 16000,
  },
};

export function levelConfig(level) {
  const base = LEVELS[Number(level)];
  if (!base) throw new Error(`unknown Mech Pit level ${level}`);
  return clone(base);
}
