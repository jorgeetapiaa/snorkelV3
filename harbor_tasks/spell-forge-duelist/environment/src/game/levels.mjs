import { clone } from "../util/clone.mjs";

// Per-level configuration. Each level fixes how many challengers stand in the
// gauntlet, the mage's own pool of hit points, armor, speed, and mana economy, how
// much health the mage recovers between bouts, the scaling knobs that grow each
// challenger's stats with its position in the gauntlet, and the score bar. Every
// challenger's element weakness, resistance, and stats are drawn deterministically
// from the run seed and the bout index (see data/challengers.mjs), so each seed is
// a different but fully reproducible gauntlet.
const FORGE = {
  // Maximum number of spells the mage may carry in a forged spellbook.
  book_size: 4,
  // Rounds a duel may run before the mage is judged to have failed to close it out.
  round_cap: 28,
};

const LEVELS = {
  1: {
    level: 1,
    name: "The Warded Circle",
    bouts: 8,
    mage: { hp_max: 272, armor: 6, speed: 12, mana_max: 13, mana_regen: 6 },
    recover_fraction: 0.31,
    challenger: {
      hp_base: 117,
      hp_grow: 21,
      hp_var: 0.15,
      armor_base: 4,
      armor_grow: 1.1,
      atk_base: 17,
      atk_grow: 2.6,
      speed_base: 9,
      speed_var: 5,
      atk_cooldown: 1,
      bounty_base: 120,
      bounty_grow: 25,
    },
    minimum_score: 1735,
  },
  2: {
    level: 2,
    name: "The Archon Gauntlet",
    bouts: 10,
    mage: { hp_max: 306, armor: 10, speed: 12, mana_max: 14, mana_regen: 7 },
    recover_fraction: 0.33,
    challenger: {
      hp_base: 131,
      hp_grow: 23,
      hp_var: 0.15,
      armor_base: 5,
      armor_grow: 1.5,
      atk_base: 18,
      atk_grow: 2.9,
      speed_base: 9,
      speed_var: 6,
      atk_cooldown: 1,
      bounty_base: 140,
      bounty_grow: 30,
    },
    minimum_score: 2753,
  },
};

export function levelConfig(level) {
  const base = LEVELS[Number(level)];
  if (!base) throw new Error(`unknown Spell Forge level ${level}`);
  return clone({ ...FORGE, ...base });
}
