import { stanceMultiplier } from "./data/stances.mjs";

// Fixed conditioning value used for every duelist so stats depend only on the
// roster entry and level. Keeps runs reproducible without a per-duelist roll.
const CONDITIONING = 15;

// How many points of current ki add one point of effective tempo. Current ki
// therefore shifts who strikes first, so spending a turn to guard or breathe and
// recover ki can flip the initiative.
export const KI_TEMPO_DIVISOR = 6;

export function vitalityStat(base, level) {
  return Math.floor(((2 * base + CONDITIONING) * level) / 100) + level + 10;
}

export function otherStat(base, level) {
  return Math.floor(((2 * base + CONDITIONING) * level) / 100) + 5;
}

export function kiStat(base, level) {
  return Math.floor(((2 * base + CONDITIONING) * level) / 100) + 20;
}

// Compute the full stat block for a roster entry at a given level.
export function computeStats(entry, level) {
  const b = entry.base;
  return {
    vitality: vitalityStat(b.vitality, level),
    might: otherStat(b.might, level),
    guard: otherStat(b.guard, level),
    speed: otherStat(b.speed, level),
    ki: kiStat(b.spirit, level),
  };
}

// Effective tempo for the initiative check: base speed plus a bonus that scales
// with current ki. A winded duelist is slower.
export function effectiveTempo(duelist) {
  return duelist.stats.speed + Math.floor(duelist.ki / KI_TEMPO_DIVISOR);
}

// Style bonus: 1.25x when the form's stance matches the duelist's school.
export function styleBonus(form, duelist) {
  return form.stance === duelist.school ? 1.25 : 1;
}

// Deterministic damage for one form. randomRoll and critRoll are values in
// [0, 1) supplied by the position-keyed RNG so the result is reproducible.
// defendStance is the stance the defender is committed to this round, which sets
// the stance triangle multiplier. rushed halves output (a strike thrown without
// enough ki), guardBlock halves output when the defender guarded, openMult raises
// output when the defender was caught breathing, and bonus applies the riposte
// multiplier. Returns the integer damage and the stance multiplier for reporting.
export function damage(attacker, defender, form, defendStance, randomRoll, critRoll, options = {}) {
  const { rushed = false, guardBlock = 1, openMult = 1, bonus = 1 } = options;
  const level = attacker.level;
  const atk = attacker.stats.might;
  const def = defender.stats.guard;
  const baseDamage = Math.floor(Math.floor(Math.floor((2 * level) / 5 + 2) * form.power * atk / def) / 50) + 2;
  const multiplier = stanceMultiplier(form.stance, defendStance);
  const crit = critRoll < 1 / 16 ? 1.5 : 1;
  const style = styleBonus(form, attacker);
  const rushedMult = rushed ? 0.5 : 1;
  // Damage roll spans 85% to 100% in whole-percent steps.
  const rollPercent = 85 + Math.floor(randomRoll * 16);
  let total = baseDamage * style * multiplier * crit * rushedMult * guardBlock * openMult * bonus;
  total = Math.floor((total * rollPercent) / 100);
  return { amount: Math.max(1, total), multiplier, crit: crit > 1, rushed };
}
