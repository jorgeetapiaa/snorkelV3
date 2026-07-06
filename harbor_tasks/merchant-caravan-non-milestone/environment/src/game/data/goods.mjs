// Trade goods catalogue. Each entry lists a base price (the reference value before
// a town's supply and demand and the leg's market swing are applied), a
// volatility that sets how far the price can drift up or down from the base at
// any town on any leg, a cargo weight per unit (heavier goods fill the caravan's
// capacity faster), a spoil fraction lost on every journey between towns (zero
// for durable goods), and a tier used only for flavour. Luxuries carry the
// highest base price and volatility, so their price gaps between towns are the
// largest, while staples are cheap, heavy, and sometimes perishable.
export const GOODS = {
  grain: { name: "grain", base_price: 10, volatility: 0.18, weight: 2, spoil: 0.12, tier: 1 },
  salt: { name: "salt", base_price: 18, volatility: 0.15, weight: 2, spoil: 0.0, tier: 1 },
  cloth: { name: "cloth", base_price: 32, volatility: 0.22, weight: 1, spoil: 0.0, tier: 1 },
  iron: { name: "iron", base_price: 48, volatility: 0.18, weight: 3, spoil: 0.0, tier: 2 },
  tea: { name: "tea", base_price: 60, volatility: 0.25, weight: 1, spoil: 0.06, tier: 2 },
  spice: { name: "spice", base_price: 85, volatility: 0.3, weight: 1, spoil: 0.05, tier: 2 },
  silk: { name: "silk", base_price: 150, volatility: 0.28, weight: 1, spoil: 0.0, tier: 3 },
  gems: { name: "gems", base_price: 300, volatility: 0.32, weight: 1, spoil: 0.0, tier: 3 },
};

export const GOOD_IDS = Object.keys(GOODS);
export const GOOD_INDEX = Object.fromEntries(GOOD_IDS.map((id, i) => [id, i]));

export function goodData(id) {
  const entry = GOODS[id];
  if (!entry) throw new Error(`unknown good ${id}`);
  return entry;
}
