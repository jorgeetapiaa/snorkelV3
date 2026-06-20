import { weaponMultiplier } from "./data/styles.mjs";

// Fixed conditioning value used for every fighter so stats depend only on the
// roster entry and level. Keeps runs reproducible without a per-fighter roll.
const CONDITIONING = 15;

// How many points of current stamina add one point of effective speed. Current
// stamina therefore shifts who strikes first, so spending a turn to brace and
// recover stamina can flip initiative.
export const STAMINA_SPEED_DIVISOR = 6;

export function vigorStat(base, level) {
  return Math.floor(((2 * base + CONDITIONING) * level) / 100) + level + 10;
}

export function otherStat(base, level) {
  return Math.floor(((2 * base + CONDITIONING) * level) / 100) + 5;
}

export function staminaStat(base, level) {
  return Math.floor(((2 * base + CONDITIONING) * level) / 100) + 20;
}

// Compute the full stat block for a roster entry at a given level.
export function computeStats(entry, level) {
  const b = entry.base;
  return {
    vigor: vigorStat(b.vigor, level),
    power: otherStat(b.power, level),
    guard: otherStat(b.guard, level),
    speed: otherStat(b.speed, level),
    stamina: staminaStat(b.grit, level),
  };
}

// Effective speed for the turn-order check: base speed plus a bonus that scales
// with current stamina. A winded fighter is slower.
export function effectiveSpeed(fighter) {
  return fighter.stats.speed + Math.floor(fighter.stamina / STAMINA_SPEED_DIVISOR);
}

// Style bonus: 1.25x when the technique weapon matches the fighter's signature.
export function styleBonus(technique, fighter) {
  return technique.weapon === fighter.signature ? 1.25 : 1;
}

// Deterministic damage for one technique. randomRoll and critRoll are values in
// [0, 1) supplied by the position-keyed RNG so the result is reproducible.
// fatigued halves output (a swing made without enough stamina) and braced halves
// output (the defender spent the turn guarding). Returns the integer damage and
// the weapon-vs-armor multiplier for reporting.
export function damage(attacker, defender, technique, randomRoll, critRoll, options = {}) {
  const { fatigued = false, braced = false } = options;
  const level = attacker.level;
  const atk = attacker.stats.power;
  const def = defender.stats.guard;
  const baseDamage = Math.floor(Math.floor(Math.floor((2 * level) / 5 + 2) * technique.power * atk / def) / 50) + 2;
  const multiplier = weaponMultiplier(technique.weapon, defender.armor);
  const crit = critRoll < 1 / 16 ? 1.5 : 1;
  const style = styleBonus(technique, attacker);
  const fatigueMult = fatigued ? 0.5 : 1;
  const braceMult = braced ? 0.5 : 1;
  // Damage roll spans 85% to 100% in whole-percent steps.
  const rollPercent = 85 + Math.floor(randomRoll * 16);
  let total = baseDamage * style * multiplier * crit * fatigueMult * braceMult;
  total = Math.floor((total * rollPercent) / 100);
  return { amount: Math.max(1, total), multiplier, crit: crit > 1, fatigued };
}
