#!/usr/bin/env bash
set -euo pipefail

APP_DIR="${APP_DIR:-/app}"
mkdir -p "$APP_DIR"

cat > "$APP_DIR/solver2.mjs" <<'JS'
import { buildRun } from "/app/src/game/index.mjs";
import { resolveTurn } from "/app/src/game/trade.mjs";
import { GOODS, GOOD_IDS } from "/app/src/game/data/goods.mjs";
import { guardMitigation } from "/app/src/game/data/events.mjs";
import { guardHireCost, wagonCost } from "/app/src/game/pricing.mjs";

const baseUrl = process.argv[2];
if (!baseUrl) throw new Error("Usage: node /app/solver2.mjs <base_url>");

async function request(method, path, body) {
  const options = { method, headers: {} };
  if (body !== undefined) {
    options.headers["content-type"] = "application/json";
    options.body = JSON.stringify(body);
  }
  const response = await fetch(`${baseUrl}${path}`, options);
  const text = await response.text();
  if (!response.ok) throw new Error(`${method} ${path} ${response.status}: ${text}`);
  return JSON.parse(text);
}

// Rebuild the run locally from the seed so the planner can see every town's
// prices and every journey's hazard in advance and plan the whole circuit.
function newRun(level, seed) {
  const { cfg, legs, itinerary, markets, events } = buildRun(level, seed);
  const cargo = {};
  for (const good of GOOD_IDS) cargo[good] = 0;
  return {
    seed, cfg, legs, itinerary, markets, events,
    leg: 0, gold: cfg.start_gold, capacity: cfg.start_capacity,
    guards: cfg.start_guards, wagons: 0, cargo, cargo_weight: 0,
    status: "active", end_reason: null, score: cfg.start_gold,
    legs_traveled: 0, tolls_paid: 0, raided_units: 0, spoiled_units: 0,
  };
}

function raidFrac(cfg, ev, guards) {
  if (!ev || ev.kind !== "raid") return 0;
  return cfg.event_knobs.raid_base * (0.5 + ev.magnitude) * (1 - guardMitigation(guards));
}
function tollPerWeight(cfg, ev) {
  if (!ev || ev.kind !== "toll") return 0;
  return cfg.event_knobs.toll_rate * (0.5 + ev.magnitude);
}
function retention(run, cfg, good, L, l, guards) {
  let r = 1;
  const spoil = GOODS[good].spoil;
  for (let j = L; j < l; j += 1) {
    r *= 1 - raidFrac(cfg, run.events[j], guards);
    r *= 1 - spoil;
  }
  return r;
}
function tollPerUnit(run, cfg, good, L, l) {
  let t = 0;
  for (let j = L; j < l; j += 1) t += tollPerWeight(cfg, run.events[j]);
  return t * GOODS[good].weight;
}
function bestSale(run, cfg, good, L, guards) {
  let best = { proceeds: -Infinity, leg: -1 };
  for (let l = L; l < run.legs; l += 1) {
    const proceeds = run.markets[l][good].sell * retention(run, cfg, good, L, l, guards) - tollPerUnit(run, cfg, good, L, l);
    if (proceeds > best.proceeds) best = { proceeds, leg: l };
  }
  return best;
}

// Decide the single next action: liquidate goods that peak now, otherwise buy the
// best forward lane, add a wagon when capacity blocks a profitable buy, hire a
// guard before a costly raid, and travel when nothing else pays.
function nextAction(run, cfg) {
  const L = run.leg;
  for (const good of GOOD_IDS) {
    if (run.cargo[good] > 0 && bestSale(run, cfg, good, L, run.guards).leg === L) {
      return { type: "sell", good, qty: run.cargo[good] };
    }
  }
  const freeCap = run.capacity - run.cargo_weight;
  let bestBuy = null;
  for (const good of GOOD_IDS) {
    const buy = run.markets[L][good].buy;
    if (buy > run.gold) continue;
    const weight = GOODS[good].weight;
    let bestNet = -Infinity;
    for (let l = L + 1; l < run.legs; l += 1) {
      const net = run.markets[l][good].sell * retention(run, cfg, good, L, l, run.guards) - buy - tollPerUnit(run, cfg, good, L, l);
      if (net > bestNet) bestNet = net;
    }
    if (bestNet <= 0) continue;
    const perWeight = bestNet / weight;
    if (!bestBuy || perWeight > bestBuy.perWeight) bestBuy = { good, weight, buy, perWeight };
  }
  if (bestBuy) {
    const qty = Math.min(Math.floor(run.gold / bestBuy.buy), Math.floor(freeCap / bestBuy.weight));
    if (qty > 0) return { type: "buy", good: bestBuy.good, qty };
    if (
      Math.floor(freeCap / bestBuy.weight) <= 0 &&
      run.gold >= wagonCost(cfg, run.wagons) &&
      run.legs - 1 - L >= 2 &&
      bestBuy.perWeight * cfg.wagon_capacity > wagonCost(cfg, run.wagons)
    ) {
      return { type: "upgrade", kind: "wagon" };
    }
  }
  const ev = run.events[L];
  if (ev && ev.kind === "raid") {
    let cargoVal = 0;
    for (const good of GOOD_IDS) cargoVal += run.cargo[good] * run.markets[L][good].sell;
    const saved = cargoVal * (raidFrac(cfg, ev, run.guards) - raidFrac(cfg, ev, run.guards + 1));
    if (saved > guardHireCost(cfg, run.guards) && run.gold >= guardHireCost(cfg, run.guards)) {
      return { type: "upgrade", kind: "guard" };
    }
  }
  return { type: "travel" };
}

async function solve() {
  const state = await request("GET", "/state");
  const mirror = newRun(state.level, state.seed);
  let guard = 0;
  while (mirror.status !== "complete" && guard < 20000) {
    guard += 1;
    const action = nextAction(mirror, mirror.cfg);
    resolveTurn(mirror, mirror.cfg, action);
    await request("POST", "/action", action);
  }
  const final = await request("GET", "/state");
  console.log(
    `solver level=${final.level} seed=${final.seed} score=${final.score} ` +
    `leg=${final.leg}/${final.legs_total} gold=${final.gold} status=${final.status} end_reason=${final.end_reason}`,
  );
}

solve().catch((error) => { console.error(error); process.exit(1); });
JS

chmod +x "$APP_DIR/solver2.mjs" 2>/dev/null || true
