#!/usr/bin/env bash
set -euo pipefail

APP_DIR="${APP_DIR:-/app}"
mkdir -p "$APP_DIR"

write_solver() {
  local target="$1"
  cat > "$target" <<'JS'
import { buildRun, resolveTurn } from "/app/src/game/index.mjs";
import { cultureValue } from "/app/src/game/data/roles.mjs";
import { LINEAGES, LINEAGE_TIER, GENES, canSplice } from "/app/src/game/data/genes.mjs";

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
  { d: 0.5, c: 0.3, u: 0.2 },
  { d: 0.65, c: 0.2, u: 0.15 },
  { d: 0.4, c: 0.4, u: 0.2 },
  { d: 0.45, c: 0.25, u: 0.3 },
];

function planCulture(nutrients, ratio) {
  const actions = [];
  const budget = nutrients;
  const curators = Math.floor(Math.floor(budget * ratio.u) / 3);
  let rem = budget - curators * 3;
  const defenderShare = ratio.d / (ratio.d + ratio.c || 1);
  const defenders = Math.floor(rem * defenderShare);
  const collectors = rem - defenders;
  if (curators > 0) actions.push({ role: "curator", count: curators });
  if (defenders > 0) actions.push({ role: "defender", count: defenders });
  if (collectors > 0) actions.push({ role: "collector", count: collectors });
  return actions;
}

function planSplices(genes, rp, spec) {
  const t = { ...genes };
  let m = rp;
  const out = [];
  const others = LINEAGES.filter((b) => b !== spec);
  const desired = [
    LINEAGE_TIER[spec][1],
    LINEAGE_TIER[spec][2],
    LINEAGE_TIER[spec][3],
    ...others.map((b) => LINEAGE_TIER[b][1]),
  ];
  for (let guard = 0; guard < 500; guard += 1) {
    const cands = desired.filter((id) => {
      const lv = t[id] || 0;
      const cap = GENES[id].lineage === spec ? 20 : 3;
      if (lv >= cap) return false;
      if (!canSplice(t, id).ok) return false;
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
      const sa = GENES[id].lineage === spec;
      const sb = GENES[pick].lineage === spec;
      if (sa !== sb) {
        if (sa) pick = id;
        continue;
      }
      if (GENES[id].tier < GENES[pick].tier) pick = id;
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
    generations: cfg.generations,
    roster,
    generation: 0,
    culture: { roles: { ...cfg.start }, genes: {} },
    viability_hp: cfg.viability_max,
    viability_max: cfg.viability_max,
    research_points: cfg.start_rp,
    nutrients: cfg.start_nutrients,
    generations_cleared: 0,
    generation_points_total: 0,
    status: "active",
    end_reason: null,
    score: cultureValue(cfg.start),
    last_trial: null,
  };
}

function simulatePolicy(cfg, seed, roster, spec, ratio) {
  const run = freshRun(cfg, seed, roster);
  let guard = 0;
  while (run.status === "active" && guard < 400) {
    guard += 1;
    for (const a of planCulture(run.nutrients, ratio)) resolveTurn(run, cfg, { type: "culture", ...a });
    for (const gene of planSplices(run.culture.genes, run.research_points, spec)) {
      resolveTurn(run, cfg, { type: "splice", gene, levels: 1 });
    }
    resolveTurn(run, cfg, { type: "advance" });
  }
  return { survived: run.end_reason === "lineage_triumphant", score: run.score };
}

function chooseBest(cfg, seed, roster) {
  let best = null;
  for (const spec of LINEAGES) {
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
    for (const a of planCulture(state.nutrients, plan.ratio)) {
      state = await request("POST", "/action", { type: "culture", ...a });
    }
    for (const gene of planSplices(state.culture.genes, state.research_points, plan.spec)) {
      state = await request("POST", "/action", { type: "splice", gene, levels: 1 });
    }
    state = await request("POST", "/action", { type: "advance" });
  }
  const final = await request("GET", "/state");
  console.log(
    `solver level=${final.level} seed=${final.seed} score=${final.score} ` +
      `spec=${plan.spec} generations_cleared=${final.generations_cleared}/${final.generations_total} ` +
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
