import { clone } from "../util/clone.mjs";

// Per-level configuration. Each level fixes the coven size and circle level, the
// length of the challenger gauntlet, how fast enemy levels climb, the recovery
// rules, the enemy AI thresholds, the interrupt threshold, the score weights, and
// the score bar. Covens and challengers are drawn deterministically from the
// roster using the run seed.
const LEVELS = {
  1: {
    level: 1,
    name: "Apprentice Trials",
    coven_size: 3,
    coven_level: 52,
    opponents: 8,
    opp_level_start: 44,
    opp_level_step: 2,
    heal_fraction_between_duels: 0.5,
    meditate_regen_fraction: 0.45,
    opponent_meditate_fraction: 0.2,
    opponent_channel_vitality: 0.45,
    interrupt_fraction: 0.18,
    scoring: { defeat_points: 120, level_points: 4, clear_bonus: 40, survivor_bonus: 150, vitality_bonus: 80 },
    minimum_score: 4200,
  },
  2: {
    level: 2,
    name: "Adept Conclave",
    coven_size: 4,
    coven_level: 54,
    opponents: 12,
    opp_level_start: 48,
    opp_level_step: 1,
    heal_fraction_between_duels: 0.45,
    meditate_regen_fraction: 0.42,
    opponent_meditate_fraction: 0.22,
    opponent_channel_vitality: 0.45,
    interrupt_fraction: 0.18,
    scoring: { defeat_points: 140, level_points: 5, clear_bonus: 50, survivor_bonus: 170, vitality_bonus: 90 },
    minimum_score: 9000,
  },
  3: {
    level: 3,
    name: "Archmage Ascension",
    coven_size: 5,
    coven_level: 58,
    opponents: 16,
    opp_level_start: 50,
    opp_level_step: 1,
    heal_fraction_between_duels: 0.4,
    meditate_regen_fraction: 0.4,
    opponent_meditate_fraction: 0.24,
    opponent_channel_vitality: 0.5,
    interrupt_fraction: 0.18,
    scoring: { defeat_points: 160, level_points: 6, clear_bonus: 60, survivor_bonus: 200, vitality_bonus: 100 },
    minimum_score: 16000,
  },
};

export function levelConfig(level) {
  const base = LEVELS[Number(level)];
  if (!base) throw new Error(`unknown Wizard Duel level ${level}`);
  return clone(base);
}
