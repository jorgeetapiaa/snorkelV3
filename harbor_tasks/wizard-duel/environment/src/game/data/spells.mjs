// Spell catalogue. Each spell has an element, a cast kind, base power, accuracy
// (percent), and a mana cost. Instant spells resolve in the initiative order of
// the turn. Channel spells are heavy nukes: they always resolve last in the turn
// (the caster forfeits initiative) and are interrupted if the caster takes enough
// damage that turn, but they hit far harder per cast. A spell can always be
// chosen, but casting an instant spell without enough mana on hand produces a
// miscast: half damage plus recoil onto the caster (see combat.mjs).
export const SPELLS = {
  // ember
  ember_bolt: { name: "ember_bolt", element: "ember", kind: "instant", power: 46, accuracy: 100, mana_cost: 12 },
  ember_blast: { name: "ember_blast", element: "ember", kind: "instant", power: 76, accuracy: 100, mana_cost: 22 },
  ember_nova: { name: "ember_nova", element: "ember", kind: "channel", power: 138, accuracy: 90, mana_cost: 40 },
  // frost
  frost_shard: { name: "frost_shard", element: "frost", kind: "instant", power: 46, accuracy: 100, mana_cost: 12 },
  frost_lance: { name: "frost_lance", element: "frost", kind: "instant", power: 76, accuracy: 100, mana_cost: 22 },
  frost_comet: { name: "frost_comet", element: "frost", kind: "channel", power: 138, accuracy: 90, mana_cost: 40 },
  // gale
  gale_jolt: { name: "gale_jolt", element: "gale", kind: "instant", power: 46, accuracy: 100, mana_cost: 12 },
  gale_gust: { name: "gale_gust", element: "gale", kind: "instant", power: 76, accuracy: 100, mana_cost: 22 },
  gale_tempest: { name: "gale_tempest", element: "gale", kind: "channel", power: 138, accuracy: 90, mana_cost: 40 },
};

export function spellData(id) {
  const spell = SPELLS[id];
  if (!spell) throw new Error(`unknown spell ${id}`);
  return spell;
}
