#!/usr/bin/env bash
set -euo pipefail

APP_DIR="${APP_DIR:-/app}"
mkdir -p "$APP_DIR"

write_solver() {
  local target="$1"
  cat > "$target" <<'JS'
import { buildRun, resolveTurn } from "/app/src/game/index.mjs";
import { swarmValue } from "/app/src/game/data/castes.mjs";
import { BRANCHES, BRANCH_TIER, TRAITS, canRaise } from "/app/src/game/data/traits.mjs";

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
  { s: 0.5, w: 0.3, q: 0.2 },
  { s: 0.65, w: 0.2, q: 0.15 },
  { s: 0.4, w: 0.4, q: 0.2 },
  { s: 0.45, w: 0.25, q: 0.3 },
];

// Order the larvae budget into caste purchases by the policy ratio. Queens cost
// three larvae each; workers and soldiers cost one.
function planAssign(larvae, ratio) {
  const actions = [];
  const budget = larvae;
  const queens = Math.floor(Math.floor(budget * ratio.q) / 3);
  let rem = budget - queens * 3;
  const soldierShare = ratio.s / (ratio.s + ratio.w || 1);
  const soldiers = Math.floor(rem * soldierShare);
  const workers = rem - soldiers;
  if (queens > 0) actions.push({ caste: "queen", count: queens });
  if (soldiers > 0) actions.push({ caste: "soldier", count: soldiers });
  if (workers > 0) actions.push({ caste: "worker", count: workers });
  return actions;
}

// Pour mutation points into the chosen specialization branch, unlocking its tiers
// cheapest-first and dipping tier one of the other branches, respecting the
// prerequisite chain and the specialization lock-out. Returns one trait id per
// level to buy, in order.
function planMutations(traits, mp, spec) {
  const t = { ...traits };
  let m = mp;
  const out = [];
  const others = BRANCHES.filter((b) => b !== spec);
  const desired = [
    BRANCH_TIER[spec][1],
    BRANCH_TIER[spec][2],
    BRANCH_TIER[spec][3],
    ...others.map((b) => BRANCH_TIER[b][1]),
  ];
  for (let guard = 0; guard < 500; guard += 1) {
    const cands = desired.filter((id) => {
      const lv = t[id] || 0;
      const cap = TRAITS[id].branch === spec ? 20 : 3;
      if (lv >= cap) return false;
      if (!canRaise(t, id).ok) return false;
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
      const sa = TRAITS[id].branch === spec;
      const sb = TRAITS[pick].branch === spec;
      if (sa !== sb) {
        if (sa) pick = id;
        continue;
      }
      if (TRAITS[id].tier < TRAITS[pick].tier) pick = id;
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
    waves: cfg.waves,
    roster,
    wave: 0,
    swarm: { castes: { ...cfg.start }, traits: {} },
    mutation_points: cfg.start_mp,
    larvae: cfg.start_larvae,
    waves_cleared: 0,
    wave_points_total: 0,
    status: "active",
    end_reason: null,
    score: swarmValue(cfg.start),
    last_wave: null,
  };
}

// Simulate a whole campaign under one policy locally, since combat is a pure
// function of the seed and the actions taken.
function simulatePolicy(cfg, seed, roster, spec, ratio) {
  const run = freshRun(cfg, seed, roster);
  let guard = 0;
  while (run.status === "active" && guard < 400) {
    guard += 1;
    for (const a of planAssign(run.larvae, ratio)) resolveTurn(run, cfg, { type: "assign", ...a });
    for (const trait of planMutations(run.swarm.traits, run.mutation_points, spec)) {
      resolveTurn(run, cfg, { type: "mutate", trait, levels: 1 });
    }
    resolveTurn(run, cfg, { type: "advance" });
  }
  return { survived: run.end_reason === "swarm_triumphant", score: run.score };
}

function choosebest(cfg, seed, roster) {
  let best = null;
  for (const spec of BRANCHES) {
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
  const plan = choosebest(cfg, state.seed, roster);
  while (state.status === "active") {
    for (const a of planAssign(state.larvae, plan.ratio)) {
      state = await request("POST", "/action", { type: "assign", ...a });
    }
    for (const trait of planMutations(state.swarm.traits, state.mutation_points, plan.spec)) {
      state = await request("POST", "/action", { type: "mutate", trait, levels: 1 });
    }
    state = await request("POST", "/action", { type: "advance" });
  }
  const final = await request("GET", "/state");
  console.log(
    `solver level=${final.level} seed=${final.seed} score=${final.score} ` +
      `spec=${plan.spec} waves_cleared=${final.waves_cleared}/${final.waves_total} ` +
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
