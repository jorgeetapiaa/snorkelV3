import { lineMultiplier } from "./data/lines.mjs";

// Fixed conditioning value used for every fencer so stats depend only on the
// roster entry and level. Keeps runs reproducible without a per-fencer roll.
const CONDITIONING = 15;

// How many points of current composure add one point of effective tempo. Current
// composure therefore shifts who strikes first, so spending an exchange to parry
// and recover composure can flip the initiative.
export const COMPOSURE_TEMPO_DIVISOR = 6;

export function vitalityStat(base, level) {
  return Math.floor(((2 * base + CONDITIONING) * level) / 100) + level + 10;
}

export function otherStat(base, level) {
  return Math.floor(((2 * base + CONDITIONING) * level) / 100) + 5;
}

export function composureStat(base, level) {
  return Math.floor(((2 * base + CONDITIONING) * level) / 100) + 20;
}

// Compute the full stat block for a roster entry at a given level.
export function computeStats(entry, level) {
  const b = entry.base;
  return {
    vitality: vitalityStat(b.vitality, level),
    finesse: otherStat(b.finesse, level),
    defense: otherStat(b.defense, level),
    speed: otherStat(b.speed, level),
    composure: composureStat(b.endurance, level),
  };
}

// Effective tempo for the turn-order check: base speed plus a bonus that scales
// with current composure. A winded fencer is slower.
export function effectiveTempo(fencer) {
  return fencer.stats.speed + Math.floor(fencer.composure / COMPOSURE_TEMPO_DIVISOR);
}

// Style bonus: 1.25x when the blade action's line matches the fencer's signature.
export function styleBonus(blade, fencer) {
  return blade.line === fencer.signature ? 1.25 : 1;
}

// Deterministic touch damage for one blade action. randomRoll and critRoll are
// values in [0, 1) supplied by the position-keyed RNG so the result is
// reproducible. fatigued halves output (a lunge made without enough composure),
// guarding halves output (the defender spent the exchange parrying), and riposte
// adds 50% (a lunge launched off a successful parry read). Returns the integer
// damage and the line-vs-stance multiplier for reporting.
export function damage(attacker, defender, blade, randomRoll, critRoll, options = {}) {
  const { fatigued = false, guarding = false, riposte = false } = options;
  const level = attacker.level;
  const atk = attacker.stats.finesse;
  const def = defender.stats.defense;
  const baseDamage = Math.floor(Math.floor(Math.floor((2 * level) / 5 + 2) * blade.power * atk / def) / 50) + 2;
  const multiplier = lineMultiplier(blade.line, defender.stance);
  const crit = critRoll < 1 / 16 ? 1.5 : 1;
  const style = styleBonus(blade, attacker);
  const fatigueMult = fatigued ? 0.5 : 1;
  const guardMult = guarding ? 0.5 : 1;
  const riposteMult = riposte ? 1.5 : 1;
  // Damage roll spans 85% to 100% in whole-percent steps.
  const rollPercent = 85 + Math.floor(randomRoll * 16);
  let total = baseDamage * style * multiplier * crit * fatigueMult * guardMult * riposteMult;
  total = Math.floor((total * rollPercent) / 100);
  return { amount: Math.max(1, total), multiplier, crit: crit > 1, fatigued };
}
