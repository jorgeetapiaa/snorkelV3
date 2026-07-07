import { clone } from "../util/clone.mjs";

// Per-level configuration. The level fixes the squad size and level, the length
// of the opponent gauntlet, how fast opponent levels climb, the composure
// recovery rules, the score weights, and the score bar. Squads and opponents are
// drawn deterministically from the roster using the run seed.
const LEVELS = {
  1: {
    level: 1,
    name: "Steel Piste Open",
    squad_size: 4,
    squad_level: 54,
    opponents: 12,
    opp_level_start: 48,
    opp_level_step: 1,
    heal_fraction_between_bouts: 0.45,
    parry_regen_fraction: 0.42,
    opponent_parry_fraction: 0.22,
    scoring: { defeat_points: 140, level_points: 5, clear_bonus: 50, survivor_bonus: 170, hp_bonus: 90 },
    minimum_score: 9000,
  },
};

export function levelConfig(level) {
  const base = LEVELS[Number(level)];
  if (!base) throw new Error(`unknown Dueling Blades level ${level}`);
  return clone(base);
}
