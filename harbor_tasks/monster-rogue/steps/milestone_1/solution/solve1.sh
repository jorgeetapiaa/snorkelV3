#!/usr/bin/env bash
set -euo pipefail

APP_DIR="${APP_DIR:-/app}"
mkdir -p "$APP_DIR"

# The gauntlet difficulty (party size, enemy count, levels) is driven entirely
# by the seeded run's server-side config: the solver reads level and seed from
# /state and rebuilds that exact run locally via buildRun(level, seed). The same
# deterministic search policy clears every level, so each milestone's oracle is
# intentionally the same logic and differs only in the solver entrypoint it
# writes (solver.mjs here, solver2.mjs and solver3.mjs in later milestones).
cat > "$APP_DIR/solver.mjs" <<'JS'
import { buildRun } from "/app/src/game/index.mjs";
import { resolveTurn } from "/app/src/game/battle.mjs";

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

function newRun(level, seed) {
  const { cfg, team, enemies } = buildRun(level, seed);
  return {
    seed, cfg, team, enemies, active: 0, wave: 0, turn: 0,
    enemy: enemies[0], score: 0, defeated_count: 0, status: "active", end_reason: null, pending: null,
  };
}

function cloneRun(run) {
  const c = {
    seed: run.seed, cfg: run.cfg,
    team: run.team.map((m) => ({ ...m, types: [...m.types], stats: { ...m.stats }, moves: m.moves.map((s) => ({ ...s })) })),
    enemies: run.enemies.map((m) => ({ ...m, types: [...m.types], stats: { ...m.stats }, moves: m.moves.map((s) => ({ ...s })) })),
    active: run.active, wave: run.wave, turn: run.turn, enemy: null,
    score: run.score, defeated_count: run.defeated_count, status: run.status,
    end_reason: run.end_reason, pending: run.pending,
  };
  c.enemy = c.wave < c.enemies.length ? c.enemies[c.wave] : null;
  return c;
}

function legalActions(run) {
  const actions = [];
  if (run.pending === "switch") {
    run.team.forEach((m, i) => { if (!m.fainted && m.hp > 0) actions.push({ type: "switch", index: i }); });
    return actions;
  }
  run.team[run.active].moves.forEach((s, i) => { if (s.pp > 0) actions.push({ type: "move", index: i }); });
  run.team.forEach((m, i) => { if (i !== run.active && !m.fainted && m.hp > 0) actions.push({ type: "switch", index: i }); });
  return actions;
}

function evalPosition(run) {
  if (run.status === "complete") return run.score;
  let teamHp = 0;
  let survivors = 0;
  for (const mon of run.team) {
    if (!mon.fainted && mon.hp > 0) { survivors += 1; teamHp += mon.hp / mon.max_hp; }
  }
  const enemyHp = run.enemy ? run.enemy.hp / run.enemy.max_hp : 0;
  return run.score + teamHp * 120 + survivors * 60 - enemyHp * 90;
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
  while (run.status !== "complete" && guard < 2000) {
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
  while (mirror.status !== "complete" && guard < 4000) {
    guard += 1;
    const action = chooseAction(mirror);
    resolveTurn(mirror, mirror.cfg, action);
    await request("POST", "/action", action);
  }
  const final = await request("GET", "/state");
  console.log(
    `solver level=${final.level} seed=${final.seed} score=${final.score} ` +
    `wave=${final.wave}/${final.waves_total} status=${final.status} end_reason=${final.end_reason}`,
  );
}

solve().catch((error) => { console.error(error); process.exit(1); });
JS

chmod +x "$APP_DIR/solver.mjs" 2>/dev/null || true
