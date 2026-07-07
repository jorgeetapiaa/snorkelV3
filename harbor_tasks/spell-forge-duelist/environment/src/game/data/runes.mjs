// Rune catalogue. A spell is forged from exactly one base rune plus zero or more
// modifier runes. The base rune sets the spell's element, its raw power, its mana
// cost, and its cooldown (rounds before it can be cast again). Light bases are
// cheap and recharge every round; heavy bases hit far harder but cost more mana
// and sit on a longer cooldown. The neutral force base ignores elemental
// resistance and never triggers reactions.
export const BASE_RUNES = {
  ember: { id: "ember", element: "fire", power: 20, mana: 3, cooldown: 1 },
  frost_shard: { id: "frost_shard", element: "frost", power: 18, mana: 3, cooldown: 1 },
  spark: { id: "spark", element: "storm", power: 19, mana: 3, cooldown: 1 },
  flare: { id: "flare", element: "fire", power: 34, mana: 7, cooldown: 2 },
  glacier: { id: "glacier", element: "frost", power: 32, mana: 7, cooldown: 2 },
  thunderhead: { id: "thunderhead", element: "storm", power: 33, mana: 7, cooldown: 2 },
  force_bolt: { id: "force_bolt", element: "force", power: 22, mana: 4, cooldown: 1 },
};

// Modifier runes each add mana cost and change how a spell behaves. A spell may
// carry at most MAX_MODS distinct modifiers.
//   amplify  raises power by a large fraction
//   pierce   ignores the target's armor and softens its elemental resistance
//   hasten   shortens the spell's cooldown by one round
//   kindle   applies the base element's lingering status on every hit
//   twin     the spell strikes twice in one cast, each strike at reduced power,
//            giving two chances to apply auras and trigger reactions
export const MOD_RUNES = {
  amplify: { id: "amplify", mana: 3, power_mult: 1.4, tags: ["power"] },
  pierce: { id: "pierce", mana: 2, tags: ["pierce"] },
  hasten: { id: "hasten", mana: 2, cooldown_delta: -1, tags: ["tempo"] },
  kindle: { id: "kindle", mana: 2, tags: ["status"] },
  twin: { id: "twin", mana: 4, strikes: 2, strike_mult: 0.6, tags: ["power"] },
};

export const MAX_MODS = 2;

// Combining two power modifiers on one spell (amplify and twin) makes it unstable
// and cuts total power. Combining pierce and kindle focuses the brand: a small
// power bonus and a longer status.
export const UNSTABLE_MULT = 0.7;
export const FOCUSED_POWER_BONUS = 0.1;
export const FOCUSED_STATUS_BONUS_ROUNDS = 1;

export const BASE_RUNE_IDS = Object.keys(BASE_RUNES);
export const MOD_RUNE_IDS = Object.keys(MOD_RUNES);

export function baseRune(id) {
  const entry = BASE_RUNES[id];
  if (!entry) throw new Error(`unknown base rune ${id}`);
  return entry;
}

export function modRune(id) {
  const entry = MOD_RUNES[id];
  if (!entry) throw new Error(`unknown modifier rune ${id}`);
  return entry;
}
