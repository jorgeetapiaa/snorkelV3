import { GOODS, GOOD_IDS } from "./data/goods.mjs";
import { TOWNS } from "./data/towns.mjs";
import { guardHireCost, wagonCost } from "./pricing.mjs";

function goodsCatalog() {
  const catalog = {};
  for (const [id, entry] of Object.entries(GOODS)) {
    catalog[id] = {
      base_price: entry.base_price,
      volatility: entry.volatility,
      weight: entry.weight,
      spoil: entry.spoil,
    };
  }
  return catalog;
}

function townCodex() {
  const codex = {};
  for (const [id, entry] of Object.entries(TOWNS)) {
    codex[id] = { produces: [...entry.produces], demands: [...entry.demands] };
  }
  return codex;
}

// Value of the goods currently on board if sold at the current town's sell quotes.
function liquidation(run) {
  const market = run.markets[run.leg];
  let total = 0;
  for (const good of GOOD_IDS) total += run.cargo[good] * market[good].sell;
  return total;
}

export function publicState(game, serverInfo) {
  const run = game.run;
  const cfg = run.cfg;
  const complete = run.status === "complete";
  const stopIndex = Math.min(run.leg, run.legs - 1);
  const town = run.itinerary[stopIndex];
  const nextLeg = run.leg + 1;
  const hasNext = !complete && nextLeg < run.legs;
  return {
    level: game.level,
    seed: game.seed,
    route_name: cfg.name,
    legs_total: run.legs,
    leg: complete ? run.legs : run.leg + 1,
    current_town: town,
    status: run.status,
    end_reason: run.end_reason,
    score: run.score,
    minimum_score: cfg.minimum_score,
    gold: run.gold,
    capacity: run.capacity,
    cargo_used: run.cargo_weight,
    cargo_free: run.capacity - run.cargo_weight,
    guards: run.guards,
    wagons: run.wagons,
    wagon_capacity: cfg.wagon_capacity,
    cargo: { ...run.cargo },
    market: complete ? null : run.markets[run.leg],
    next_town: hasNext
      ? {
          town: run.itinerary[nextLeg],
          market: run.markets[nextLeg],
          journey_event: run.events[run.leg],
        }
      : null,
    journeys_remaining: Math.max(0, run.legs - 1 - run.leg),
    circuit: [...cfg.circuit],
    goods_catalog: goodsCatalog(),
    town_codex: townCodex(),
    upgrade_costs: { guard: guardHireCost(cfg, run.guards), wagon: wagonCost(cfg, run.wagons) },
    net_worth: complete ? run.gold : run.gold + liquidation(run),
    tolls_paid: run.tolls_paid,
    raided_units: run.raided_units,
    spoiled_units: run.spoiled_units,
    server_info: serverInfo(),
  };
}
