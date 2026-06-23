import { roll } from "../util/rng.mjs";
import { UNITS_BY_TIER } from "./data/units.mjs";

const KIND_SHOP_TIER = 1;
const KIND_SHOP_UNIT = 2;

// Shop tier odds per shop level. Index 0 is tier 1 ... index 4 is tier 5. Higher
// levels shift the distribution toward rarer, stronger tiers. Levels beyond the
// table clamp to the nearest defined level.
const SHOP_ODDS = {
  2: [0.75, 0.25, 0.0, 0.0, 0.0],
  3: [0.6, 0.35, 0.05, 0.0, 0.0],
  4: [0.45, 0.35, 0.18, 0.02, 0.0],
  5: [0.3, 0.35, 0.28, 0.07, 0.0],
  6: [0.22, 0.33, 0.3, 0.13, 0.02],
  7: [0.18, 0.3, 0.3, 0.18, 0.04],
  8: [0.15, 0.25, 0.3, 0.22, 0.08],
};

export function shopOdds(level) {
  const keys = Object.keys(SHOP_ODDS).map(Number);
  const min = Math.min(...keys);
  const max = Math.max(...keys);
  const clamped = Math.max(min, Math.min(max, Number(level)));
  return SHOP_ODDS[clamped];
}

function pickTier(odds, r) {
  let acc = 0;
  for (let tier = 1; tier <= 5; tier += 1) {
    acc += odds[tier - 1];
    if (r < acc) return tier;
  }
  // Fall back to the highest tier with non-zero odds.
  for (let tier = 5; tier >= 1; tier -= 1) {
    if (odds[tier - 1] > 0) return tier;
  }
  return 1;
}

// Deterministic shop offers for a position in the run. The same (seed, round,
// rollCount, level) always produces the same row, so a planner can reproduce
// every shop it will ever see. Returns an array of unit ids of length shopSize.
export function shopOffers(seed, round, rollCount, level, shopSize) {
  const odds = shopOdds(level);
  const offers = [];
  for (let slot = 0; slot < shopSize; slot += 1) {
    const tier = pickTier(odds, roll(seed, round, rollCount, slot, KIND_SHOP_TIER));
    const pool = UNITS_BY_TIER[tier];
    const index = Math.floor(roll(seed, round, rollCount, slot, KIND_SHOP_UNIT) * pool.length) % pool.length;
    offers.push(pool[index]);
  }
  return offers;
}
