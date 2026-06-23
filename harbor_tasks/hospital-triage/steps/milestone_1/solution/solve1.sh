#!/usr/bin/env bash
set -euo pipefail

APP_DIR="${APP_DIR:-/app}"
mkdir -p "$APP_DIR"

cat > "$APP_DIR/solver.mjs" <<'JS'
import { HospitalTriageGame } from "/app/src/game/index.mjs";
import { evaluateStrategy } from "/app/src/game/scoring.mjs";
import { DEPARTMENTS } from "/app/src/game/hospital.mjs";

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

// Ordering (weights) decides which patients land in early slots, so the search
// sweeps a range of critical/ambulance emphasis alongside the rotation batch size.
const weightSets = [
  { deterioration_penalty: 30, imaging_backlog_penalty: 24, ambulance_bonus: 20, critical_bonus: 30, treatment_bonus: 14 },
  { deterioration_penalty: 45, imaging_backlog_penalty: 35, ambulance_bonus: 50, critical_bonus: 150, treatment_bonus: 18 },
  { deterioration_penalty: 60, imaging_backlog_penalty: 50, ambulance_bonus: 90, critical_bonus: 300, treatment_bonus: 26 },
  { deterioration_penalty: 20, imaging_backlog_penalty: 18, ambulance_bonus: 70, critical_bonus: 450, treatment_bonus: 10 },
];
const assignmentSets = [
  { physician: "treat_first", specialist: "stabilize_first", nurse: "critical_first" },
  { physician: "balanced", specialist: "balanced", nurse: "balanced" },
  { physician: "critical_first", specialist: "critical_first", nurse: "critical_first" },
  { physician: "rotation_first", specialist: "stabilize_first", nurse: "critical_first" },
  { physician: "diagnose_first", specialist: "diagnose_first", nurse: "balanced" },
  { physician: "stabilize_first", specialist: "stabilize_first", nurse: "treat_first" },
];

async function solve() {
  const state = await request("GET", "/state");
  const cfg = new HospitalTriageGame(state.seed, state.level, () => ({})).config;
  const clinicianCount = cfg.clinicians.length;
  const departmentPriorities = permutations([...DEPARTMENTS]);

  let bestStrategy = null;
  let bestScore = -Infinity;
  for (const department_priority of departmentPriorities) {
    for (const weights of weightSets) {
      for (const clinician_assignments of assignmentSets) {
        for (let rotation_batch_size = 1; rotation_batch_size <= clinicianCount * 2; rotation_batch_size += 1) {
          const strategy = { department_priority, clinician_assignments, weights, rotation_batch_size };
          const score = evaluateStrategy(cfg, strategy).score;
          if (score > bestScore) {
            bestScore = score;
            bestStrategy = strategy;
          }
        }
      }
    }
  }
  if (!bestStrategy) throw new Error("no feasible Hospital Triage strategy found");
  console.log(`solver.mjs: seed=${state.seed} level=${state.level} predicted_score=${bestScore}`);
  const result = await request("POST", "/plan", { strategy: bestStrategy });
  console.log(
    `Hospital Triage level ${result.level} final score=${result.score} cleared=${result.tournament.cleared} deterioration=${result.tournament.deterioration_events}`,
  );
}

solve().catch((error) => { console.error(error); process.exit(1); });
JS

chmod +x "$APP_DIR/solver.mjs" 2>/dev/null || true
