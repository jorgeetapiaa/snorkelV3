#!/usr/bin/env bash
set -euo pipefail

APP_DIR="${APP_DIR:-/app}"
mkdir -p "$APP_DIR"

cat > "$APP_DIR/solver3.mjs" <<'JS'
import { PowerGridBalancingGame } from "/app/src/game/index.mjs";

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

function scoreStrategy(state, strategy) {
  try {
    return new PowerGridBalancingGame(state.seed, state.level, () => ({})).submitPlan({ strategy }).score;
  } catch {
    return -Infinity;
  }
}

function candidateStrategies(intervals) {
  const weightSets = [
    { forecast_trust: 0.48, renewable_priority: 44, hydro_bias: 22, gas_bias: 18, thermal_bias: 2, storage_charge_bias: 18, storage_discharge_bias: 26, reserve_bias: 5 },
    { forecast_trust: 0.56, renewable_priority: 40, hydro_bias: 20, gas_bias: 16, thermal_bias: 2, storage_charge_bias: 16, storage_discharge_bias: 24, reserve_bias: 8 },
    { forecast_trust: 0.64, renewable_priority: 36, hydro_bias: 18, gas_bias: 14, thermal_bias: 3, storage_charge_bias: 14, storage_discharge_bias: 22, reserve_bias: 11 },
    { forecast_trust: 0.72, renewable_priority: 32, hydro_bias: 16, gas_bias: 12, thermal_bias: 4, storage_charge_bias: 12, storage_discharge_bias: 20, reserve_bias: 15 },
    { forecast_trust: 0.78, renewable_priority: 28, hydro_bias: 14, gas_bias: 10, thermal_bias: 5, storage_charge_bias: 10, storage_discharge_bias: 18, reserve_bias: 19 },
    { forecast_trust: 0.86, renewable_priority: 24, hydro_bias: 12, gas_bias: 8, thermal_bias: 6, storage_charge_bias: 8, storage_discharge_bias: 14, reserve_bias: 23 },
    { forecast_trust: 0.68, renewable_priority: 34, hydro_bias: 17, gas_bias: 13, thermal_bias: 3, storage_charge_bias: 13, storage_discharge_bias: 21, reserve_bias: 13 },
    { forecast_trust: 0.52, renewable_priority: 42, hydro_bias: 21, gas_bias: 17, thermal_bias: 2, storage_charge_bias: 17, storage_discharge_bias: 25, reserve_bias: 7 },
  ];
  const marginSets = [
    [],
    [0.04],
    [0.07],
    [0.09, 0.06],
    [0.11, 0.08, 0.05],
    Array.from({ length: Math.min(8, intervals) }, () => 0.07),
    Array.from({ length: Math.min(12, intervals) }, (_, index) => Math.max(0.03, 0.12 - index * 0.006)),
  ];
  const out = [];
  for (const weights of weightSets) {
    for (const reserve_margins of marginSets) {
      out.push({ reserve_margins, weights });
    }
  }
  return out;
}

async function solve() {
  const state = await request("GET", "/state");
  let bestStrategy = null;
  let bestScore = -Infinity;
  for (const strategy of candidateStrategies(state.intervals)) {
    const score = scoreStrategy(state, strategy);
    if (score > bestScore) {
      bestScore = score;
      bestStrategy = strategy;
    }
  }
  if (!bestStrategy) throw new Error("no feasible Power Grid strategy found");
  console.log(`solver3.mjs: seed=${state.seed} level=${state.level} predicted_score=${bestScore}`);
  const result = await request("POST", "/plan", { strategy: bestStrategy });
  console.log(
    `Power Grid level ${result.level} final score=${result.score} cleared=${result.tournament.cleared} shed=${result.tournament.total_shed_mw}`
  );
}

solve().catch((error) => { console.error(error); process.exit(1); });
JS

chmod +x "$APP_DIR/solver3.mjs" 2>/dev/null || true
