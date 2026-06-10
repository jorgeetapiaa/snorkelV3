import { effectiveness } from "./data/typechart.mjs";

// Fixed individual value used for every battler so stats depend only on species
// and level. Keeps runs reproducible without a per-Pokemon IV roll.
const IV = 15;

export function hpStat(base, level) {
  return Math.floor(((2 * base + IV) * level) / 100) + level + 10;
}

export function otherStat(base, level) {
  return Math.floor(((2 * base + IV) * level) / 100) + 5;
}

// Compute the full stat block for a species at a given level.
export function computeStats(speciesEntry, level) {
  const b = speciesEntry.base;
  return {
    hp: hpStat(b.hp, level),
    atk: otherStat(b.atk, level),
    def: otherStat(b.def, level),
    spa: otherStat(b.spa, level),
    spd: otherStat(b.spd, level),
    spe: otherStat(b.spe, level),
  };
}

// Effective speed, halved while paralyzed.
export function effectiveSpeed(mon) {
  const base = mon.stats.spe;
  return mon.status === "paralysis" ? Math.floor(base / 2) : base;
}

// Same-type attack bonus: 1.5x when the move type matches one of the user types.
export function stab(move, userTypes) {
  return userTypes.includes(move.type) ? 1.5 : 1;
}

// Deterministic damage for one hit. randomRoll and critRoll are values in [0, 1)
// supplied by the position-keyed RNG so the result is reproducible. Returns the
// integer damage and the type multiplier for reporting.
export function damage(attacker, defender, move, randomRoll, critRoll) {
  if (move.category === "status" || move.power <= 0) {
    return { amount: 0, multiplier: effectiveness(move.type, defender.types) };
  }
  const level = attacker.level;
  const isPhysical = move.category === "physical";
  let atk = isPhysical ? attacker.stats.atk : attacker.stats.spa;
  const def = isPhysical ? defender.stats.def : defender.stats.spd;
  // A burn halves physical attack output.
  if (isPhysical && attacker.status === "burn") atk = Math.floor(atk / 2);

  const baseDamage = Math.floor(Math.floor((Math.floor((2 * level) / 5 + 2) * move.power * atk) / def) / 50) + 2;
  const multiplier = effectiveness(move.type, defender.types);
  if (multiplier === 0) return { amount: 0, multiplier: 0 };

  const crit = critRoll < 1 / 16 ? 1.5 : 1;
  const stabMult = stab(move, attacker.types);
  // Damage roll spans 85% to 100% in whole-percent steps.
  const rollPercent = 85 + Math.floor(randomRoll * 16);
  let total = baseDamage * stabMult * multiplier * crit;
  total = Math.floor((total * rollPercent) / 100);
  return { amount: Math.max(1, total), multiplier, crit: crit > 1 };
}
