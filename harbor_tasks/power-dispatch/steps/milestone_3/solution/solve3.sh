#!/usr/bin/env bash
set -euo pipefail

APP_DIR="${APP_DIR:-/app}"
mkdir -p "$APP_DIR"

cat > "$APP_DIR/solver3.mjs" <<'JS'
import { PowerDispatchGame } from "/opt/power-dispatch/src/game/index.mjs";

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

// Ramp-aware merit-order dispatch. Each hour, meet demand with the cheapest
// available generation first: dispatch each generator (cheapest to most
// expensive) up to the most it can supply this hour, bounded by its capacity,
// its ramp-up from the previous hour, and (for renewables) the hour's
// availability. Generation is capped at the remaining demand so the schedule
// never over-supplies, and generators ramp down freely when demand falls.
function meritOrderSchedule(state) {
  const horizon = state.horizon_hours;
  const generators = state.generators;
  const order = [...generators].sort((a, b) => (a.cost - b.cost) || a.id.localeCompare(b.id));
  const schedule = {};
  const prev = {};
  for (const generator of generators) {
    schedule[generator.id] = [];
    prev[generator.id] = generator.init_output;
  }
  for (let h = 0; h < horizon; h += 1) {
    let remaining = state.demand[h];
    for (const generator of order) {
      let maxOut = Math.min(generator.capacity, prev[generator.id] + generator.ramp_up);
      if (generator.kind === "renewable") {
        maxOut = Math.min(maxOut, generator.availability[h]);
      }
      const output = Math.max(0, Math.min(maxOut, remaining));
      schedule[generator.id].push(output);
      prev[generator.id] = output;
      remaining -= output;
    }
  }
  return { schedule };
}

function scorePlan(state, plan) {
  try {
    return new PowerDispatchGame(state.seed, state.level, () => ({})).submitPlan(plan).score;
  } catch {
    return -Infinity;
  }
}

async function solve() {
  const state = await request("GET", "/state");
  const plan = meritOrderSchedule(state);
  const predicted = scorePlan(state, plan);
  console.log(`solver.mjs: seed=${state.seed} level=${state.level} predicted_score=${predicted}`);
  const result = await request("POST", "/plan", plan);
  console.log(
    `Power Dispatch level ${result.level} final score=${result.score} ` +
    `unserved=${result.economics.unserved_total} spill=${result.economics.spill_total}`,
  );
}

solve().catch((error) => { console.error(error); process.exit(1); });
JS

chmod +x "$APP_DIR/solver3.mjs" 2>/dev/null || true
