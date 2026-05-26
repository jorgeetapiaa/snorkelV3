#!/usr/bin/env bash
set -euo pipefail

APP_DIR="${APP_DIR:-/app}"
mkdir -p "$APP_DIR"

cat > "$APP_DIR/solver2.mjs" <<'JS'
import { MinesweeperScoreGame } from "/app/src/game/index.mjs";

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
    return new MinesweeperScoreGame(state.seed, state.level, () => ({})).submitPlan({ strategy }).score;
  } catch {
    return -Infinity;
  }
}

function candidateOpeners(state) {
  const corners = [`0,0`, `${state.width - 1},0`, `0,${state.height - 1}`, `${state.width - 1},${state.height - 1}`];
  const center = `${Math.floor(state.width / 2)},${Math.floor(state.height / 2)}`;
  return [...new Set([center, ...corners, ...state.allowed_cells.slice(0, 12)])].filter((cell) => state.allowed_cells.includes(cell));
}

async function solve() {
  const state = await request("GET", "/state");
  const weightSets = [
    { zero_bonus: 42, number_bonus: 10, edge_penalty: 5, frontier_bonus: 16, risk_penalty: 160 },
    { zero_bonus: 35, number_bonus: 12, edge_penalty: 3, frontier_bonus: 20, risk_penalty: 130 },
    { zero_bonus: 50, number_bonus: 8, edge_penalty: 8, frontier_bonus: 12, risk_penalty: 190 },
    { zero_bonus: 25, number_bonus: 16, edge_penalty: 2, frontier_bonus: 24, risk_penalty: 110 },
  ];
  let bestStrategy = null;
  let bestScore = -Infinity;
  for (const opener of candidateOpeners(state)) {
    for (const weights of weightSets) {
      for (const flag_threshold of [0.6, 0.75, 0.9]) {
        const strategy = { opening_cells: [opener], weights, flag_threshold };
        const score = scoreStrategy(state, strategy);
        if (score > bestScore) {
          bestScore = score;
          bestStrategy = strategy;
        }
      }
    }
  }
  if (!bestStrategy) throw new Error("no feasible Minesweeper strategy found");
  console.log(`solver2.mjs: seed=${state.seed} level=${state.level} predicted_score=${bestScore}`);
  const result = await request("POST", "/plan", { strategy: bestStrategy });
  console.log(`Minesweeper Score level ${result.level} final score=${result.score} solved=${result.tournament.solved} avg=${result.tournament.average_revealed}`);
}

solve().catch((error) => { console.error(error); process.exit(1); });
JS

chmod +x "$APP_DIR/solver2.mjs" 2>/dev/null || true
