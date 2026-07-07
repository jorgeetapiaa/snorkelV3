import { clone } from "../util/clone.mjs";

// Per-level configuration. Each level fixes the dojo size and level, the length of
// the challenger gauntlet, how fast challenger levels climb, the ki recovery from
// guarding and breathing, the parry, guard, and open multipliers, the score
// weights, and the score bar. Dojos and challengers are drawn deterministically
// from the roster using the run seed.
const LEVELS = {
  1: {
    level: 1,
    name: "Village Dojo Trials",
    dojo_size: 3,
    dojo_level: 52,
    opponents: 8,
    opp_level_start: 44,
    opp_level_step: 2,
    heal_fraction_between_duels: 0.5,
    guard_ki_regen_fraction: 0.3,
    breathe_ki_regen_fraction: 0.6,
    opponent_breathe_fraction: 0.2,
    guard_block_mult: 0.5,
    open_mult: 1.25,
    riposte_mult: 1.25,
    scoring: { defeat_points: 120, level_points: 4, clear_bonus: 40, survivor_bonus: 150, hp_bonus: 80 },
    minimum_score: 4200,
  },
  2: {
    level: 2,
    name: "Provincial Tournament",
    dojo_size: 4,
    dojo_level: 54,
    opponents: 12,
    opp_level_start: 48,
    opp_level_step: 1,
    heal_fraction_between_duels: 0.45,
    guard_ki_regen_fraction: 0.28,
    breathe_ki_regen_fraction: 0.55,
    opponent_breathe_fraction: 0.22,
    guard_block_mult: 0.5,
    open_mult: 1.3,
    riposte_mult: 1.3,
    scoring: { defeat_points: 140, level_points: 5, clear_bonus: 50, survivor_bonus: 170, hp_bonus: 90 },
    minimum_score: 9000,
  },
};

export function levelConfig(level) {
  const base = LEVELS[Number(level)];
  if (!base) throw new Error(`unknown Samurai Duel level ${level}`);
  return clone(base);
}
