// Card catalogue. Every card lists an energy cost, a type (attack, skill, or
// power), a rarity, and an effects block. Effects are applied in a fixed order
// when the card is played:
//   strength / dexterity   flat, permanent-for-the-fight self buffs
//   strength_per_turn      a power that grants strength at the start of each turn
//   poison_per_turn        a power that applies poison to the enemy each turn
//   block                  block gained this turn (dexterity is added on top)
//   damage x hits          attack damage dealt to the enemy, per hit
//   poison                 poison stacks applied to the enemy
//   poison_multiply        multiplies the enemy's current poison stacks
//   vulnerable / weak      debuff stacks applied to the enemy
//   energy                 energy gained this turn
//   draw                   cards drawn from the draw pile
// Attacks and skills go to the discard pile after resolving; powers are removed
// from the deck for the rest of the fight. Damage scales with strength, is cut
// by weak on the attacker, and is amplified by vulnerable on the defender.
export const CARDS = {
  // Starter cards. These make up the opening deck and are never offered as a
  // reward, so the deck only grows with the cards a run drafts between fights.
  strike: { name: "strike", type: "attack", cost: 1, rarity: "starter", effects: { damage: 6 } },
  defend: { name: "defend", type: "skill", cost: 1, rarity: "starter", effects: { block: 5 } },

  // Common draft cards.
  quick_slash: { name: "quick_slash", type: "attack", cost: 1, rarity: "common", effects: { damage: 8, draw: 1 } },
  iron_wave: { name: "iron_wave", type: "attack", cost: 1, rarity: "common", effects: { damage: 5, block: 5 } },
  shrug_it_off: { name: "shrug_it_off", type: "skill", cost: 1, rarity: "common", effects: { block: 8, draw: 1 } },
  twin_strike: { name: "twin_strike", type: "attack", cost: 1, rarity: "common", effects: { damage: 5, hits: 2 } },
  bash: { name: "bash", type: "attack", cost: 2, rarity: "common", effects: { damage: 8, vulnerable: 2 } },
  deep_stab: { name: "deep_stab", type: "skill", cost: 1, rarity: "common", effects: { poison: 5 } },
  pommel_strike: { name: "pommel_strike", type: "attack", cost: 1, rarity: "common", effects: { damage: 9, draw: 1 } },

  // Uncommon draft cards.
  inflame: { name: "inflame", type: "power", cost: 1, rarity: "uncommon", effects: { strength: 2 } },
  uppercut: { name: "uppercut", type: "attack", cost: 2, rarity: "uncommon", effects: { damage: 13, weak: 1, vulnerable: 1 } },
  intimidate: { name: "intimidate", type: "skill", cost: 1, rarity: "uncommon", effects: { weak: 3 } },
  footwork: { name: "footwork", type: "power", cost: 1, rarity: "uncommon", effects: { dexterity: 2 } },
  noxious_fumes: { name: "noxious_fumes", type: "power", cost: 1, rarity: "uncommon", effects: { poison_per_turn: 3 } },
  battle_trance: { name: "battle_trance", type: "skill", cost: 0, rarity: "uncommon", effects: { draw: 3 } },

  // Rare draft cards.
  demon_form: { name: "demon_form", type: "power", cost: 3, rarity: "rare", effects: { strength_per_turn: 2 } },
  bludgeon: { name: "bludgeon", type: "attack", cost: 3, rarity: "rare", effects: { damage: 32 } },
  catalyst: { name: "catalyst", type: "skill", cost: 1, rarity: "rare", effects: { poison_multiply: 2 } },
};

export const CARD_IDS = Object.keys(CARDS);

// The opening deck every run starts with: five strikes and five defends.
export const STARTER_DECK = [
  "strike",
  "strike",
  "strike",
  "strike",
  "strike",
  "defend",
  "defend",
  "defend",
  "defend",
  "defend",
];

// Draftable cards grouped by rarity. Reward offers are drawn from these pools.
export const OFFER_POOL = (() => {
  const pool = { common: [], uncommon: [], rare: [] };
  for (const id of CARD_IDS) {
    const rarity = CARDS[id].rarity;
    if (rarity in pool) pool[rarity].push(id);
  }
  return pool;
})();

export function cardData(id) {
  const entry = CARDS[id];
  if (!entry) throw new Error(`unknown card ${id}`);
  return entry;
}
