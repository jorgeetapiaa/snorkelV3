import { shotMultiplier } from "./data/shots.mjs";

// Fixed fitting-out value used for every ship so stats depend only on the
// roster entry and rate level. Keeps runs reproducible without a per-ship roll.
const OUTFIT = 15;

// How many points of current crew add one point of effective helm. A ship with
// a full, fresh crew works its sails faster and is quicker to bring its guns to
// bear, so spending a turn to brace and rally the crew can reclaim initiative.
export const CREW_HELM_DIVISOR = 6;

// The weather gage (the upwind position) is the central positional advantage. A
// ship that holds it works its sails first (a flat bump to effective helm),
// rakes the enemy for extra damage when it fires (GAGE_DAMAGE_BONUS), and is a
// harder target while it holds the wind, so volleys aimed at the gage holder
// land for less (GAGE_DEFENSE_MULT). The gage is contested with the maneuver
// action.
export const GAGE_HELM_BONUS = 25;
export const GAGE_DAMAGE_BONUS = 1.15;
export const GAGE_DEFENSE_MULT = 0.8;

export function hullStat(base, level) {
  return Math.floor(((2 * base + OUTFIT) * level) / 100) + level + 10;
}

export function otherStat(base, level) {
  return Math.floor(((2 * base + OUTFIT) * level) / 100) + 5;
}

export function crewStat(base, level) {
  return Math.floor(((2 * base + OUTFIT) * level) / 100) + 20;
}

// Compute the full stat block for a roster entry at a given rate level.
export function computeStats(entry, level) {
  const b = entry.base;
  return {
    hull: hullStat(b.hull, level),
    gunnery: otherStat(b.gunnery, level),
    timbers: otherStat(b.timbers, level),
    helm: otherStat(b.helm, level),
    crew: crewStat(b.discipline, level),
  };
}

// Base effective helm for the turn-order check: helm stat plus a bonus that
// scales with current crew. A short-handed ship is slower to come about. The
// weather-gage bump is applied by the combat layer, which knows which side
// holds the gage.
export function effectiveHelm(ship) {
  return ship.stats.helm + Math.floor(ship.crew / CREW_HELM_DIVISOR);
}

// Gun-deck style bonus: 1.25x when the battery's shot family matches the ship's
// specialty.
export function styleBonus(battery, ship) {
  return battery.shot === ship.specialty ? 1.25 : 1;
}

// Deterministic damage for one battery volley. randomRoll and critRoll are
// values in [0, 1) supplied by the position-keyed RNG so the result is
// reproducible. fatigued halves output (a volley fired with the crew too thin
// to work the guns) and braced halves output (the defender battened down that
// round). gage adds a raking bonus when the firing ship holds the weather gage;
// targetGage reduces output when the defender holds it. Returns the integer
// damage and the shot-vs-rate multiplier for reporting.
export function damage(attacker, defender, battery, randomRoll, critRoll, options = {}) {
  const { fatigued = false, braced = false, gage = false, targetGage = false } = options;
  const level = attacker.level;
  const atk = attacker.stats.gunnery;
  const def = defender.stats.timbers;
  const baseDamage = Math.floor(Math.floor(Math.floor((2 * level) / 5 + 2) * battery.power * atk / def) / 50) + 2;
  const multiplier = shotMultiplier(battery.shot, defender.rate);
  const crit = critRoll < 1 / 16 ? 1.5 : 1;
  const style = styleBonus(battery, attacker);
  const fatigueMult = fatigued ? 0.5 : 1;
  const braceMult = braced ? 0.5 : 1;
  const gageMult = gage ? GAGE_DAMAGE_BONUS : 1;
  const leewardMult = targetGage ? GAGE_DEFENSE_MULT : 1;
  // Damage roll spans 85% to 100% in whole-percent steps.
  const rollPercent = 85 + Math.floor(randomRoll * 16);
  let total = baseDamage * style * multiplier * crit * fatigueMult * braceMult * gageMult * leewardMult;
  total = Math.floor((total * rollPercent) / 100);
  return { amount: Math.max(1, total), multiplier, crit: crit > 1, fatigued };
}
