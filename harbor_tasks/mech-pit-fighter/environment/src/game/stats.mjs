import { classMultiplier } from "./data/chassis.mjs";

// Fixed refit value used for every mech so stats depend only on the roster entry
// and tonnage level. Keeps runs reproducible without a per-mech roll.
const REFIT = 15;

// How many points of current heat shave one point of effective gyro. A mech
// running hot is sluggish on the trigger and is likely to act last, so venting to
// shed heat can reclaim the initiative.
export const HEAT_GYRO_DIVISOR = 8;

// Targeting-computer bonus when a weapon's class matches the mech's specialty.
export const TARGETING_BONUS = 1.25;

export function structureStat(base, level) {
  return Math.floor(((2 * base + REFIT) * level) / 100) + level + 10;
}

export function poolStat(base, level) {
  return Math.floor(((2 * base + REFIT) * level) / 100) + 20;
}

export function otherStat(base, level) {
  return Math.floor(((2 * base + REFIT) * level) / 100) + 5;
}

// Compute the full stat block for a roster entry at a given tonnage level.
export function computeStats(entry, level) {
  const b = entry.base;
  return {
    structure: structureStat(b.structure, level),
    armor: poolStat(b.armor, level),
    firepower: otherStat(b.firepower, level),
    plating: otherStat(b.plating, level),
    gyro: otherStat(b.gyro, level),
    heat_capacity: poolStat(b.cooling, level),
  };
}

// Base effective gyro for the turn-order check: gyro stat minus a penalty that
// scales with current heat. The heat-cap bump is applied by the combat layer.
export function effectiveGyro(mech) {
  return mech.stats.gyro - Math.floor(mech.heat / HEAT_GYRO_DIVISOR);
}

export function targetingBonus(weapon, mech) {
  return weapon.class === mech.specialty ? TARGETING_BONUS : 1;
}

// Deterministic damage for one weapon shot. randomRoll and critRoll are values in
// [0, 1) supplied by the position-keyed RNG so the result is reproducible.
// guarded halves output (the defender vented or twisted that round). Returns the
// integer damage and the weapon-vs-chassis multiplier for reporting. This is the
// raw damage of the shot; armor absorbs it before structure (see combat.mjs).
export function damage(attacker, defender, weapon, randomRoll, critRoll, options = {}) {
  const { guarded = false } = options;
  const level = attacker.level;
  const atk = attacker.stats.firepower;
  const def = defender.stats.plating;
  const baseDamage = Math.floor(Math.floor(Math.floor((2 * level) / 5 + 2) * weapon.damage * atk / def) / 50) + 2;
  const multiplier = classMultiplier(weapon.class, defender.class);
  const crit = critRoll < 1 / 16 ? 1.5 : 1;
  const targeting = targetingBonus(weapon, attacker);
  const guardMult = guarded ? 0.5 : 1;
  // Damage roll spans 85% to 100% in whole-percent steps.
  const rollPercent = 85 + Math.floor(randomRoll * 16);
  let total = baseDamage * targeting * multiplier * crit * guardMult;
  total = Math.floor((total * rollPercent) / 100);
  return { amount: Math.max(1, total), multiplier, crit: crit > 1 };
}
