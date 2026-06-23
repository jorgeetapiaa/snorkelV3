#!/usr/bin/env bash
set -euo pipefail

APP_DIR="${APP_DIR:-/app}"
mkdir -p "$APP_DIR"

cat > "$APP_DIR/solver3.mjs" <<'JS'
import { buildRun } from "/app/src/game/index.mjs";
import { resolveTurn } from "/app/src/game/combat.mjs";

const baseUrl = process.argv[2] || process.env.TASK_BASE_URL;
if (!baseUrl) throw new Error("Usage: node /app/solver3.mjs <base_url>");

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

function newRun(level, seed) {
  const { cfg, squadron, opponents } = buildRun(level, seed);
  return {
    seed, cfg, squadron, opponents, active: 0, wave: 0, turn: 0,
    opponent: opponents[0], gage: null, score: 0, defeated_count: 0,
    status: "active", end_reason: null, pending: null,
  };
}

const cloneShip = (s) => ({ ...s, stats: { ...s.stats }, batteries: s.batteries.map((b) => ({ ...b })) });

function cloneRun(run) {
  const c = {
    seed: run.seed, cfg: run.cfg,
    squadron: run.squadron.map(cloneShip),
    opponents: run.opponents.map(cloneShip),
    active: run.active, wave: run.wave, turn: run.turn, opponent: null,
    gage: run.gage, score: run.score, defeated_count: run.defeated_count,
    status: run.status, end_reason: run.end_reason, pending: run.pending,
  };
  c.opponent = c.wave < c.opponents.length ? c.opponents[c.wave] : null;
  return c;
}

function legalActions(run) {
  const actions = [];
  if (run.pending === "switch") {
    run.squadron.forEach((s, i) => { if (!s.sunk && s.hull > 0) actions.push({ type: "switch", index: i }); });
    return actions;
  }
  run.squadron[run.active].batteries.forEach((b, i) => actions.push({ type: "fire", index: i }));
  actions.push({ type: "brace", index: 0 });
  actions.push({ type: "maneuver", index: 0 });
  run.squadron.forEach((s, i) => { if (i !== run.active && !s.sunk && s.hull > 0) actions.push({ type: "switch", index: i }); });
  return actions;
}

// Heuristic: banked score, plus surviving hull and ship count, minus the enemy's
// remaining hull, plus a bonus for holding the weather gage (its defensive edge
// preserves hull over the duel).
function evalPosition(run) {
  if (run.status === "complete") return run.score;
  let teamHull = 0;
  let survivors = 0;
  for (const s of run.squadron) {
    if (!s.sunk && s.hull > 0) { survivors += 1; teamHull += s.hull / s.max_hull; }
  }
  const oppHull = run.opponent ? run.opponent.hull / run.opponent.max_hull : 0;
  const gageBonus = run.gage === "player" ? 45 : 0;
  return run.score + teamHull * 120 + survivors * 60 - oppHull * 90 + gageBonus;
}

function positionalChoice(run) {
  let best = null;
  let bestVal = -Infinity;
  for (const action of legalActions(run)) {
    const sim = cloneRun(run);
    resolveTurn(sim, sim.cfg, action);
    const val = evalPosition(sim);
    if (val > bestVal) { bestVal = val; best = action; }
  }
  return best;
}

function rollout(run) {
  let guard = 0;
  while (run.status !== "complete" && guard < 4000) {
    guard += 1;
    resolveTurn(run, run.cfg, positionalChoice(run));
  }
  return run.score;
}

// Pick the action whose resulting line, continued by the positional rollout,
// reaches the best final score. Deterministic, so the local mirror stays in
// lockstep with the server.
function chooseAction(run) {
  let best = null;
  let bestScore = -Infinity;
  for (const action of legalActions(run)) {
    const sim = cloneRun(run);
    resolveTurn(sim, sim.cfg, action);
    const score = rollout(sim);
    if (score > bestScore) { bestScore = score; best = action; }
  }
  return best;
}

async function solve() {
  const state = await request("GET", "/state");
  const mirror = newRun(state.level, state.seed);
  let guard = 0;
  while (mirror.status !== "complete" && guard < 6000) {
    guard += 1;
    const action = chooseAction(mirror);
    resolveTurn(mirror, mirror.cfg, action);
    await request("POST", "/action", action);
  }
  const final = await request("GET", "/state");
  console.log(
    `solver level=${final.level} seed=${final.seed} score=${final.score} ` +
    `duel=${final.duel}/${final.duels_total} status=${final.status} end_reason=${final.end_reason}`,
  );
}

solve().catch((error) => { console.error(error); process.exit(1); });
JS

chmod +x "$APP_DIR/solver3.mjs" 2>/dev/null || true
