import { roll } from "../util/rng.mjs";
import { GOODS, GOOD_INDEX, goodData } from "./data/goods.mjs";
import { DEMAND_FACTOR, PRODUCE_FACTOR, TOWN_INDEX, townData } from "./data/towns.mjs";

const KIND_PRICE = 3;

// The buy and sell quote at a town are set a fixed fraction above and below the
// same mid price, so a good can never be flipped for profit inside one town; the
// gain has to come from the price gap between towns.
export const PRICE_MARGIN = 0.08;

// Supply and demand multiplier for a good at a town.
export function townFactor(good, townId) {
  const town = townData(townId);
  if (town.produces.includes(good)) return PRODUCE_FACTOR;
  if (town.demands.includes(good)) return DEMAND_FACTOR;
  return 1.0;
}

// Deterministic mid price of a good at a town on a given leg. The base price is
// scaled by the town's supply-and-demand factor and by a per-leg market swing in
// [1 - volatility, 1 + volatility) drawn from the seed, town, leg, and good.
export function midPrice(good, townId, leg, seed) {
  const g = goodData(good);
  const factor = townFactor(good, townId);
  const n = roll(seed, TOWN_INDEX[townId], leg, GOOD_INDEX[good], KIND_PRICE);
  const swing = 1 + g.volatility * (2 * n - 1);
  return g.base_price * factor * swing;
}

export function buyPrice(good, townId, leg, seed) {
  return Math.max(1, Math.ceil(midPrice(good, townId, leg, seed) * (1 + PRICE_MARGIN)));
}

export function sellPrice(good, townId, leg, seed) {
  return Math.max(1, Math.floor(midPrice(good, townId, leg, seed) * (1 - PRICE_MARGIN)));
}

// The full market at a town on a leg: a buy and sell quote for every good.
export function buildMarket(townId, leg, seed) {
  const market = {};
  for (const good of Object.keys(GOODS)) {
    market[good] = {
      buy: buyPrice(good, townId, leg, seed),
      sell: sellPrice(good, townId, leg, seed),
    };
  }
  return market;
}

// Gold to hire the next guard given how many are already hired. Each guard costs
// more than the last.
export function guardHireCost(cfg, currentGuards) {
  return Math.round(cfg.guard_base_cost * (1 + Number(currentGuards)));
}

// Gold to add the next wagon given how many are already owned. Each wagon costs
// more than the last and adds a fixed block of cargo capacity.
export function wagonCost(cfg, currentWagons) {
  return Math.round(cfg.wagon_base_cost * (1 + Number(currentWagons)));
}
