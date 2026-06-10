#!/usr/bin/env bash
set -euo pipefail

APP_DIR="${APP_DIR:-/app}"
mkdir -p "$APP_DIR"

cat > "$APP_DIR/solver2.mjs" <<'JS'
import { levelConfig } from "/app/src/game/levels.mjs";
import { createPlayer, simulateWave } from "/app/src/game/sim.mjs";
import { applyAugment, offersFor } from "/app/src/game/augments.mjs";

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

// Prefer throughput and area damage; defensive augments break ties.
const PRIORITY = [
  "multishot", "poison", "stat_aps", "stat_dmg", "flat_range",
  "stat_range", "frost", "lifesteal", "regen", "stat_health",
];

function priorityIndex(offers) {
  let best = 0;
  let bestRank = Infinity;
  offers.forEach((id, i) => {
    const rank = PRIORITY.indexOf(id);
    const r = rank < 0 ? 999 : rank;
    if (r < bestRank) { bestRank = r; best = i; }
  });
  return best;
}

function clonePlayer(p) {
  return {
    max_hp: p.max_hp, hp: p.hp,
    bonus_dmg: p.bonus_dmg, bonus_aps: p.bonus_aps, bonus_range: p.bonus_range,
    abilities: { ...p.abilities },
  };
}

// Roll the remainder of the run forward from a player state using the priority
// sub-policy and return the additional score it would earn.
function rollout(config, seed, player, fromWave) {
  const p = clonePlayer(player);
  let score = 0;
  for (let wave = fromWave; wave <= config.wave_count; wave += 1) {
    if (wave > 1) { p.max_hp += config.player_scale.max_hp; p.hp += config.player_scale.max_hp; }
    const report = simulateWave(config, p, wave, seed);
    score += report.kills * config.scoring.kill_points;
    if (report.died) return score;
    score += config.scoring.wave_clear_bonus * wave;
    if (wave < config.wave_count) {
      const offers = offersFor(seed, wave);
      applyAugment(p, offers[priorityIndex(offers)], wave);
    }
  }
  score += Math.round(p.hp) * config.scoring.survival_hp_bonus;
  return score;
}

// Evaluate all three offers by projecting the rest of the run and keep the best.
function chooseAugment(config, seed, wave, offers, player) {
  let best = 0;
  let bestScore = -Infinity;
  for (let i = 0; i < offers.length; i += 1) {
    const p = clonePlayer(player);
    applyAugment(p, offers[i], wave);
    const projected = rollout(config, seed, p, wave + 1);
    if (projected > bestScore) { bestScore = projected; best = i; }
  }
  return best;
}

async function solve() {
  let state = await request("GET", "/state");
  const config = levelConfig(state.level);
  const seed = state.seed;
  let guard = 0;
  while (state.status !== "complete" && guard < 1000) {
    guard += 1;
    state = await request("POST", "/wave", {});
    if (state.status === "complete") break;
    if (state.pending_offers && state.pending_offers.length) {
      const offers = state.pending_offers.map((o) => o.id);
      const player = {
        max_hp: state.player.max_hp, hp: state.player.hp,
        bonus_dmg: state.player.bonus_dmg, bonus_aps: state.player.bonus_aps,
        bonus_range: state.player.bonus_range, abilities: { ...state.player.abilities },
      };
      const choice = chooseAugment(config, seed, state.wave, offers, player);
      state = await request("POST", "/augment", { choice });
    }
  }
  console.log(
    `solver level=${state.level} seed=${seed} score=${state.score} ` +
    `wave=${state.wave} status=${state.status} end_reason=${state.end_reason}`,
  );
}

solve().catch((error) => { console.error(error); process.exit(1); });
JS

chmod +x "$APP_DIR/solver2.mjs" 2>/dev/null || true
