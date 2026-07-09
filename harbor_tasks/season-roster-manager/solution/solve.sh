#!/usr/bin/env bash
set -euo pipefail

APP_DIR="${APP_DIR:-/app}"
mkdir -p "$APP_DIR"

cat > "$APP_DIR/solver.mjs" <<'JS'
import { buildRun } from "/app/src/game/index.mjs";
import { resolveTurn, resolveMatch } from "/app/src/game/season.mjs";
import { playerData } from "/app/src/game/data/players.mjs";
import { STYLE_BEATS } from "/app/src/game/data/chemistry.mjs";
import { rosterSalary, moraleFactor } from "/app/src/game/stats.mjs";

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
  const { cfg, opponents, waivers } = buildRun(level, seed);
  return {
    seed, cfg, opponents,
    lineup_cap: cfg.start_lineup_cap, lineup_xp: 0,
    budget: cfg.start_budget, fan_support: cfg.start_fan_support,
    week: 0, roster: [], waivers, scoutCount: 0, streak: 0, score: 0, wins: 0,
    status: "active", end_reason: null,
  };
}

const clonePlayer = (p) => ({ id: p.id, rank: p.rank, started: p.started, fatigue: p.fatigue, injured_weeks: p.injured_weeks });
function cloneRun(run) {
  return {
    seed: run.seed, cfg: run.cfg, opponents: run.opponents,
    lineup_cap: run.lineup_cap, lineup_xp: run.lineup_xp,
    budget: run.budget, fan_support: run.fan_support,
    week: run.week, roster: run.roster.map(clonePlayer), waivers: run.waivers.slice(),
    scoutCount: run.scoutCount, streak: run.streak, score: run.score, wins: run.wins,
    status: run.status, end_reason: run.end_reason,
  };
}

function evalResult(result) {
  if (result.winner === "player") return 1e7 + result.player_hp_remaining - result.enemy_hp_remaining;
  return result.player_hp_remaining - result.enemy_hp_remaining;
}

function styleScore(playerId, opponentStyle) {
  const style = playerData(playerId).style;
  if (STYLE_BEATS[style] === opponentStyle) return 3;
  if (STYLE_BEATS[opponentStyle] === style) return -2;
  return 0;
}

function playerValue(player, opponentStyle) {
  const base = playerData(player.id);
  const val = base.salary * 100 * player.rank + base.base.hp + base.base.attack;
  const fatiguePenalty = player.fatigue * 4;
  const injuryPenalty = player.injured_weeks > 0 ? 1e8 : 0;
  return val + styleScore(player.id, opponentStyle) * 120 - fatiguePenalty - injuryPenalty;
}

function bestLineup(run) {
  const opponent = run.opponents[run.week];
  const style = opponent.dominant_style;
  const cap = run.lineup_cap;
  const available = run.roster
    .map((p, i) => ({ player: p, index: i }))
    .filter(({ player }) => player.injured_weeks <= 0);
  const chosen = [];
  const chosenUnits = [];
  let bestEval = -Infinity;
  let improved = true;
  while (chosen.length < cap && improved) {
    improved = false;
    let bestIdx = -1;
    let bestVal = bestEval;
    for (const { player, index } of available) {
      if (chosen.includes(index)) continue;
      const trial = chosenUnits.concat([player]);
      const val = evalResult(resolveMatch(trial, opponent, run.cfg, moraleFactor(run.streak))) + playerValue(player, style) * 0.01;
      if (val > bestVal) { bestVal = val; bestIdx = index; }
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
  const opponent = run.opponents[run.week];
  const starters = run.roster.filter((p) => p.started);
  if (starters.length === 0) return -Infinity;
  return evalResult(resolveMatch(starters, opponent, run.cfg, moraleFactor(run.streak)));
}

function targetLineupCap(run) {
  return Math.min(run.cfg.max_lineup_cap, run.cfg.start_lineup_cap + run.week);
}

function salaryRoom(run) {
  return run.cfg.salary_cap - rosterSalary(run.roster);
}

function budgetFloor(run) {
  if (run.week <= 3) return 10;
  return 0;
}

const MAX_SCOUTS_PER_WEEK = 8;

function nextAction(run) {
  const cap = run.lineup_cap;
  const desired = bestLineup(run);
  const desiredSet = new Set(desired.indices);
  const starterCount = run.roster.filter((p) => p.started).length;
  const floor = budgetFloor(run);
  const evalNow = currentEval(run);

  if (run.roster.length < cap) {
    for (let s = 0; s < run.waivers.length; s += 1) {
      const id = run.waivers[s];
      if (!id) continue;
      if (salaryRoom(run) >= playerData(id).salary) return { type: "sign", index: s };
    }
    if (run.scoutCount < MAX_SCOUTS_PER_WEEK && run.budget >= run.cfg.scout_cost) {
      return { type: "scout" };
    }
  }

  for (let s = 0; s < run.waivers.length; s += 1) {
    const id = run.waivers[s];
    if (!id) continue;
    const copies = run.roster.filter((p) => p.id === id && p.rank === 1).length;
    if (copies === 2 && salaryRoom(run) >= playerData(id).salary) {
      return { type: "sign", index: s };
    }
  }

  for (let i = 0; i < run.roster.length; i += 1) {
    const player = run.roster[i];
    if (player.started && (player.fatigue >= 40 || player.injured_weeks > 0) && !desiredSet.has(i)) {
      return { type: "rest", index: i };
    }
  }

  for (let i = 0; i < run.roster.length; i += 1) {
    if (run.roster[i].started && !desiredSet.has(i)) return { type: "rest", index: i };
  }
  if (starterCount < cap) {
    for (const i of desired.indices) {
      if (!run.roster[i].started) return { type: "start", index: i };
    }
  }

  if (run.lineup_cap < targetLineupCap(run) - 1 && run.budget >= run.cfg.develop_cost) {
    return { type: "develop" };
  }

  if (run.roster.length >= run.cfg.max_roster) {
    let worst = -1;
    let worstVal = Infinity;
    for (let i = 0; i < run.roster.length; i += 1) {
      const p = run.roster[i];
      if (p.started || desiredSet.has(i)) continue;
      const copies = run.roster.filter((o) => o.id === p.id && o.rank === p.rank).length;
      if (copies >= 2) continue;
      const val = playerValue(p, run.opponents[run.week].dominant_style);
      if (val < worstVal) { worstVal = val; worst = i; }
    }
    if (worst >= 0) return { type: "release", index: worst };
  }

  let bestSign = -1;
  let bestSignVal = starterCount < cap ? -Infinity : evalNow;
  for (let s = 0; s < run.waivers.length; s += 1) {
    const id = run.waivers[s];
    if (!id) continue;
    const salary = playerData(id).salary;
    if (salaryRoom(run) < salary) continue;
    const oneRank = run.roster.filter((p) => p.id === id && p.rank === 1).length;
    const willMerge = oneRank >= 2;
    if (run.roster.length >= run.cfg.max_roster && !willMerge) continue;
    const sim = cloneRun(run);
    try {
      resolveTurn(sim, sim.cfg, { type: "sign", index: s });
    } catch {
      continue;
    }
    const lineup = bestLineup(sim);
    const val = lineup.score + (willMerge ? 5e6 : 0) + styleScore(id, run.opponents[run.week].dominant_style) * 50;
    if (val > bestSignVal + 1) { bestSignVal = val; bestSign = s; }
  }
  if (bestSign >= 0) {
    const id = run.waivers[bestSign];
    if (id && salaryRoom(run) >= playerData(id).salary) return { type: "sign", index: bestSign };
  }

  if (run.lineup_cap < targetLineupCap(run) && run.budget - run.cfg.develop_cost >= floor) {
    return { type: "develop" };
  }

  if (evalNow < 1e7) {
    if (run.scoutCount < MAX_SCOUTS_PER_WEEK && run.budget >= run.cfg.scout_cost) {
      return { type: "scout" };
    }
    for (let s = 0; s < run.waivers.length; s += 1) {
      const id = run.waivers[s];
      if (id && salaryRoom(run) >= playerData(id).salary) return { type: "sign", index: s };
    }
    if (run.lineup_cap < targetLineupCap(run) && run.budget >= run.cfg.develop_cost) {
      return { type: "develop" };
    }
  }

  return { type: "play" };
}

async function solve() {
  const state = await request("GET", "/state");
  const mirror = newRun(state.level, state.seed);
  let guard = 0;
  while (mirror.status !== "complete" && guard < 50000) {
    guard += 1;
    const action = nextAction(mirror);
    resolveTurn(mirror, mirror.cfg, action);
    await request("POST", "/action", action);
  }
  const final = await request("GET", "/state");
  console.log(
    `solver level=${final.level} seed=${final.seed} score=${final.score} ` +
    `week=${final.week}/${final.weeks_total} wins=${final.wins} status=${final.status} end_reason=${final.end_reason}`,
  );
}

solve().catch((error) => { console.error(error); process.exit(1); });
JS

sed 's#/app/solver\.mjs#/app/solver2.mjs#' "$APP_DIR/solver.mjs" > "$APP_DIR/solver2.mjs"

chmod +x "$APP_DIR/solver.mjs" "$APP_DIR/solver2.mjs" 2>/dev/null || true
