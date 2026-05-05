#!/usr/bin/env bash
set -euo pipefail

APP_DIR="${APP_DIR:-/app}"
mkdir -p "$APP_DIR"

cat > "$APP_DIR/solver2.mjs" <<'JS'
import { BattleshipScoreGame } from "/app/src/game/index.mjs";
import { shipCells } from "/app/src/game/world/ships.mjs";

const baseUrl = process.argv[2] || process.env.TASK_BASE_URL;
if (!baseUrl) throw new Error("Usage: node /app/solver2.mjs <base_url>");
const RESTARTS = 20;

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

const ORIENTATIONS = ["horizontal", "vertical"];

function simulatePlan(seed, level, plan) {
  return new BattleshipScoreGame(seed, level, () => ({})).submitPlan(plan);
}
function planScore(seed, level, plan) {
  try { return simulatePlan(seed, level, plan).score; } catch (e) { return -Infinity; }
}

function feasibleAnchors(state, length) {
  const out = [];
  for (let r = 0; r < state.board.height; r += 1) {
    for (let c = 0; c < state.board.width; c += 1) {
      for (const orientation of ORIENTATIONS) {
        const cells = shipCells({ row: r, col: c, length, orientation });
        const last = cells[cells.length - 1];
        if (last[0] >= state.board.height || last[1] >= state.board.width) continue;
        out.push({ row: r, col: c, orientation, cells });
      }
    }
  }
  return out;
}

function mulberry(seed) {
  let s = seed >>> 0;
  return () => { s = (s + 0x6d2b79f5) >>> 0; let t = s; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
}

function biasedAnchorPick(candidates, rng, biasTowardCool) {
  const n = candidates.length;
  if (n === 0) return null;
  if (biasTowardCool) {
    const window = Math.max(1, Math.floor(n * 0.5));
    return candidates[(rng() * window) | 0];
  }
  return candidates[(rng() * n) | 0];
}

function randomPlan(state, anchorsByLength, rng, biasTowardCool) {
  const placements = [];
  const used = new Set();
  for (const ship of state.fleet) {
    const candidates = anchorsByLength.get(ship.length);
    let chosen = null;
    for (let attempt = 0; attempt < 120; attempt += 1) {
      const cand = biasedAnchorPick(candidates, rng, biasTowardCool);
      if (!cand) break;
      let ok = true;
      for (const [r, c] of cand.cells) if (used.has(`${r},${c}`)) { ok = false; break; }
      if (!ok) continue;
      chosen = cand; break;
    }
    if (!chosen) return null;
    for (const [r, c] of chosen.cells) used.add(`${r},${c}`);
    placements.push({ ship_id: ship.ship_id, length: ship.length, row: chosen.row, col: chosen.col, orientation: chosen.orientation, cells: chosen.cells.map((c) => [...c]) });
  }
  return { placements };
}

function* localMoves(plan, anchorsByLength) {
  for (let i = 0; i < plan.placements.length; i += 1) {
    const others = plan.placements.filter((_, idx) => idx !== i);
    const usedByOthers = new Set();
    for (const p of others) for (const [r, c] of p.cells) usedByOthers.add(`${r},${c}`);
    const ship = plan.placements[i];
    const candidates = anchorsByLength.get(ship.length);
    for (const cand of candidates) {
      let ok = true;
      for (const [r, c] of cand.cells) if (usedByOthers.has(`${r},${c}`)) { ok = false; break; }
      if (!ok) continue;
      const replacement = { ship_id: ship.ship_id, length: ship.length, row: cand.row, col: cand.col, orientation: cand.orientation, cells: cand.cells.map((c) => [...c]) };
      yield { placements: [...others, replacement] };
    }
  }
}

function climb(seed, level, startPlan, anchorsByLength) {
  let plan = startPlan;
  let bestScore = planScore(seed, level, plan);
  let improved = true;
  let iter = 0;
  while (improved && iter < 16) {
    improved = false;
    iter += 1;
    for (const trial of localMoves(plan, anchorsByLength)) {
      const s = planScore(seed, level, trial);
      if (s > bestScore) { bestScore = s; plan = trial; improved = true; }
    }
  }
  return { plan, score: bestScore };
}

async function solve() {
  const state = await request("GET", "/state");
  const seed = state.seed;
  const level = state.level;
  const anchorsByLength = new Map();
  for (const ship of state.fleet) {
    if (!anchorsByLength.has(ship.length)) {
      const anchors = feasibleAnchors(state, ship.length);
      anchors.forEach((a) => {
        a.weight = a.cells.reduce((acc, [r, c]) => acc + state.shot_plan.heatmap[r][c], 0);
      });
      anchors.sort((a, b) => a.weight - b.weight);
      anchorsByLength.set(ship.length, anchors);
    }
  }

  const rng = mulberry(seed * 6151 + level * 47 + 23);
  let bestPlan = null;
  let bestScore = -Infinity;

  const greedy = randomPlan(state, anchorsByLength, () => 0.02, true);
  if (greedy) {
    const c = climb(seed, level, greedy, anchorsByLength);
    if (c.score > bestScore) { bestScore = c.score; bestPlan = c.plan; }
  }
  for (let r = 0; r < RESTARTS; r += 1) {
    const bias = r < RESTARTS / 2;
    const start = randomPlan(state, anchorsByLength, rng, bias);
    if (!start) continue;
    const c = climb(seed, level, start, anchorsByLength);
    if (c.score > bestScore) { bestScore = c.score; bestPlan = c.plan; }
  }

  const wirePlan = { placements: bestPlan.placements.map(({ ship_id, row, col, orientation }) => ({ ship_id, row, col, orientation })) };
  console.log(`solver2.mjs: seed=${seed} level=${level} predicted_score=${bestScore} placements=${bestPlan.placements.length}`);
  const result = await request("POST", "/plan", wirePlan);
  console.log(`Battleship Score level ${level} final score=${result.score} alive=${result.ledger.alive} sinks=${result.ledger.sinks} hits=${result.ledger.hits}`);
}

solve().catch((error) => { console.error(error); process.exit(1); });
JS

chmod +x "$APP_DIR/solver2.mjs" 2>/dev/null || true
