import { clone } from "../util/clone.mjs";

// Per-level configuration. A level fixes the shape of the construct phase (the
// seeded pool and the deck-legality rule), the duel gauntlet (how many opponents,
// hero life, mana cap, board cap, opening hand, and the per-duel turn cap), the
// opponent scaling across the gauntlet, and the score weights and bar. The pool,
// the per-duel shuffle, and every opponent deck are drawn deterministically from
// the run seed (see deck.mjs and opponent.mjs), so each seed is a different but
// fully reproducible run.
const LEVELS = {
  1: {
    level: 1,
    name: "Proving Circuit",
    duels: 8,
    hero_life: 30,
    mana_cap: 10,
    board_cap: 7,
    opening_hand: 4,
    turn_cap: 30,
    fatigue_start: 1,
    mulligan_min: 1,
    mulligan_cost: 2,
    deck_rule: { deck_size: 20, min_creatures: 13, max_copies: 3 },
    // The seeded pool is stratified so every seed can build a healthy curve: a
    // guaranteed minimum of cheap (cost <= 2), mid (cost 3-4), and high (cost >= 5)
    // creatures, plus at least one direct-damage spell among the spell offers.
    pool: { creature_offers: 9, spell_offers: 3, min_cheap: 3, min_mid: 3, min_high: 2, min_bolt: 1 },
    opponent: {
      life_base: 20,
      life_grow: 3,
      deck_size: 20,
      opening_hand: 3,
      // Every this-many duels the opponent starts a duel with one extra maximum
      // mana. Set high so the opponent shares the player's mana curve and the
      // gauntlet is a fair tempo race decided by deck quality and piloting.
      mana_bonus_every: 6,
      // As the gauntlet deepens the opponent's deck is drawn from a rising cost
      // floor and ceiling, so late opponents field bigger, tougher boards.
      cost_floor_base: 1,
      cost_floor_grow: 0.25,
      cost_ceil_base: 3,
      cost_ceil_grow: 0.5,
      creature_ratio: 0.8,
    },
    bounty: { base: 60, grow: 20 },
    score: { life_bonus_weight: 1 },
    minimum_score: 650,
  },
};

export function levelConfig(level) {
  const base = LEVELS[Number(level)];
  if (!base) throw new Error(`unknown trading card level ${level}`);
  return clone(base);
}
