#!/usr/bin/env bash
set -euo pipefail

APP_DIR="${APP_DIR:-/app}"
mkdir -p "$APP_DIR"

cat > "$APP_DIR/solver3.mjs" <<'JS'
import { ZooCareGame } from "/app/src/game/index.mjs";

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

const habitatPriorities = [
  ["savanna", "jungle", "wetland", "arctic"],
  ["savanna", "wetland", "jungle", "arctic"],
  ["arctic", "savanna", "jungle", "wetland"],
  ["jungle", "savanna", "arctic", "wetland"],
  ["wetland", "arctic", "savanna", "jungle"],
];
const weightSets = [
  { health_penalty: 30, cleanliness_penalty: 24, guest_bonus: 20, vip_guest_bonus: 30, feed_bonus: 14 },
  { health_penalty: 45, cleanliness_penalty: 35, guest_bonus: 24, vip_guest_bonus: 36, feed_bonus: 16 },
  { health_penalty: 20, cleanliness_penalty: 18, guest_bonus: 22, vip_guest_bonus: 32, feed_bonus: 10 },
  { health_penalty: 55, cleanliness_penalty: 42, guest_bonus: 14, vip_guest_bonus: 40, feed_bonus: 20 },
  { health_penalty: 38, cleanliness_penalty: 30, guest_bonus: 26, vip_guest_bonus: 44, feed_bonus: 18 },
];
const keeperAssignments = [
  { keeper: "feed_first", vet: "health_first", guide: "guest_first" },
  { keeper: "guest_first", vet: "health_first", guide: "feed_first" },
  { keeper: "balanced", vet: "health_first", guide: "rotation_first" },
  { keeper: "rotation_first", vet: "health_first", guide: "guest_first" },
];

function scoreStrategy(state, strategy) {
  try {
    return new ZooCareGame(state.seed, state.level, () => ({})).submitPlan({ strategy }).score;
  } catch {
    return -Infinity;
  }
}

async function solve() {
  const state = await request("GET", "/state");
  let bestStrategy = null;
  let bestScore = -Infinity;
  for (const habitat_priority of habitatPriorities) {
    for (const weights of weightSets) {
      for (const keeper_assignments of keeperAssignments) {
        for (const rotation_batch_size of [1, 2, 3, 4, 5]) {
          const strategy = { habitat_priority, weights, keeper_assignments, rotation_batch_size };
          const score = scoreStrategy(state, strategy);
          if (score > bestScore) {
            bestScore = score;
            bestStrategy = strategy;
          }
        }
      }
    }
  }
  if (!bestStrategy) throw new Error("no feasible Zoo Care strategy found");
  console.log(`solver3.mjs: seed=${state.seed} level=${state.level} predicted_score=${bestScore}`);
  const result = await request("POST", "/plan", { strategy: bestStrategy });
  console.log(
    `Zoo Care level ${result.level} final score=${result.score} cleared=${result.tournament.cleared} satisfaction=${result.tournament.guest_satisfaction}`,
  );
}

solve().catch((error) => { console.error(error); process.exit(1); });
JS

chmod +x "$APP_DIR/solver3.mjs" 2>/dev/null || true
