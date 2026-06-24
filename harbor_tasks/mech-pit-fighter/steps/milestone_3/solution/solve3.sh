#!/usr/bin/env bash
set -euo pipefail

APP_DIR="${APP_DIR:-/app}"
mkdir -p "$APP_DIR"

cat > "$APP_DIR/solver3.mjs" <<'JS'
import { buildRun } from "/app/src/game/index.mjs";
import { resolveTurn, estimateDamage } from "/app/src/game/combat.mjs";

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
  const { cfg, lance, opponents } = buildRun(level, seed);
  return {
    seed, cfg, lance, opponents, active: 0, wave: 0, turn: 0,
    opponent: opponents[0], score: 0, defeated_count: 0,
    status: "active", end_reason: null, pending: null,
  };
}

const cloneMech = (m) => ({ ...m, stats: { ...m.stats }, weapons: m.weapons.map((w) => ({ ...w })) });

function cloneRun(run) {
  const c = {
    seed: run.seed, cfg: run.cfg,
    lance: run.lance.map(cloneMech),
    opponents: run.opponents.map(cloneMech),
    active: run.active, wave: run.wave, turn: run.turn, opponent: null,
    score: run.score, defeated_count: run.defeated_count,
    status: run.status, end_reason: run.end_reason, pending: run.pending,
  };
  c.opponent = c.wave < c.opponents.length ? c.opponents[c.wave] : null;
  return c;
}

function bestWeapon(me, foe) {
  let bi = 0;
  let bd = -1;
  me.weapons.forEach((w, i) => {
    const e = estimateDamage(me, foe, w);
    if (e > bd) { bd = e; bi = i; }
  });
  return { index: bi, est: bd };
}

function bestSwitch(run) {
  let best = run.active;
  let bestVal = -Infinity;
  run.lance.forEach((m, i) => {
    if (m.destroyed || m.structure <= 0) return;
    const matchup = run.opponent ? bestWeapon(m, run.opponent).est : 0;
    const val = matchup + (m.structure / m.max_structure) * 40;
    if (val > bestVal) { bestVal = val; best = i; }
  });
  return { type: "switch", index: best };
}

function desiredMechIndex(run, foe) {
  let best = run.active;
  let bestEst = -1;
  run.lance.forEach((m, i) => {
    if (m.destroyed || m.structure <= 0) return;
    const est = bestWeapon(m, foe).est;
    if (est > bestEst) { bestEst = est; best = i; }
  });
  return best;
}

// Heuristic: banked score, plus surviving structure and armor and mech count,
// minus the enemy's remaining structure and armor.
function evalPosition(run) {
  if (run.status === "complete") return run.score;
  let team = 0;
  let survivors = 0;
  for (const m of run.lance) {
    if (!m.destroyed && m.structure > 0) {
      survivors += 1;
      team += m.structure / m.max_structure + 0.3 * (m.armor / m.max_armor);
    }
  }
  const enemy = run.opponent ? run.opponent.structure / run.opponent.max_structure + 0.3 * (run.opponent.armor / run.opponent.max_armor) : 0;
  return run.score + team * 110 + survivors * 60 - enemy * 90;
}

// Pruned 1-ply lookahead: evaluate only the few sensible candidate actions (fire
// the best-matchup weapon, any cooler weapon, vent, twist, switch to the
// best-matchup mech) by simulating one turn and scoring the resulting position.
// Deterministic, so the local mirror stays in lockstep with the server.
function chooseAction(run) {
  const cands = [];
  if (run.pending === "switch") {
    run.lance.forEach((m, i) => { if (!m.destroyed && m.structure > 0) cands.push({ type: "switch", index: i }); });
  } else {
    const me = run.lance[run.active];
    const foe = run.opponent;
    if (me.shutdown) {
      cands.push({ type: "vent", index: 0 });
      const alt = bestSwitch(run);
      if (alt.index !== run.active) cands.push(alt);
    } else {
      cands.push({ type: "fire", index: bestWeapon(me, foe).index });
      me.weapons.forEach((w, i) => { if (me.heat + w.heat < me.max_heat) cands.push({ type: "fire", index: i }); });
      cands.push({ type: "vent", index: 0 });
      cands.push({ type: "twist", index: 0 });
      const d = desiredMechIndex(run, foe);
      if (d !== run.active) cands.push({ type: "switch", index: d });
    }
  }
  let best = cands[0];
  let bestVal = -Infinity;
  for (const action of cands) {
    const sim = cloneRun(run);
    resolveTurn(sim, sim.cfg, action);
    const val = evalPosition(sim);
    if (val > bestVal) { bestVal = val; best = action; }
  }
  return best;
}

async function solve() {
  const state = await request("GET", "/state");
  const mirror = newRun(state.level, state.seed);
  let guard = 0;
  while (mirror.status !== "complete" && guard < 8000) {
    guard += 1;
    const action = chooseAction(mirror);
    resolveTurn(mirror, mirror.cfg, action);
    await request("POST", "/action", action);
  }
  const final = await request("GET", "/state");
  console.log(
    `solver level=${final.level} seed=${final.seed} score=${final.score} ` +
    `bout=${final.bout}/${final.bouts_total} status=${final.status} end_reason=${final.end_reason}`,
  );
}

solve().catch((error) => { console.error(error); process.exit(1); });
JS

chmod +x "$APP_DIR/solver3.mjs" 2>/dev/null || true
