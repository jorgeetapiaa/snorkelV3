#!/usr/bin/env bash
set -euo pipefail

APP_DIR="${APP_DIR:-/app}"
mkdir -p "$APP_DIR"

cat > "$APP_DIR/solver3.mjs" <<'JS'
import { RestaurantKitchenGame } from "/app/src/game/index.mjs";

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

const linePriorities = [
  ["hot", "cold", "pastry"],
  ["hot", "pastry", "cold"],
  ["pastry", "hot", "cold"],
  ["cold", "hot", "pastry"],
];
const weightSets = [
  { prep_congestion_penalty: 30, oven_wait_penalty: 22, spoilage_penalty: 40, delivery_bonus: 18, rush_order_bonus: 28, prep_bonus: 12 },
  { prep_congestion_penalty: 45, oven_wait_penalty: 35, spoilage_penalty: 55, delivery_bonus: 24, rush_order_bonus: 36, prep_bonus: 16 },
  { prep_congestion_penalty: 20, oven_wait_penalty: 18, spoilage_penalty: 30, delivery_bonus: 22, rush_order_bonus: 32, prep_bonus: 10 },
  { prep_congestion_penalty: 55, oven_wait_penalty: 42, spoilage_penalty: 70, delivery_bonus: 14, rush_order_bonus: 40, prep_bonus: 20 },
];
const cookAssignments = [
  { line: "rush_first", grill: "oven_first", pastry: "freshness_first" },
  { line: "delivery_first", grill: "rush_first", pastry: "freshness_first" },
  { line: "balanced", grill: "oven_first", pastry: "prep_first" },
];

function scoreStrategy(state, strategy) {
  try {
    return new RestaurantKitchenGame(state.seed, state.level, () => ({})).submitPlan({ strategy }).score;
  } catch {
    return -Infinity;
  }
}

async function solve() {
  const state = await request("GET", "/state");
  let bestStrategy = null;
  let bestScore = -Infinity;
  for (const line_priority of linePriorities) {
    for (const weights of weightSets) {
      for (const cook_assignments of cookAssignments) {
        for (const oven_batch_size of [1, 2, 3]) {
          const strategy = { line_priority, weights, cook_assignments, oven_batch_size };
          const score = scoreStrategy(state, strategy);
          if (score > bestScore) {
            bestScore = score;
            bestStrategy = strategy;
          }
        }
      }
    }
  }
  if (!bestStrategy) throw new Error("no feasible Restaurant Kitchen strategy found");
  console.log(`solver3.mjs: seed=${state.seed} level=${state.level} predicted_score=${bestScore}`);
  const result = await request("POST", "/plan", { strategy: bestStrategy });
  console.log(
    `Restaurant Kitchen level ${result.level} final score=${result.score} cleared=${result.tournament.cleared} spoilage=${result.tournament.spoilage_events}`,
  );
}

solve().catch((error) => { console.error(error); process.exit(1); });
JS

chmod +x "$APP_DIR/solver3.mjs" 2>/dev/null || true
