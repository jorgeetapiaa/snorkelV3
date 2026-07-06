#!/usr/bin/env bash
set -euo pipefail

APP_DIR="${APP_DIR:-/app}"
mkdir -p "$APP_DIR"

cat > "$APP_DIR/solver.mjs" <<'JS'
import { buildRun } from "/app/src/game/index.mjs";
import { resolveTurn } from "/app/src/game/combat.mjs";

const baseUrl = process.argv[2] || process.env.TASK_BASE_URL;
if (!baseUrl) throw new Error("Usage: node /app/solver.mjs <base_url>");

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

// Rebuild the run locally from the seed. The simulator is deterministic and
// position-keyed, so the mirror stays in lockstep with the server as long as the
// same actions are sent, which lets the planner search action lines from full
// information without RNG drift.
function newRun(level, seed) {
  const { cfg, dojo, opponents } = buildRun(level, seed);
  return {
    seed, cfg, dojo, opponents, active: 0, wave: 0, turn: 0,
    opponent: opponents[0], score: 0, defeated_count: 0, status: "active", end_reason: null, pending: null,
  };
}

const cloneDuelist = (d) => ({ ...d, stats: { ...d.stats }, forms: d.forms.map((f) => ({ ...f })) });

function cloneRun(run) {
  const c = {
    seed: run.seed, cfg: run.cfg,
    dojo: run.dojo.map(cloneDuelist),
    opponents: run.opponents.map(cloneDuelist),
    active: run.active, wave: run.wave, turn: run.turn, opponent: null,
    score: run.score, defeated_count: run.defeated_count, status: run.status,
    end_reason: run.end_reason, pending: run.pending,
  };
  c.opponent = c.wave < c.opponents.length ? c.opponents[c.wave] : null;
  return c;
}

// Every legal decision from the current state: each form as a strike, a guard in
// each of the three stances, breathe, and a switch to each conscious dojo member.
function legalActions(run) {
  const actions = [];
  if (run.pending === "switch") {
    run.dojo.forEach((d, i) => { if (!d.ko && d.hp > 0) actions.push({ type: "switch", index: i }); });
    return actions;
  }
  run.dojo[run.active].forms.forEach((f, i) => actions.push({ type: "strike", index: i }));
  for (let s = 0; s < 3; s += 1) actions.push({ type: "guard", index: s });
  actions.push({ type: "breathe", index: 0 });
  run.dojo.forEach((d, i) => { if (i !== run.active && !d.ko && d.hp > 0) actions.push({ type: "switch", index: i }); });
  return actions;
}

// Heuristic value of a position: banked score, then surviving dojo health, head
// count, and remaining ki, minus the current opponent's remaining health.
function evalPosition(run) {
  if (run.status === "complete") return run.score;
  let teamHp = 0;
  let survivors = 0;
  let teamKi = 0;
  for (const d of run.dojo) {
    if (!d.ko && d.hp > 0) { survivors += 1; teamHp += d.hp / d.max_hp; teamKi += d.ki / d.max_ki; }
  }
  const oppHp = run.opponent ? run.opponent.hp / run.opponent.max_hp : 0;
  return run.score + teamHp * 120 + survivors * 60 + teamKi * 15 - oppHp * 90;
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

# solver2.mjs reuses the same level-agnostic planner; it reads /state to discover
# its level and seed, so only the usage string differs between the two files.
sed 's#/app/solver\.mjs#/app/solver2.mjs#' "$APP_DIR/solver.mjs" > "$APP_DIR/solver2.mjs"

chmod +x "$APP_DIR/solver.mjs" "$APP_DIR/solver2.mjs" 2>/dev/null || true
