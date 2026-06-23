import { schoolMultiplier } from "./data/schools.mjs";

// Fixed attunement value used for every mage so stats depend only on the roster
// entry and circle level. Keeps runs reproducible without a per-mage roll.
const ATTUNE = 15;

// How many points of current mana add one point of effective focus. A mage with
// a full reservoir weaves faster and acts earlier, so meditating to recover mana
// can reclaim the initiative.
export const MANA_FOCUS_DIVISOR = 6;

// Mastery bonus when a spell's element matches the caster's specialty.
export const MASTERY_BONUS = 1.25;

// A channeled nuke hits a little harder still for the risk of forfeiting
// initiative and exposing the cast to interruption.
export const CHANNEL_BONUS = 1.1;

// A miscast (casting without enough mana) deals half damage and recoils onto the
// caster for this fraction of the caster's maximum vitality.
export const OVERCAST_RECOIL = 0.08;

export function vitalityStat(base, level) {
  return Math.floor(((2 * base + ATTUNE) * level) / 100) + level + 10;
}

export function otherStat(base, level) {
  return Math.floor(((2 * base + ATTUNE) * level) / 100) + 5;
}

export function manaStat(base, level) {
  return Math.floor(((2 * base + ATTUNE) * level) / 100) + 20;
}

// Compute the full stat block for a roster entry at a given circle level.
export function computeStats(entry, level) {
  const b = entry.base;
  return {
    vitality: vitalityStat(b.vitality, level),
    power: otherStat(b.power, level),
    resolve: otherStat(b.resolve, level),
    focus: otherStat(b.focus, level),
    mana: manaStat(b.wisdom, level),
  };
}

// Base effective focus for the turn-order check: focus stat plus a bonus that
// scales with current mana. A drained mage is slower to weave. Channeling
// forfeits initiative entirely and is handled by the combat layer.
export function effectiveFocus(mage) {
  return mage.stats.focus + Math.floor(mage.mana / MANA_FOCUS_DIVISOR);
}

export function masteryBonus(spell, mage) {
  return spell.element === mage.specialty ? MASTERY_BONUS : 1;
}

// Deterministic damage for one spell. randomRoll and critRoll are values in
// [0, 1) supplied by the position-keyed RNG so the result is reproducible.
// miscast halves output (a spell forced through without enough mana), guarded
// halves output (the defender meditated and warded that turn), and channeled
// adds the channel bonus. Returns the integer damage and the element-vs-ward
// multiplier for reporting.
export function damage(attacker, defender, spell, randomRoll, critRoll, options = {}) {
  const { miscast = false, guarded = false, channeled = false } = options;
  const level = attacker.level;
  const atk = attacker.stats.power;
  const def = defender.stats.resolve;
  const baseDamage = Math.floor(Math.floor(Math.floor((2 * level) / 5 + 2) * spell.power * atk / def) / 50) + 2;
  const multiplier = schoolMultiplier(spell.element, defender.ward);
  const crit = critRoll < 1 / 16 ? 1.5 : 1;
  const mastery = masteryBonus(spell, attacker);
  const miscastMult = miscast ? 0.5 : 1;
  const guardMult = guarded ? 0.5 : 1;
  const channelMult = channeled ? CHANNEL_BONUS : 1;
  // Damage roll spans 85% to 100% in whole-percent steps.
  const rollPercent = 85 + Math.floor(randomRoll * 16);
  let total = baseDamage * mastery * multiplier * crit * miscastMult * guardMult * channelMult;
  total = Math.floor((total * rollPercent) / 100);
  return { amount: Math.max(1, total), multiplier, crit: crit > 1, miscast };
}
