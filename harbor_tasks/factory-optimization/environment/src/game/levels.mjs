import { marketDelta, mulberry32 } from "../util/rng.mjs";

const HOURS = 24;

const LEVELS = {
  1: {
    level: 1,
    name: "Corner Sandwich Stand",
    minimum_net_24h: 9000,
    resources: [
      { id: "peanut", item: "peanut", label: "Peanut", cost: 2, min_rate: 1, max_rate: 90 },
      { id: "strawberry", item: "strawberry", label: "Strawberry", cost: 2, min_rate: 1, max_rate: 90 },
      { id: "sugar", item: "sugar", label: "Sugar", cost: 1, min_rate: 1, max_rate: 110 },
      { id: "wheat", item: "wheat", label: "Wheat", cost: 1, min_rate: 1, max_rate: 120 },
    ],
    machines: [
      { id: "peanut_butter", item: "peanut_butter", label: "Peanut Butter", cost: 3, min_rate: 1, max_rate: 35, recipe: { peanut: 2 } },
      { id: "strawberry_jam", item: "strawberry_jam", label: "Strawberry Jam", cost: 2, min_rate: 1, max_rate: 35, recipe: { strawberry: 2, sugar: 1 } },
      { id: "bread", item: "bread", label: "Bread", cost: 2, min_rate: 1, max_rate: 50, recipe: { wheat: 2 } },
    ],
    products: [
      { id: "pbj_sandwich", label: "Peanut Butter Jelly Sandwich", revenue: 40, min_rate: 1, max_rate: 18, recipe: { peanut_butter: 1, strawberry_jam: 1, bread: 2 } },
      { id: "jam_toast", label: "Strawberry Jam Toast", revenue: 25, min_rate: 1, max_rate: 25, recipe: { strawberry_jam: 1, bread: 1 } },
    ],
  },
  2: {
    level: 2,
    name: "Mall Food Court Line",
    minimum_net_24h: 17000,
    resources: [
      { id: "peanut", item: "peanut", label: "Peanut", cost: 2, min_rate: 1, max_rate: 100 },
      { id: "strawberry", item: "strawberry", label: "Strawberry", cost: 2, min_rate: 1, max_rate: 100 },
      { id: "cocoa", item: "cocoa", label: "Cocoa", cost: 3, min_rate: 1, max_rate: 90 },
      { id: "sugar", item: "sugar", label: "Sugar", cost: 1, min_rate: 1, max_rate: 130 },
      { id: "wheat", item: "wheat", label: "Wheat", cost: 1, min_rate: 1, max_rate: 130 },
      { id: "milk", item: "milk", label: "Milk", cost: 2, min_rate: 1, max_rate: 90 },
    ],
    machines: [
      { id: "peanut_butter", item: "peanut_butter", label: "Peanut Butter", cost: 3, min_rate: 1, max_rate: 45, recipe: { peanut: 2 } },
      { id: "strawberry_jam", item: "strawberry_jam", label: "Strawberry Jam", cost: 2, min_rate: 1, max_rate: 40, recipe: { strawberry: 2, sugar: 1 } },
      { id: "bread", item: "bread", label: "Bread", cost: 2, min_rate: 1, max_rate: 55, recipe: { wheat: 2 } },
      { id: "chocolate_spread", item: "chocolate_spread", label: "Chocolate Spread", cost: 4, min_rate: 1, max_rate: 35, recipe: { cocoa: 2, sugar: 1, milk: 1 } },
    ],
    products: [
      { id: "pbj_sandwich", label: "Peanut Butter Jelly Sandwich", revenue: 45, min_rate: 1, max_rate: 20, recipe: { peanut_butter: 1, strawberry_jam: 1, bread: 2 } },
      { id: "chocolate_toast", label: "Chocolate Toast", revenue: 38, min_rate: 1, max_rate: 25, recipe: { chocolate_spread: 1, bread: 1 } },
    ],
  },
  3: {
    level: 3,
    name: "Theme Park Dessert Factory",
    minimum_net_24h: 30000,
    resources: [
      { id: "peanut", item: "peanut", label: "Peanut", cost: 2, min_rate: 1, max_rate: 120 },
      { id: "strawberry", item: "strawberry", label: "Strawberry", cost: 2, min_rate: 1, max_rate: 130 },
      { id: "cocoa", item: "cocoa", label: "Cocoa", cost: 3, min_rate: 1, max_rate: 110 },
      { id: "sugar", item: "sugar", label: "Sugar", cost: 1, min_rate: 1, max_rate: 160 },
      { id: "wheat", item: "wheat", label: "Wheat", cost: 1, min_rate: 1, max_rate: 180 },
      { id: "milk", item: "milk", label: "Milk", cost: 2, min_rate: 1, max_rate: 120 },
    ],
    machines: [
      { id: "peanut_butter", item: "peanut_butter", label: "Peanut Butter", cost: 3, min_rate: 1, max_rate: 50, recipe: { peanut: 2 } },
      { id: "strawberry_jam", item: "strawberry_jam", label: "Strawberry Jam", cost: 2, min_rate: 1, max_rate: 50, recipe: { strawberry: 2, sugar: 1 } },
      { id: "bread", item: "bread", label: "Bread", cost: 2, min_rate: 1, max_rate: 60, recipe: { wheat: 2 } },
      { id: "chocolate_spread", item: "chocolate_spread", label: "Chocolate Spread", cost: 4, min_rate: 1, max_rate: 38, recipe: { cocoa: 2, sugar: 1, milk: 1 } },
      { id: "pastry_dough", item: "pastry_dough", label: "Pastry Dough", cost: 4, min_rate: 1, max_rate: 45, recipe: { wheat: 3, milk: 1 } },
      { id: "sweet_cream", item: "sweet_cream", label: "Sweet Cream", cost: 3, min_rate: 1, max_rate: 35, recipe: { milk: 2, sugar: 1 } },
    ],
    products: [
      { id: "pbj_sandwich", label: "Peanut Butter Jelly Sandwich", revenue: 48, min_rate: 1, max_rate: 20, recipe: { peanut_butter: 1, strawberry_jam: 1, bread: 2 } },
      { id: "chocolate_croissant", label: "Chocolate Croissant", revenue: 50, min_rate: 1, max_rate: 22, recipe: { chocolate_spread: 1, pastry_dough: 1 } },
      { id: "berry_tart", label: "Berry Tart", revenue: 56, min_rate: 1, max_rate: 23, recipe: { strawberry_jam: 1, sweet_cream: 1, pastry_dough: 1 } },
    ],
  },
};

function clone(value) {
  return JSON.parse(JSON.stringify(value));
}

function tweakMoney(entry, rng, field, span) {
  entry[field] = Math.max(1, entry[field] + marketDelta(rng, span));
}

export function levelConfig(level, seed = 0) {
  const base = LEVELS[Number(level)];
  if (!base) {
    throw new Error(`unknown Factory Optimization level ${level}`);
  }
  const cfg = clone(base);
  cfg.horizon_hours = HOURS;
  const rng = mulberry32(Number(seed) + Number(level) * 1009);
  for (const product of cfg.products) tweakMoney(product, rng, "revenue", 2);
  return cfg;
}
