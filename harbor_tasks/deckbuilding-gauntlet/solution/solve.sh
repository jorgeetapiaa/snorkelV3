#!/usr/bin/env bash
set -euo pipefail

APP_DIR="${APP_DIR:-/app}"
mkdir -p "$APP_DIR"

cat > "$APP_DIR/solver.mjs" <<'JS'
import { createRun } from "/app/src/game/index.mjs";
import { resolveTurn, hitDamage } from "/app/src/game/engine.mjs";
import { cardData } from "/app/src/game/data/cards.mjs";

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

// Local mirror of the run: because every enemy, offer, and shuffle is a
// deterministic function of the seed and the actions taken, the planner rebuilds
// the run with createRun and evaluates candidate lines with the shipped engine.
function cloneRun(run) {
  return {
    ...run,
    cfg: run.cfg,
    deck: run.deck.slice(),
    powers: { ...run.powers },
    drawPile: run.drawPile.slice(),
    discardPile: run.discardPile.slice(),
    hand: run.hand.slice(),
    enemy: run.enemy ? { ...run.enemy, intent: run.enemy.intent ? { ...run.enemy.intent } : null } : null,
    offers: run.offers ? run.offers.slice() : null,
  };
}

function predictedIncoming(run) {
  const e = run.enemy;
  if (!e || !e.intent) return 0;
  const k = e.intent.kind;
  if (k === "attack" || k === "attack_weak" || k === "attack_vulnerable") {
    return hitDamage(e.intent.value, e.strength, e.weak, run.vulnerable);
  }
  return 0;
}

// Heuristic value of ending the current turn in this state. Winning the fight
// dominates; otherwise the value trades kill progress against the life that
// survives the incoming enemy turn, plus lasting scaling (strength, poison).
function evalStop(run) {
  if (run.phase !== "combat") {
    return 1e9 + run.score + Math.max(0, run.hp) * 8;
  }
  const incoming = predictedIncoming(run);
  const unblocked = Math.max(0, incoming - run.block);
  const hpAfter = run.hp - unblocked - run.poison;
  let v = 0;
  v += -run.enemy.hp * 10;
  v += hpAfter * 7;
  v += run.enemy.poison * 12;
  v += run.enemy.vulnerable * 7;
  v += run.enemy.weak * 7;
  v += run.strength * 16;
  v += run.dexterity * 7;
  v += run.powers.strength_per_turn * 80;
  v += run.powers.poison_per_turn * 55;
  if (hpAfter <= 0) v -= 1e7;
  return v;
}

function planValue(run, budget) {
  budget.n += 1;
  let best = evalStop(run);
  if (run.phase !== "combat" || budget.n > budget.cap) return best;
  for (let i = 0; i < run.hand.length; i += 1) {
    if (run.energy < cardData(run.hand[i]).cost) continue;
    const clone = cloneRun(run);
    resolveTurn(clone, clone.cfg, { type: "play", index: i });
    const v = planValue(clone, budget);
    if (v > best) best = v;
  }
  return best;
}

// Best single next action for the current combat state: search over which card
// to play, defaulting to ending the turn when no play improves the outcome.
function planNextAction(run) {
  const budget = { n: 0, cap: 4000 };
  const best = { value: evalStop(run), action: { type: "end" } };
  for (let i = 0; i < run.hand.length; i += 1) {
    if (run.energy < cardData(run.hand[i]).cost) continue;
    const clone = cloneRun(run);
    resolveTurn(clone, clone.cfg, { type: "play", index: i });
    const v = planValue(clone, budget);
    if (v > best.value) {
      best.value = v;
      best.action = { type: "play", index: i };
    }
  }
  return best.action;
}

const REWARD_VALUE = {
  demon_form: 100, noxious_fumes: 72, inflame: 62, bludgeon: 55, uppercut: 52,
  bash: 46, catalyst: 44, pommel_strike: 40, quick_slash: 38, deep_stab: 36,
  footwork: 34, twin_strike: 33, intimidate: 30, battle_trance: 30,
  iron_wave: 28, shrug_it_off: 26,
};
const DEFENSE_CARDS = new Set(["footwork", "shrug_it_off", "iron_wave", "intimidate"]);
const POWER_CARDS = new Set(["demon_form", "noxious_fumes", "inflame", "footwork"]);

function offerValue(id, counts, defenseCount) {
  let v = REWARD_VALUE[id] ?? 20;
  const have = counts[id] || 0;
  if (have >= 1) v -= (POWER_CARDS.has(id) ? 45 : 20) * have;
  if ((DEFENSE_CARDS.has(id) || id === "intimidate") && defenseCount < 6) v += 24;
  return v;
}

// Draft the strongest offered card, or skip once the deck is functional and the
// best offer would only dilute the draws.
function rewardAction(run) {
  const counts = {};
  for (const id of run.deck) counts[id] = (counts[id] || 0) + 1;
  const defenseCount = run.deck.filter((id) => DEFENSE_CARDS.has(id) || id === "defend").length;
  let bestIdx = 0;
  let bestVal = -Infinity;
  for (let i = 0; i < run.offers.length; i += 1) {
    const v = offerValue(run.offers[i], counts, defenseCount);
    if (v > bestVal) {
      bestVal = v;
      bestIdx = i;
    }
  }
  const skipThreshold = 34 + Math.max(0, run.deck.length - 14) * 8;
  if (bestVal < skipThreshold) return { type: "skip" };
  return { type: "pick", index: bestIdx };
}

async function solve() {
  const state = await request("GET", "/state");
  const mirror = createRun(state.level, state.seed);
  let guard = 0;
  while (mirror.status !== "complete" && guard < 200000) {
    guard += 1;
    const action = mirror.phase === "reward" ? rewardAction(mirror) : planNextAction(mirror);
    resolveTurn(mirror, mirror.cfg, action);
    await request("POST", "/action", action);
  }
  const final = await request("GET", "/state");
  console.log(
    `solver level=${final.level} seed=${final.seed} score=${final.score} ` +
    `fight=${final.fight}/${final.fights_total} wins=${final.wins} status=${final.status} end_reason=${final.end_reason}`,
  );
}

solve().catch((error) => { console.error(error); process.exit(1); });
JS

# solver2.mjs reuses the same level-agnostic planner; it reads /state to discover
# its level, so only the usage string differs between the two files.
sed 's#/app/solver\.mjs#/app/solver2.mjs#' "$APP_DIR/solver.mjs" > "$APP_DIR/solver2.mjs"

chmod +x "$APP_DIR/solver.mjs" "$APP_DIR/solver2.mjs" 2>/dev/null || true
