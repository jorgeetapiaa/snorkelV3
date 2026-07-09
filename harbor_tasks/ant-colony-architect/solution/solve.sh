#!/usr/bin/env bash
set -euo pipefail

APP_DIR="${APP_DIR:-/app}"
mkdir -p "$APP_DIR"

write_solver() {
  local target="$1"
  cat > "$target" <<'JS'
import { buildRun, resolveTurn } from "/app/src/game/index.mjs";
import { colonyValue } from "/app/src/game/data/castes.mjs";
import { GALLERIES, GALLERY_DEPTH, CHAMBERS, canDig } from "/app/src/game/data/chambers.mjs";

const baseUrl = process.argv[2];
if (!baseUrl) throw new Error("Usage: node <solver> <base_url>");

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

const RATIOS = [
  { s: 0.5, w: 0.3, m: 0.2 },
  { s: 0.65, w: 0.2, m: 0.15 },
  { s: 0.4, w: 0.4, m: 0.2 },
  { s: 0.45, w: 0.25, m: 0.3 },
];

// Order the food budget into caste purchases by the policy ratio. Majors cost
// three food each; soldiers and foragers cost one.
function planBrood(food, ratio) {
  const actions = [];
  const budget = food;
  const majors = Math.floor(Math.floor(budget * ratio.m) / 3);
  let rem = budget - majors * 3;
  const soldierShare = ratio.s / (ratio.s + ratio.w || 1);
  const soldiers = Math.floor(rem * soldierShare);
  const foragers = rem - soldiers;
  if (majors > 0) actions.push({ caste: "major", count: majors });
  if (soldiers > 0) actions.push({ caste: "soldier", count: soldiers });
  if (foragers > 0) actions.push({ caste: "forager", count: foragers });
  return actions;
}

// Pour forage into the chosen specialization gallery, unlocking its depths
// cheapest-first and dipping depth one of the other galleries, respecting the
// prerequisite chain and the specialization lock-out. Returns one chamber id per
// level to dig, in order.
function planDig(chambers, forage, spec) {
  const t = { ...chambers };
  let m = forage;
  const out = [];
  const others = GALLERIES.filter((b) => b !== spec);
  const desired = [
    GALLERY_DEPTH[spec][1],
    GALLERY_DEPTH[spec][2],
    GALLERY_DEPTH[spec][3],
    ...others.map((b) => GALLERY_DEPTH[b][1]),
  ];
  for (let guard = 0; guard < 500; guard += 1) {
    const cands = desired.filter((id) => {
      const lv = t[id] || 0;
      const cap = CHAMBERS[id].gallery === spec ? 20 : 3;
      if (lv >= cap) return false;
      if (!canDig(t, id).ok) return false;
      return lv + 1 <= m;
    });
    if (!cands.length) break;
    let pick = cands[0];
    for (const id of cands) {
      const c = (t[id] || 0) + 1;
      const bc = (t[pick] || 0) + 1;
      if (c < bc) {
        pick = id;
        continue;
      }
      if (c > bc) continue;
      const sa = CHAMBERS[id].gallery === spec;
      const sb = CHAMBERS[pick].gallery === spec;
      if (sa !== sb) {
        if (sa) pick = id;
        continue;
      }
      if (CHAMBERS[id].depth < CHAMBERS[pick].depth) pick = id;
    }
    t[pick] = (t[pick] || 0) + 1;
    m -= t[pick];
    out.push(pick);
  }
  return out;
}

function freshRun(cfg, seed, roster) {
  return {
    seed,
    cfg,
    raids: cfg.raids,
    roster,
    raid: 0,
    colony: { castes: { ...cfg.start }, chambers: {} },
    queen_hp: cfg.queen_max,
    queen_max: cfg.queen_max,
    forage: cfg.start_forage,
    food: cfg.start_food,
    raids_cleared: 0,
    raid_points_total: 0,
    status: "active",
    end_reason: null,
    score: colonyValue(cfg.start),
    last_raid: null,
  };
}

// Simulate a whole run under one policy locally, since combat is a pure function of
// the seed and the actions taken.
function simulatePolicy(cfg, seed, roster, spec, ratio) {
  const run = freshRun(cfg, seed, roster);
  let guard = 0;
  while (run.status === "active" && guard < 400) {
    guard += 1;
    for (const a of planBrood(run.food, ratio)) resolveTurn(run, cfg, { type: "brood", ...a });
    for (const chamber of planDig(run.colony.chambers, run.forage, spec)) {
      resolveTurn(run, cfg, { type: "dig", chamber, levels: 1 });
    }
    resolveTurn(run, cfg, { type: "advance" });
  }
  return { survived: run.end_reason === "colony_triumphant", score: run.score };
}

function chooseBest(cfg, seed, roster) {
  let best = null;
  for (const spec of GALLERIES) {
    for (const ratio of RATIOS) {
      const r = simulatePolicy(cfg, seed, roster, spec, ratio);
      const better =
        !best ||
        (r.survived && !best.result.survived) ||
        (r.survived === best.result.survived && r.score > best.result.score);
      if (better) best = { spec, ratio, result: r };
    }
  }
  return best;
}

async function solve() {
  let state = await request("GET", "/state");
  const { cfg, roster } = buildRun(state.level, state.seed);
  const plan = chooseBest(cfg, state.seed, roster);
  while (state.status === "active") {
    for (const a of planBrood(state.food, plan.ratio)) {
      state = await request("POST", "/action", { type: "brood", ...a });
    }
    for (const chamber of planDig(state.colony.chambers, state.forage, plan.spec)) {
      state = await request("POST", "/action", { type: "dig", chamber, levels: 1 });
    }
    state = await request("POST", "/action", { type: "advance" });
  }
  const final = await request("GET", "/state");
  console.log(
    `solver level=${final.level} seed=${final.seed} score=${final.score} ` +
      `spec=${plan.spec} raids_cleared=${final.raids_cleared}/${final.raids_total} ` +
      `status=${final.status} end_reason=${final.end_reason}`,
  );
}

solve().catch((error) => {
  console.error(error);
  process.exit(1);
});
JS
  chmod +x "$target" 2>/dev/null || true
}

write_solver "$APP_DIR/solver.mjs"
write_solver "$APP_DIR/solver2.mjs"
