#!/usr/bin/env bash
set -euo pipefail

APP_DIR="${APP_DIR:-/app}"
mkdir -p "$APP_DIR"

cat > "$APP_DIR/solver3.mjs" <<'JS'
import { buildRun } from "/app/src/game/index.mjs";
import { resolveTurn, resolveWave } from "/app/src/game/combat.mjs";
import { buildCost, upgradeCost } from "/app/src/game/stats.mjs";
import { TOWERS, TOWER_IDS } from "/app/src/game/data/towers.mjs";

const baseUrl = process.argv[2];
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

// Local mirror of the run, reconstructed deterministically from the seed so the
// planner can replay every wave against any candidate set of towers.
function newRun(level, seed) {
  const { cfg, slots, waves } = buildRun(level, seed);
  return {
    seed, cfg, slots, waves,
    gold: cfg.start_gold, lives: cfg.start_lives, wave: 0, cleared: 0,
    kills_total: 0, leaks_total: 0, score: 0, status: "active", end_reason: null,
  };
}

const cloneSlot = (s) => ({ position: s.position, tower: s.tower ? { ...s.tower } : null });
function cloneRun(run) {
  return {
    seed: run.seed, cfg: run.cfg, slots: run.slots.map(cloneSlot), waves: run.waves,
    gold: run.gold, lives: run.lives, wave: run.wave, cleared: run.cleared,
    kills_total: run.kills_total, leaks_total: run.leaks_total, score: run.score,
    status: run.status, end_reason: run.end_reason,
  };
}

const HORIZON = 8;

// Towers persist and each wave is fought fresh, so a board can be scored by the
// total predicted leak damage over the next few waves; matchups and upgrades
// that cut future leaks are preferred, with leftover gold as a mild tiebreak.
function evalBoard(run) {
  let leaks = 0;
  let kills = 0;
  const end = Math.min(run.waves.length, run.wave + HORIZON);
  for (let w = run.wave; w < end; w += 1) {
    const result = resolveWave(run.slots, run.waves[w].creeps, run.cfg);
    leaks += result.lives_lost;
    kills += result.kills;
  }
  return -leaks * 100000 + kills * 10 + run.gold * 0.2;
}

function candidates(run) {
  const list = [];
  for (let i = 0; i < run.slots.length; i += 1) {
    const slot = run.slots[i];
    if (!slot.tower) {
      for (const tower of TOWER_IDS) {
        if (run.gold >= buildCost(tower)) list.push({ type: "build", slot: i, tower });
      }
    } else if (slot.tower.level < TOWERS[slot.tower.type].max_level) {
      if (run.gold >= upgradeCost(slot.tower.type, slot.tower.level)) list.push({ type: "upgrade", slot: i });
    }
  }
  return list;
}

// One action: the build or upgrade that most improves the horizon board. When no
// single move helps, some waves only break once two towers are up, so search the
// best pair and commit to its first move; otherwise start the wave.
function nextAction(run) {
  const baseEval = evalBoard(run);
  const options = candidates(run);
  let best = null;
  let bestEval = baseEval;
  for (const action of options) {
    const sim = cloneRun(run);
    resolveTurn(sim, sim.cfg, action);
    const val = evalBoard(sim);
    if (val > bestEval + 1) { bestEval = val; best = action; }
  }
  if (best) return best;
  let pairFirst = null;
  let pairEval = baseEval;
  for (const first of options) {
    const sim = cloneRun(run);
    resolveTurn(sim, sim.cfg, first);
    for (const second of candidates(sim)) {
      const sim2 = cloneRun(sim);
      resolveTurn(sim2, sim2.cfg, second);
      const val = evalBoard(sim2);
      if (val > pairEval + 1) { pairEval = val; pairFirst = first; }
    }
  }
  if (pairFirst) return pairFirst;
  return { type: "start" };
}

async function solve() {
  const state = await request("GET", "/state");
  const mirror = newRun(state.level, state.seed);
  let guard = 0;
  while (mirror.status !== "complete" && guard < 5000) {
    guard += 1;
    const action = nextAction(mirror);
    resolveTurn(mirror, mirror.cfg, action);
    await request("POST", "/action", action);
  }
  const final = await request("GET", "/state");
  console.log(
    `solver level=${final.level} seed=${final.seed} score=${final.score} ` +
    `wave=${final.wave}/${final.waves_total} lives=${final.lives} status=${final.status} end_reason=${final.end_reason}`,
  );
}

solve().catch((error) => { console.error(error); process.exit(1); });
JS

chmod +x "$APP_DIR/solver3.mjs" 2>/dev/null || true
