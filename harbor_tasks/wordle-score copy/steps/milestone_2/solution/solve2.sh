#!/usr/bin/env bash
set -euo pipefail

APP_DIR="${APP_DIR:-/app}"
mkdir -p "$APP_DIR"

cat > "$APP_DIR/solver2.mjs" <<'JS'
import { WordleScoreGame } from "/app/src/game/index.mjs";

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

function uniqueLetters(word) {
  return new Set(word).size;
}

function scoreStrategy(state, strategy) {
  try {
    return new WordleScoreGame(state.seed, state.level, () => ({})).submitPlan({ strategy }).score;
  } catch {
    return -Infinity;
  }
}

async function solve() {
  const state = await request("GET", "/state");
  const weightSets = [
    { expected_remaining: 140, largest_bucket: 10, candidate_bonus: 28, new_letter_bonus: 6, unique_letter_bonus: 2 },
    { expected_remaining: 120, largest_bucket: 6, candidate_bonus: 24, new_letter_bonus: 5, unique_letter_bonus: 2 },
    { expected_remaining: 100, largest_bucket: 14, candidate_bonus: 32, new_letter_bonus: 7, unique_letter_bonus: 1 },
    { expected_remaining: 160, largest_bucket: 0, candidate_bonus: 18, new_letter_bonus: 4, unique_letter_bonus: 2 },
    { expected_remaining: 90, largest_bucket: 8, candidate_bonus: 40, new_letter_bonus: 3, unique_letter_bonus: 1 },
  ];
  const openers = state.allowed_guesses
    .filter((word) => uniqueLetters(word) >= state.word_length - 1)
    .slice(0, 70);
  let bestStrategy = null;
  let bestScore = -Infinity;
  for (const opener of openers) {
    for (const weights of weightSets) {
      for (const hard_mode of [true, false]) {
        const strategy = { opening_guesses: [opener], weights, hard_mode };
        const score = scoreStrategy(state, strategy);
        if (score > bestScore) {
          bestScore = score;
          bestStrategy = strategy;
        }
      }
    }
  }
  if (!bestStrategy) throw new Error("no feasible Wordle strategy found");
  console.log(`solver2.mjs: seed=${state.seed} level=${state.level} predicted_score=${bestScore}`);
  const result = await request("POST", "/plan", { strategy: bestStrategy });
  console.log(`Wordle Score level ${result.level} final score=${result.score} solved=${result.tournament.solved} avg=${result.tournament.average_guesses}`);
}

solve().catch((error) => { console.error(error); process.exit(1); });
JS

chmod +x "$APP_DIR/solver2.mjs" 2>/dev/null || true
