#!/usr/bin/env bash
set -euo pipefail

APP_DIR="${APP_DIR:-/app}"
cat > "${APP_DIR}/solver.mjs" <<'JS'
const baseUrl = process.argv[2] || process.env.TASK_BASE_URL || "http://127.0.0.1:8780";

async function getState() {
  const res = await fetch(`${baseUrl}/state`);
  if (!res.ok) throw new Error(`GET /state failed: ${res.status} ${await res.text()}`);
  return res.json();
}

async function act(payload) {
  const res = await fetch(`${baseUrl}/act`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (!res.ok) throw new Error(`POST /act failed: ${res.status} ${await res.text()}`);
  return res.json();
}

function byId(rows) {
  return new Map(rows.map((row) => [row.ride_id, row]));
}

function timeProfile(progress) {
  if (progress < 0.16) return 0.78;
  if (progress < 0.38) return 1.0;
  if (progress < 0.72) return 1.28;
  if (progress < 0.88) return 1.05;
  return 0.8;
}

function targetPlan(state) {
  const totalWorkers = state.workers_summary.total;
  const rides = state.rides.slice().map((ride) => {
    const popularity = (state.rides.length - ride.popularity_rank + 1) / state.rides.length;
    const distance = Math.abs(ride.x - state.gate.x) + Math.abs(ride.y - state.gate.y);
    const queuePressure = ride.queue_size / Math.max(1, ride.throughput_estimate || ride.base_rate);
    const surge = timeProfile(state.turn_in_day / Math.max(1, state.turns_per_day - 1));
    const floor = popularity > 0.7 ? 2 : 1;
    const score =
      popularity * 7.4 +
      (ride.quality / 100) * 4.2 +
      ride.base_rate * 0.9 +
      queuePressure * 1.25 +
      Math.max(0, ride.queue_size - ride.active_workers * 3) * 0.12 +
      surge -
      distance * 0.06;
    return { ...ride, floor, score };
  });
  const floors = rides.reduce((sum, ride) => sum + ride.floor, 0);
  let extra = Math.max(0, totalWorkers - floors - 2);
  const scoreTotal = rides.reduce((sum, ride) => sum + ride.score, 0) || 1;
  const targets = new Map();
  for (const ride of rides) {
    const add = Math.floor((ride.score / scoreTotal) * extra);
    targets.set(ride.ride_id, ride.floor + add);
  }
  let assigned = [...targets.values()].reduce((sum, value) => sum + value, 0);
  const ordered = rides.slice().sort((a, b) => b.score - a.score);
  let index = 0;
  while (assigned < totalWorkers - 2) {
    const ride = ordered[index % ordered.length];
    targets.set(ride.ride_id, (targets.get(ride.ride_id) || ride.floor) + 1);
    assigned += 1;
    index += 1;
  }
  return { targets, rides };
}

function makeMoves(state, memory) {
  const { targets, rides } = targetPlan(state);
  const rideMap = byId(state.rides);
  const desired = rides.map((ride) => ({
    ride_id: ride.ride_id,
    score: ride.score,
    active: ride.active_workers,
    inbound: ride.inbound_workers,
    target: targets.get(ride.ride_id) || 0,
  }));
  const deficits = desired
    .map((ride) => ({ ...ride, need: ride.target - ride.active - ride.inbound }))
    .filter((ride) => ride.need > 0)
    .sort((a, b) => b.need - a.need || b.score - a.score);
  const surpluses = desired
    .map((ride) => {
      const keep = Math.max(1, Math.min(ride.target, ride.active));
      return { ...ride, give: ride.active - keep };
    })
    .filter((ride) => ride.give > 0)
    .sort((a, b) => b.give - a.give || a.score - b.score);

  const moves = [];
  let gateWorkers = state.workers_summary.at_gate;
  for (const ride of deficits) {
    if (gateWorkers <= 0) break;
    const count = Math.min(gateWorkers, ride.need);
    if (count <= 0) continue;
    moves.push({ from: "gate", to: ride.ride_id, count });
    gateWorkers -= count;
    ride.need -= count;
  }

  const shouldRebalance = state.turn_in_day % 12 === 0 || deficits.some((ride) => ride.need >= 3);
  if (!shouldRebalance) return moves.slice(0, state.rules.max_moves_per_turn);

  for (const need of deficits) {
    if (need.need <= 0) continue;
    for (const spare of surpluses) {
      if (spare.give <= 0 || need.need <= 0) continue;
      if (need.score < spare.score + 1.6) continue;
      const count = Math.min(spare.give, need.need);
      if (count <= 0) continue;
      moves.push({ from: spare.ride_id, to: need.ride_id, count });
      spare.give -= count;
      need.need -= count;
      if (moves.length >= state.rules.max_moves_per_turn) break;
    }
    if (moves.length >= state.rules.max_moves_per_turn) break;
  }

  memory.lastDay = state.day;
  return moves.slice(0, state.rules.max_moves_per_turn);
}

const memory = { lastDay: -1 };
let state = await getState();
while (state.status === "running") {
  const moves = makeMoves(structuredClone(state), memory);
  state = await act({ moves });
}
JS
