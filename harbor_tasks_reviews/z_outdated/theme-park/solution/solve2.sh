#!/usr/bin/env bash
set -euo pipefail

APP_DIR="${APP_DIR:-/app}"
cat > "${APP_DIR}/solver2.mjs" <<'JS'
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

function timeWeights(style, progress) {
  if (style === "family") return progress < 0.3 ? 1.15 : progress < 0.65 ? 1.02 : 0.88;
  if (style === "water") return progress > 0.28 && progress < 0.74 ? 1.18 : 0.92;
  if (style === "thrill") return progress > 0.42 ? 1.18 : 0.95;
  return progress > 0.45 ? 1.06 : 0.98;
}

function ensureRideMemory(memory, state) {
  for (const ride of state.rides) {
    if (!memory.rideStats.has(ride.ride_id)) {
      memory.rideStats.set(ride.ride_id, {
        pressureEma: 0,
        completionEma: 0,
        prevCompleted: 0,
      });
    }
  }
}

function updateRideMemory(memory, state) {
  ensureRideMemory(memory, state);
  for (const ride of state.rides) {
    const stat = memory.rideStats.get(ride.ride_id);
    const completedDelta = Math.max(0, ride.completed_today - stat.prevCompleted);
    const pressure = ride.queue_size / Math.max(1, ride.throughput_estimate || ride.base_rate);
    const queueRisk = Math.max(0, ride.queue_size - (ride.active_workers + ride.inbound_workers) * 3.4);
    stat.pressureEma = stat.pressureEma * 0.74 + (pressure + queueRisk * 0.18) * 0.26;
    stat.completionEma = stat.completionEma * 0.78 + completedDelta * 0.22;
    stat.prevCompleted = ride.completed_today;
  }
}

function ridePlan(state, memory) {
  updateRideMemory(memory, state);
  const totalWorkers = state.workers_summary.total;
  const progress = state.turn_in_day / Math.max(1, state.turns_per_day - 1);
  const rides = state.rides.slice().map((ride) => {
    const popularity = (state.rides.length - ride.popularity_rank + 1) / state.rides.length;
    const distance = Math.abs(ride.x - state.gate.x) + Math.abs(ride.y - state.gate.y);
    const stat = memory.rideStats.get(ride.ride_id);
    const floor = popularity > 0.72 ? 2 : ride.base_rate >= 4 ? 2 : 1;
    const score =
      popularity * 7.1 +
      (ride.quality / 100) * 3.7 +
      ride.base_rate * 1.15 +
      stat.pressureEma * 2.0 +
      stat.completionEma * 0.9 +
      Math.max(0, ride.queue_size - ride.active_workers * 3.2) * 0.14 +
      timeWeights(ride.style, progress) * 1.8 -
      distance * 0.045;
    return { ...ride, floor, score };
  });
  const reserve = progress < 0.16 ? 5 : progress < 0.3 ? 3 : 1;
  const floors = rides.reduce((sum, ride) => sum + ride.floor, 0);
  let extra = Math.max(0, totalWorkers - floors - reserve);
  const scoreTotal = rides.reduce((sum, ride) => sum + Math.max(0.5, ride.score), 0) || 1;
  const targets = new Map();
  for (const ride of rides) {
    const add = Math.floor((Math.max(0.5, ride.score) / scoreTotal) * extra);
    targets.set(ride.ride_id, ride.floor + add);
  }
  let assigned = [...targets.values()].reduce((sum, value) => sum + value, 0);
  const ordered = rides.slice().sort((a, b) => b.score - a.score);
  let index = 0;
  while (assigned < totalWorkers - reserve) {
    const ride = ordered[index % ordered.length];
    targets.set(ride.ride_id, (targets.get(ride.ride_id) || ride.floor) + 1);
    assigned += 1;
    index += 1;
  }
  return { rides, targets };
}

function makeMoves(state, memory) {
  const { rides, targets } = ridePlan(state, memory);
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

  const rebalanceTrigger =
    state.turn_in_day % 10 === 0 ||
    deficits.some((ride) => ride.need >= 3) ||
    rides.some((ride) => ride.queue_size > Math.max(8, ride.active_workers * 5));
  if (!rebalanceTrigger) return moves.slice(0, state.rules.max_moves_per_turn);

  for (const need of deficits) {
    if (need.need <= 0) continue;
    for (const spare of surpluses) {
      if (spare.give <= 0 || need.need <= 0) continue;
      if (need.score < spare.score + 1.0) continue;
      const count = Math.min(spare.give, need.need, need.need >= 4 ? 3 : 2);
      if (count <= 0) continue;
      moves.push({ from: spare.ride_id, to: need.ride_id, count });
      spare.give -= count;
      need.need -= count;
      if (moves.length >= state.rules.max_moves_per_turn) break;
    }
    if (moves.length >= state.rules.max_moves_per_turn) break;
  }

  return moves.slice(0, state.rules.max_moves_per_turn);
}

const memory = {
  rideStats: new Map(),
};

let state = await getState();
while (state.status === "running") {
  const moves = makeMoves(structuredClone(state), memory);
  state = await act({ moves });
}
JS
