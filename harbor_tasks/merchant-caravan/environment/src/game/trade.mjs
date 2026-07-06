import { conflict } from "../http/errors.mjs";
import { GOODS, GOOD_IDS, goodData } from "./data/goods.mjs";
import { guardMitigation } from "./data/events.mjs";
import { guardHireCost, wagonCost } from "./pricing.mjs";

// Total cargo weight currently on board.
export function cargoWeight(run) {
  let total = 0;
  for (const good of GOOD_IDS) total += GOODS[good].weight * run.cargo[good];
  return total;
}

function buyGoods(run, cfg, action, report) {
  const good = action.good;
  const qty = action.qty;
  const market = run.markets[run.leg];
  const price = market[good].buy;
  const weight = goodData(good).weight * qty;
  if (run.cargo_weight + weight > run.capacity) {
    throw conflict("not enough cargo capacity for that purchase");
  }
  const cost = price * qty;
  if (run.gold < cost) throw conflict("not enough gold for that purchase");
  run.gold -= cost;
  run.cargo[good] += qty;
  run.cargo_weight += weight;
  report.events.push({ kind: "buy", good, qty, price, cost });
}

function sellGoods(run, cfg, action, report) {
  const good = action.good;
  const qty = action.qty;
  if (run.cargo[good] < qty) throw conflict("not enough cargo of that good to sell");
  const market = run.markets[run.leg];
  const price = market[good].sell;
  const revenue = price * qty;
  run.gold += revenue;
  run.cargo[good] -= qty;
  run.cargo_weight -= goodData(good).weight * qty;
  report.events.push({ kind: "sell", good, qty, price, revenue });
}

function upgradeCaravan(run, cfg, action, report) {
  if (action.kind === "guard") {
    const cost = guardHireCost(cfg, run.guards);
    if (run.gold < cost) throw conflict("not enough gold to hire a guard");
    run.gold -= cost;
    run.guards += 1;
    report.events.push({ kind: "upgrade", upgrade: "guard", guards: run.guards, cost });
    return;
  }
  if (action.kind === "wagon") {
    const cost = wagonCost(cfg, run.wagons);
    if (run.gold < cost) throw conflict("not enough gold to add a wagon");
    run.gold -= cost;
    run.wagons += 1;
    run.capacity += cfg.wagon_capacity;
    report.events.push({ kind: "upgrade", upgrade: "wagon", capacity: run.capacity, cost });
    return;
  }
  throw conflict("unknown upgrade kind");
}

// Apply one journey's hazard to the run in place.
function applyHazard(run, cfg, event, report) {
  if (event.kind === "raid") {
    const fraction = cfg.event_knobs.raid_base * (0.5 + event.magnitude) * (1 - guardMitigation(run.guards));
    let stolen = 0;
    for (const good of GOOD_IDS) {
      const lost = Math.floor(run.cargo[good] * fraction);
      if (lost > 0) {
        run.cargo[good] -= lost;
        stolen += lost;
      }
    }
    run.raided_units += stolen;
    report.events.push({ kind: "raid", magnitude: event.magnitude, guards: run.guards, units_lost: stolen });
    return;
  }
  if (event.kind === "toll") {
    const owed = Math.ceil(cargoWeight(run) * cfg.event_knobs.toll_rate * (0.5 + event.magnitude));
    const paid = Math.min(run.gold, owed);
    run.gold -= paid;
    run.tolls_paid += paid;
    report.events.push({ kind: "toll", magnitude: event.magnitude, gold_paid: paid });
    return;
  }
  report.events.push({ kind: "clear" });
}

// Spoil perishable goods for one journey.
function applySpoilage(run, report) {
  let spoiled = 0;
  for (const good of GOOD_IDS) {
    const rate = GOODS[good].spoil;
    if (rate <= 0 || run.cargo[good] <= 0) continue;
    const lost = Math.floor(run.cargo[good] * rate);
    if (lost > 0) {
      run.cargo[good] -= lost;
      spoiled += lost;
    }
  }
  if (spoiled > 0) {
    run.spoiled_units += spoiled;
    report.events.push({ kind: "spoilage", units_lost: spoiled });
  }
}

function travel(run, cfg, report) {
  if (run.leg >= run.legs - 1) {
    run.status = "complete";
    run.end_reason = "route_complete";
    report.events.push({ kind: "arrive_home", gold: run.gold });
    return;
  }
  const event = run.events[run.leg];
  applyHazard(run, cfg, event, report);
  applySpoilage(run, report);
  run.cargo_weight = cargoWeight(run);
  run.leg += 1;
  run.legs_traveled += 1;
  report.events.push({ kind: "arrive", town: run.itinerary[run.leg], leg: run.leg + 1 });
}

// Resolve one decision. action is one of:
//   { type: "buy", good, qty }     buy goods at the current town's buy price
//   { type: "sell", good, qty }    sell goods at the current town's sell price
//   { type: "upgrade", kind }      hire a guard or add a wagon
//   { type: "travel" }             journey to the next stop (or end the run)
// Mutates run, sets run.score to current gold, and returns a turn report.
export function resolveTurn(run, cfg, action) {
  if (run.status === "complete") throw conflict("the run is already complete");
  const report = { leg: run.leg + 1, events: [], gold_delta: 0, score_delta: 0 };
  const startGold = run.gold;
  switch (action.type) {
    case "buy":
      buyGoods(run, cfg, action, report);
      break;
    case "sell":
      sellGoods(run, cfg, action, report);
      break;
    case "upgrade":
      upgradeCaravan(run, cfg, action, report);
      break;
    case "travel":
      travel(run, cfg, report);
      break;
    default:
      throw conflict("unknown action type");
  }
  run.score = run.gold;
  report.gold_delta = run.gold - startGold;
  report.score_delta = report.gold_delta;
  return report;
}
