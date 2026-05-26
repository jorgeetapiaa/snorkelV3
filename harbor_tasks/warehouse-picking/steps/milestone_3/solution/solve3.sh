#!/usr/bin/env bash
set -euo pipefail

APP_DIR="${APP_DIR:-/app}"
mkdir -p "$APP_DIR"

cat > "$APP_DIR/solver3.mjs" <<'JS'
import { pathToFileURL } from "node:url";

const appDir = process.env.APP_DIR || "/app";
const { WarehousePickingGame } = await import(pathToFileURL(`${appDir}/src/game/index.mjs`).href);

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
    return new WarehousePickingGame(state.seed, state.level, () => ({})).submitPlan({ strategy }).score;
  } catch {
    return -Infinity;
  }
}

function permutations(values) {
  if (values.length <= 1) return [values];
  const out = [];
  values.forEach((value, index) => {
    const rest = [...values.slice(0, index), ...values.slice(index + 1)];
    for (const suffix of permutations(rest)) out.push([value, ...suffix]);
  });
  return out;
}

function candidateStrategies(state) {
  const zoneOrders = permutations(state.allowed_zones);
  const assignments = [
    { fast: "urgent_first", heavy: "bulk_first", balanced: "nearest_first" },
    { fast: "nearest_first", heavy: "bulk_first", balanced: "packing_first" },
    { fast: "urgent_first", heavy: "energy_saver", balanced: "nearest_first" },
    { fast: "packing_first", heavy: "bulk_first", balanced: "energy_saver" },
    { fast: "nearest_first", heavy: "nearest_first", balanced: "nearest_first" },
  ];
  const weightSets = [
    { distance_penalty: 6, congestion_penalty: 20, battery_reserve_bonus: 8, packing_bonus: 18, urgent_order_bonus: 30 },
    { distance_penalty: 10, congestion_penalty: 45, battery_reserve_bonus: 16, packing_bonus: 24, urgent_order_bonus: 36 },
    { distance_penalty: 14, congestion_penalty: 65, battery_reserve_bonus: 24, packing_bonus: 16, urgent_order_bonus: 45 },
    { distance_penalty: 4, congestion_penalty: 30, battery_reserve_bonus: 30, packing_bonus: 30, urgent_order_bonus: 20 },
    { distance_penalty: 12, congestion_penalty: 80, battery_reserve_bonus: 12, packing_bonus: 34, urgent_order_bonus: 55 },
  ];
  const maxBatch = Math.min(Math.max(2, state.robots.length * 2), 10);
  const batchSizes = Array.from({ length: maxBatch }, (_, index) => index + 1);
  const out = [];
  for (const zone_priority of zoneOrders) {
    for (const robot_assignments of assignments) {
      for (const weights of weightSets) {
        for (const batch_size of batchSizes) {
          out.push({ zone_priority, robot_assignments, weights, batch_size });
        }
      }
    }
  }
  return out;
}

async function solve() {
  const state = await request("GET", "/state");
  let bestStrategy = null;
  let bestScore = -Infinity;
  for (const strategy of candidateStrategies(state)) {
    const score = scoreStrategy(state, strategy);
    if (score > bestScore) {
      bestScore = score;
      bestStrategy = strategy;
    }
  }
  if (!bestStrategy) throw new Error("no feasible Warehouse Picking strategy found");
  console.log(`solver3.mjs: seed=${state.seed} level=${state.level} predicted_score=${bestScore}`);
  const result = await request("POST", "/plan", { strategy: bestStrategy });
  console.log(`Warehouse Picking level ${result.level} final score=${result.score} solved=${result.tournament.solved} congestion=${result.tournament.congestion_events}`);
}

solve().catch((error) => { console.error(error); process.exit(1); });

JS

chmod +x "$APP_DIR/solver3.mjs" 2>/dev/null || true
