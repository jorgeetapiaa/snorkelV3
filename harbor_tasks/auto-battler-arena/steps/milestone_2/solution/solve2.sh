#!/usr/bin/env bash
set -euo pipefail

APP_DIR="${APP_DIR:-/app}"
mkdir -p "$APP_DIR"

cat > "$APP_DIR/solver2.mjs" <<'JS'
import { buildRun } from "/app/src/game/index.mjs";
import { resolveTurn, resolveBattle } from "/app/src/game/combat.mjs";
import { unitData } from "/app/src/game/data/units.mjs";

const baseUrl = process.argv[2] || process.env.TASK_BASE_URL;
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

// Local mirror of the run, reconstructed deterministically from the seed so the
// planner never has to guess the shop or the enemy gauntlet.
function newRun(level, seed) {
  const { cfg, enemies, shop } = buildRun(level, seed);
  return {
    seed, cfg, enemies,
    level: cfg.start_level, xp: 0, gold: cfg.start_gold, health: cfg.start_health,
    round: 0, roster: [], shop, rollCount: 0, streak: 0, score: 0, wins: 0,
    status: "active", end_reason: null,
  };
}

const cloneUnit = (u) => ({ id: u.id, star: u.star, fielded: u.fielded });
function cloneRun(run) {
  return {
    seed: run.seed, cfg: run.cfg, enemies: run.enemies,
    level: run.level, xp: run.xp, gold: run.gold, health: run.health,
    round: run.round, roster: run.roster.map(cloneUnit), shop: run.shop.slice(),
    rollCount: run.rollCount, streak: run.streak, score: run.score, wins: run.wins,
    status: run.status, end_reason: run.end_reason,
  };
}

function evalResult(result) {
  if (result.winner === "player") return 1e7 + result.player_hp_remaining - result.enemy_hp_remaining;
  return result.player_hp_remaining - result.enemy_hp_remaining;
}

// Greedy strongest fielded set (roster indices) up to the board cap against the
// current round's enemy squad.
function bestField(run) {
  const enemy = run.enemies[run.round].units;
  const cap = run.level;
  const chosen = [];
  const chosenUnits = [];
  let bestEval = -Infinity;
  let improved = true;
  while (chosen.length < cap && improved) {
    improved = false;
    let bestIdx = -1;
    let bestVal = bestEval;
    for (let i = 0; i < run.roster.length; i += 1) {
      if (chosen.includes(i)) continue;
      const trial = chosenUnits.concat([run.roster[i]]);
      const val = evalResult(resolveBattle(trial, enemy, run.cfg));
      if (val > bestVal) { bestVal = val; bestIdx = i; }
    }
    if (bestIdx >= 0) {
      chosen.push(bestIdx);
      chosenUnits.push(run.roster[bestIdx]);
      bestEval = bestVal;
      improved = true;
    }
  }
  return { indices: chosen, score: bestEval };
}

function currentEval(run) {
  const enemy = run.enemies[run.round].units;
  const fielded = run.roster.filter((u) => u.fielded);
  if (fielded.length === 0) return -Infinity;
  return evalResult(resolveBattle(fielded, enemy, run.cfg));
}

function targetLevel(run) {
  return Math.min(run.cfg.max_level, run.cfg.start_level + run.round);
}

function econFloor(run) {
  if (run.round <= 3) return 10;
  return 0;
}

const MAX_ROLLS_PER_ROUND = 4;

// One action for the current planning state. Drives the mirror to a strong
// board, then ends the round to fight.
function nextAction(run) {
  const cap = run.level;
  const desired = bestField(run);
  const desiredSet = new Set(desired.indices);

  for (let i = 0; i < run.roster.length; i += 1) {
    if (run.roster[i].fielded && !desiredSet.has(i)) return { type: "bench", index: i };
  }
  const fieldedCount = run.roster.filter((u) => u.fielded).length;
  if (fieldedCount < cap) {
    for (const i of desired.indices) {
      if (!run.roster[i].fielded) return { type: "field", index: i };
    }
  }

  const floor = econFloor(run);
  const evalNow = currentEval(run);

  if (run.level < targetLevel(run) - 1 && run.gold >= run.cfg.xp_cost) {
    return { type: "xp" };
  }

  if (run.roster.length >= run.cfg.max_roster) {
    let worst = -1;
    let worstVal = Infinity;
    for (let i = 0; i < run.roster.length; i += 1) {
      const u = run.roster[i];
      if (u.fielded || desiredSet.has(i)) continue;
      const copies = run.roster.filter((o) => o.id === u.id && o.star === u.star).length;
      if (copies >= 2) continue;
      const base = unitData(u.id);
      const val = base.cost * 100 * u.star + base.base.hp + base.base.attack;
      if (val < worstVal) { worstVal = val; worst = i; }
    }
    if (worst >= 0) return { type: "sell", index: worst };
  }

  let bestBuy = -1;
  let bestBuyVal = evalNow;
  for (let s = 0; s < run.shop.length; s += 1) {
    const id = run.shop[s];
    if (!id) continue;
    const cost = unitData(id).cost;
    if (run.gold - cost < 0) continue;
    const oneStar = run.roster.filter((u) => u.id === id && u.star === 1).length;
    const willMerge = oneStar >= 2;
    if (run.roster.length >= run.cfg.max_roster && !willMerge) continue;
    if (run.gold - cost < floor && !willMerge) continue;
    const sim = cloneRun(run);
    resolveTurn(sim, sim.cfg, { type: "buy", index: s });
    const bf = bestField(sim);
    const val = bf.score + (willMerge ? 5e6 : 0);
    if (val > bestBuyVal + 1) { bestBuyVal = val; bestBuy = s; }
  }
  if (bestBuy >= 0) return { type: "buy", index: bestBuy };

  if (run.level < targetLevel(run) && run.gold - run.cfg.xp_cost >= floor) {
    return { type: "xp" };
  }

  const losing = evalNow < 1e7;
  if (losing && run.rollCount < MAX_ROLLS_PER_ROUND && run.gold - run.cfg.roll_cost >= floor) {
    return { type: "roll" };
  }

  return { type: "end" };
}

async function solve() {
  const state = await request("GET", "/state");
  const mirror = newRun(state.level, state.seed);
  let guard = 0;
  while (mirror.status !== "complete" && guard < 40000) {
    guard += 1;
    const action = nextAction(mirror);
    resolveTurn(mirror, mirror.cfg, action);
    await request("POST", "/action", action);
  }
  const final = await request("GET", "/state");
  console.log(
    `solver level=${final.level} seed=${final.seed} score=${final.score} ` +
    `round=${final.round}/${final.rounds_total} wins=${final.wins} status=${final.status} end_reason=${final.end_reason}`,
  );
}

solve().catch((error) => { console.error(error); process.exit(1); });
JS

chmod +x "$APP_DIR/solver2.mjs" 2>/dev/null || true
