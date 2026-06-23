#!/usr/bin/env bash
set -euo pipefail

APP_DIR="${APP_DIR:-/app}"
mkdir -p "$APP_DIR"

cat > "$APP_DIR/solver.mjs" <<'JS'
import { ZooCareGame } from "/app/src/game/index.mjs";
import { evaluateStrategy } from "/app/src/game/scoring.mjs";
import { HABITATS } from "/app/src/game/zoo.mjs";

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

function permutations(arr) {
  if (arr.length <= 1) return [arr];
  const out = [];
  arr.forEach((item, i) => {
    for (const rest of permutations([...arr.slice(0, i), ...arr.slice(i + 1)])) out.push([item, ...rest]);
  });
  return out;
}

// Ordering (weights) decides which visits land in early slots, so the search
// sweeps a range of VIP/school emphasis alongside the rotation batch size.
const weightSets = [
  { health_penalty: 30, cleanliness_penalty: 24, guest_bonus: 20, vip_guest_bonus: 30, feed_bonus: 14 },
  { health_penalty: 45, cleanliness_penalty: 35, guest_bonus: 50, vip_guest_bonus: 150, feed_bonus: 18 },
  { health_penalty: 60, cleanliness_penalty: 50, guest_bonus: 90, vip_guest_bonus: 300, feed_bonus: 26 },
  { health_penalty: 20, cleanliness_penalty: 18, guest_bonus: 70, vip_guest_bonus: 450, feed_bonus: 10 },
];
const assignmentSets = [
  { keeper: "feed_first", vet: "health_first", guide: "guest_first" },
  { keeper: "balanced", vet: "balanced", guide: "balanced" },
  { keeper: "guest_first", vet: "guest_first", guide: "guest_first" },
  { keeper: "rotation_first", vet: "health_first", guide: "guest_first" },
  { keeper: "clean_first", vet: "clean_first", guide: "balanced" },
  { keeper: "health_first", vet: "health_first", guide: "feed_first" },
];

async function solve() {
  const state = await request("GET", "/state");
  const cfg = new ZooCareGame(state.seed, state.level, () => ({})).config;
  const keeperCount = cfg.keepers.length;
  const habitatPriorities = permutations([...HABITATS]);

  let bestStrategy = null;
  let bestScore = -Infinity;
  for (const habitat_priority of habitatPriorities) {
    for (const weights of weightSets) {
      for (const keeper_assignments of assignmentSets) {
        for (let rotation_batch_size = 1; rotation_batch_size <= keeperCount * 2; rotation_batch_size += 1) {
          const strategy = { habitat_priority, keeper_assignments, weights, rotation_batch_size };
          const score = evaluateStrategy(cfg, strategy).score;
          if (score > bestScore) {
            bestScore = score;
            bestStrategy = strategy;
          }
        }
      }
    }
  }
  if (!bestStrategy) throw new Error("no feasible Zoo Care strategy found");
  console.log(`solver.mjs: seed=${state.seed} level=${state.level} predicted_score=${bestScore}`);
  const result = await request("POST", "/plan", { strategy: bestStrategy });
  console.log(
    `Zoo Care level ${result.level} final score=${result.score} cleared=${result.tournament.cleared} neglect=${result.tournament.health_neglect_events}`,
  );
}

solve().catch((error) => { console.error(error); process.exit(1); });
JS

chmod +x "$APP_DIR/solver.mjs" 2>/dev/null || true
