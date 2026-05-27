#!/usr/bin/env bash
set -euo pipefail

APP_DIR="${APP_DIR:-/app}"
mkdir -p "$APP_DIR"

cat > "$APP_DIR/solver.mjs" <<'JS'
import { WaterNetworkValvesGame } from "/app/src/game/index.mjs";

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
    return new WaterNetworkValvesGame(state.seed, state.level, () => ({})).submitPlan({ strategy }).score;
  } catch {
    return -Infinity;
  }
}

function candidateStrategies(intervals) {
  const weightSets = [
    { forecast_trust: 0.55, intake_priority: 38, primary_pump_bias: 18, booster_pump_bias: 14, backup_pump_bias: 2, tank_fill_bias: 14, tank_drain_bias: 22, valve_balance: 26, pressure_guard: 8 },
    { forecast_trust: 0.68, intake_priority: 32, primary_pump_bias: 14, booster_pump_bias: 10, backup_pump_bias: 4, tank_fill_bias: 10, tank_drain_bias: 18, valve_balance: 22, pressure_guard: 14 },
    { forecast_trust: 0.78, intake_priority: 26, primary_pump_bias: 12, booster_pump_bias: 8, backup_pump_bias: 5, tank_fill_bias: 8, tank_drain_bias: 14, valve_balance: 20, pressure_guard: 20 },
    { forecast_trust: 0.82, intake_priority: 22, primary_pump_bias: 10, booster_pump_bias: 6, backup_pump_bias: 6, tank_fill_bias: 6, tank_drain_bias: 12, valve_balance: 18, pressure_guard: 24 },
    { forecast_trust: 0.62, intake_priority: 34, primary_pump_bias: 16, booster_pump_bias: 12, backup_pump_bias: 3, tank_fill_bias: 12, tank_drain_bias: 16, valve_balance: 24, pressure_guard: 12 },
    { forecast_trust: 0.74, intake_priority: 30, primary_pump_bias: 15, booster_pump_bias: 9, backup_pump_bias: 4, tank_fill_bias: 9, tank_drain_bias: 20, valve_balance: 21, pressure_guard: 16 },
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
  console.log(`solver.mjs: seed=${state.seed} level=${state.level} predicted_score=${bestScore}`);
  const result = await request("POST", "/plan", { strategy: bestStrategy });
  console.log(
    `Water Network level ${result.level} final score=${result.score} cleared=${result.tournament.cleared} shortfall=${result.tournament.total_shortfall_gpm}`
  );
}

solve().catch((error) => { console.error(error); process.exit(1); });
JS

chmod +x "$APP_DIR/solver.mjs" 2>/dev/null || true
