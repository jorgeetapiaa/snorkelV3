#!/usr/bin/env bash
set -euo pipefail

APP_DIR="${APP_DIR:-/app}"
mkdir -p "$APP_DIR"

cat > "$APP_DIR/solver2.mjs" <<'JS'
import { WaterNetworkValvesGame } from "/app/src/game/index.mjs";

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

function scoreStrategy(state, strategy) {
  try {
    return new WaterNetworkValvesGame(state.seed, state.level, () => ({})).submitPlan({ strategy }).score;
  } catch {
    return -Infinity;
  }
}

function candidateStrategies(intervals) {
  const weightSets = [
    { forecast_trust: 0.5, intake_priority: 42, primary_pump_bias: 20, booster_pump_bias: 16, backup_pump_bias: 2, tank_fill_bias: 16, tank_drain_bias: 24, valve_balance: 28, pressure_guard: 6 },
    { forecast_trust: 0.6, intake_priority: 36, primary_pump_bias: 18, booster_pump_bias: 14, backup_pump_bias: 3, tank_fill_bias: 14, tank_drain_bias: 22, valve_balance: 26, pressure_guard: 10 },
    { forecast_trust: 0.7, intake_priority: 32, primary_pump_bias: 16, booster_pump_bias: 12, backup_pump_bias: 4, tank_fill_bias: 12, tank_drain_bias: 20, valve_balance: 24, pressure_guard: 14 },
    { forecast_trust: 0.76, intake_priority: 28, primary_pump_bias: 14, booster_pump_bias: 10, backup_pump_bias: 5, tank_fill_bias: 10, tank_drain_bias: 18, valve_balance: 22, pressure_guard: 18 },
    { forecast_trust: 0.84, intake_priority: 24, primary_pump_bias: 12, booster_pump_bias: 8, backup_pump_bias: 6, tank_fill_bias: 8, tank_drain_bias: 14, valve_balance: 20, pressure_guard: 22 },
    { forecast_trust: 0.66, intake_priority: 34, primary_pump_bias: 17, booster_pump_bias: 13, backup_pump_bias: 3, tank_fill_bias: 13, tank_drain_bias: 21, valve_balance: 25, pressure_guard: 12 },
    { forecast_trust: 0.58, intake_priority: 38, primary_pump_bias: 19, booster_pump_bias: 15, backup_pump_bias: 2, tank_fill_bias: 15, tank_drain_bias: 23, valve_balance: 27, pressure_guard: 8 },
  ];
  const marginSets = [
    [],
    [0.05],
    [0.08],
    [0.1, 0.07],
    [0.12, 0.09, 0.06],
    Array.from({ length: Math.min(6, intervals) }, () => 0.08),
    Array.from({ length: Math.min(10, intervals) }, (_, index) => Math.max(0.04, 0.13 - index * 0.008)),
  ];
  const out = [];
  for (const weights of weightSets) {
    for (const pressure_margins of marginSets) {
      out.push({ pressure_margins, weights });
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
  if (!bestStrategy) throw new Error("no feasible Water Network strategy found");
  console.log(`solver2.mjs: seed=${state.seed} level=${state.level} predicted_score=${bestScore}`);
  const result = await request("POST", "/plan", { strategy: bestStrategy });
  console.log(
    `Water Network level ${result.level} final score=${result.score} cleared=${result.tournament.cleared} shortfall=${result.tournament.total_shortfall_gpm}`
  );
}

solve().catch((error) => { console.error(error); process.exit(1); });
JS

chmod +x "$APP_DIR/solver2.mjs" 2>/dev/null || true
