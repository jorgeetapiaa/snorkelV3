#!/usr/bin/env bash
set -euo pipefail

APP_DIR="${APP_DIR:-/app}"
mkdir -p "$APP_DIR"

cat > "$APP_DIR/solver.mjs" <<'JS'
import { PowerGridBalancingGame } from "/app/src/game/index.mjs";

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

function scoreStrategy(state, strategy) {
  try {
    return new PowerGridBalancingGame(state.seed, state.level, () => ({})).submitPlan({ strategy }).score;
  } catch {
    return -Infinity;
  }
}

function candidateStrategies(intervals) {
  const weightSets = [
    { forecast_trust: 0.55, renewable_priority: 38, hydro_bias: 18, gas_bias: 14, thermal_bias: 2, storage_charge_bias: 14, storage_discharge_bias: 22, reserve_bias: 8 },
    { forecast_trust: 0.68, renewable_priority: 32, hydro_bias: 14, gas_bias: 10, thermal_bias: 4, storage_charge_bias: 10, storage_discharge_bias: 18, reserve_bias: 14 },
    { forecast_trust: 0.78, renewable_priority: 26, hydro_bias: 12, gas_bias: 8, thermal_bias: 5, storage_charge_bias: 8, storage_discharge_bias: 14, reserve_bias: 20 },
    { forecast_trust: 0.82, renewable_priority: 22, hydro_bias: 10, gas_bias: 6, thermal_bias: 6, storage_charge_bias: 6, storage_discharge_bias: 12, reserve_bias: 24 },
    { forecast_trust: 0.62, renewable_priority: 34, hydro_bias: 16, gas_bias: 12, thermal_bias: 3, storage_charge_bias: 12, storage_discharge_bias: 16, reserve_bias: 12 },
    { forecast_trust: 0.74, renewable_priority: 30, hydro_bias: 15, gas_bias: 9, thermal_bias: 4, storage_charge_bias: 9, storage_discharge_bias: 20, reserve_bias: 16 },
  ];
  const marginSets = [
    [],
    [0.06],
    [0.1],
    [0.12, 0.08],
    [0.14, 0.1, 0.08],
    Array.from({ length: Math.min(4, intervals) }, () => 0.09),
    Array.from({ length: Math.min(6, intervals) }, (_, index) => Math.max(0.05, 0.14 - index * 0.01)),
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
  console.log(`solver.mjs: seed=${state.seed} level=${state.level} predicted_score=${bestScore}`);
  const result = await request("POST", "/plan", { strategy: bestStrategy });
  console.log(
    `Power Grid level ${result.level} final score=${result.score} cleared=${result.tournament.cleared} shed=${result.tournament.total_shed_mw}`
  );
}

solve().catch((error) => { console.error(error); process.exit(1); });
JS

chmod +x "$APP_DIR/solver.mjs" 2>/dev/null || true
