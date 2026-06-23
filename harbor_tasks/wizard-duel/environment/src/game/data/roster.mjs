// Mage roster. Each entry lists a ward (the defensive element the mage is armored
// in, which the attacker's element is checked against), a specialty element (whose
// spells gain a mastery bonus), the five base stats (vitality, power, resolve,
// focus, wisdom), and a fixed spellbook. Covens and enemy challengers are drawn
// from this roster, so every mage has a known set of options. wisdom feeds the
// mana pool; focus and current mana decide which mage acts first.
export const ROSTER = {
  pyromar: { name: "pyromar", ward: "frost", specialty: "ember", base: { vitality: 150, power: 120, resolve: 105, focus: 45, wisdom: 95 }, spells: ["ember_bolt", "ember_blast", "ember_nova", "frost_shard"] },
  cinderveil: { name: "cinderveil", ward: "ember", specialty: "ember", base: { vitality: 140, power: 95, resolve: 130, focus: 50, wisdom: 100 }, spells: ["ember_bolt", "ember_blast", "ember_nova"] },
  ashwarden: { name: "ashwarden", ward: "gale", specialty: "ember", base: { vitality: 135, power: 110, resolve: 120, focus: 40, wisdom: 110 }, spells: ["ember_bolt", "ember_blast", "gale_jolt"] },
  emberadept: { name: "emberadept", ward: "frost", specialty: "ember", base: { vitality: 120, power: 108, resolve: 100, focus: 76, wisdom: 102 }, spells: ["ember_bolt", "ember_blast", "ember_nova", "gale_jolt"] },
  sparkacolyte: { name: "sparkacolyte", ward: "gale", specialty: "ember", base: { vitality: 88, power: 120, resolve: 65, focus: 128, wisdom: 85 }, spells: ["ember_bolt", "ember_blast", "ember_nova"] },
  glaciar: { name: "glaciar", ward: "gale", specialty: "frost", base: { vitality: 145, power: 100, resolve: 125, focus: 48, wisdom: 105 }, spells: ["frost_shard", "frost_lance", "frost_comet", "ember_bolt"] },
  rimewall: { name: "rimewall", ward: "frost", specialty: "frost", base: { vitality: 150, power: 96, resolve: 128, focus: 46, wisdom: 100 }, spells: ["frost_shard", "frost_lance"] },
  frostadept: { name: "frostadept", ward: "ember", specialty: "frost", base: { vitality: 122, power: 112, resolve: 98, focus: 80, wisdom: 98 }, spells: ["frost_shard", "frost_lance", "frost_comet"] },
  sleetcaller: { name: "sleetcaller", ward: "gale", specialty: "frost", base: { vitality: 118, power: 110, resolve: 100, focus: 80, wisdom: 102 }, spells: ["frost_shard", "frost_lance", "gale_jolt"] },
  hailacolyte: { name: "hailacolyte", ward: "ember", specialty: "frost", base: { vitality: 85, power: 122, resolve: 60, focus: 132, wisdom: 82 }, spells: ["frost_shard", "frost_lance", "frost_comet"] },
  zephyrarch: { name: "zephyrarch", ward: "ember", specialty: "gale", base: { vitality: 142, power: 98, resolve: 122, focus: 50, wisdom: 105 }, spells: ["gale_jolt", "gale_gust", "gale_tempest", "frost_shard"] },
  stormadept: { name: "stormadept", ward: "frost", specialty: "gale", base: { vitality: 125, power: 120, resolve: 92, focus: 70, wisdom: 96 }, spells: ["gale_jolt", "gale_gust", "gale_tempest"] },
  tempestacolyte: { name: "tempestacolyte", ward: "frost", specialty: "gale", base: { vitality: 80, power: 128, resolve: 58, focus: 135, wisdom: 80 }, spells: ["gale_jolt", "gale_gust", "gale_tempest"] },
  galewarden: { name: "galewarden", ward: "ember", specialty: "gale", base: { vitality: 138, power: 100, resolve: 118, focus: 42, wisdom: 108 }, spells: ["gale_jolt", "gale_gust"] },
  mistweaver: { name: "mistweaver", ward: "gale", specialty: "gale", base: { vitality: 120, power: 115, resolve: 95, focus: 76, wisdom: 96 }, spells: ["gale_jolt", "gale_gust", "ember_bolt"] },
};

export const ROSTER_IDS = Object.keys(ROSTER);

export function mageData(id) {
  const entry = ROSTER[id];
  if (!entry) throw new Error(`unknown mage ${id}`);
  return entry;
}
