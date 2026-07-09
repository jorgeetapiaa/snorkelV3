import { roll } from "../util/rng.mjs";
import { PLAYERS_BY_TIER } from "./data/players.mjs";

const KIND_WAIVER_TIER = 1;
const KIND_WAIVER_PLAYER = 2;

const WAIVER_ODDS = {
  2: [0.75, 0.25, 0.0, 0.0, 0.0],
  3: [0.6, 0.35, 0.05, 0.0, 0.0],
  4: [0.45, 0.35, 0.18, 0.02, 0.0],
  5: [0.3, 0.35, 0.28, 0.07, 0.0],
  6: [0.22, 0.33, 0.3, 0.13, 0.02],
  7: [0.18, 0.3, 0.3, 0.18, 0.04],
  8: [0.15, 0.25, 0.3, 0.22, 0.08],
};

export function waiverOdds(lineupCap) {
  const keys = Object.keys(WAIVER_ODDS).map(Number);
  const min = Math.min(...keys);
  const max = Math.max(...keys);
  const clamped = Math.max(min, Math.min(max, Number(lineupCap)));
  return WAIVER_ODDS[clamped];
}

function pickTier(odds, r) {
  let acc = 0;
  for (let tier = 1; tier <= 5; tier += 1) {
    acc += odds[tier - 1];
    if (r < acc) return tier;
  }
  for (let tier = 5; tier >= 1; tier -= 1) {
    if (odds[tier - 1] > 0) return tier;
  }
  return 1;
}

export function waiverOffers(seed, week, scoutCount, lineupCap, offerSize) {
  const odds = waiverOdds(lineupCap);
  const offers = [];
  for (let slot = 0; slot < offerSize; slot += 1) {
    const tier = pickTier(odds, roll(seed, week, scoutCount, slot, KIND_WAIVER_TIER));
    const pool = PLAYERS_BY_TIER[tier];
    const index = Math.floor(roll(seed, week, scoutCount, slot, KIND_WAIVER_PLAYER) * pool.length) % pool.length;
    offers.push(pool[index]);
  }
  return offers;
}
