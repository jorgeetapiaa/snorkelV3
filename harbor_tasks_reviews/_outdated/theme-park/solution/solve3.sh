#!/usr/bin/env bash
set -euo pipefail

APP_DIR="${APP_DIR:-/app}"
cat > "${APP_DIR}/solver3.mjs" <<'JS'
import process from "node:process";

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

function normBaseUrl(s) {
  if (!s) return null;
  return s.endsWith("/") ? s.slice(0, -1) : s;
}

async function getJSON(url) {
  const res = await fetch(url, { method: "GET" });
  if (!res.ok) throw new Error(`GET ${url} failed: ${res.status}`);
  return await res.json();
}

async function postJSON(url, body) {
  const res = await fetch(url, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify(body ?? {}),
  });
  if (!res.ok) throw new Error(`POST ${url} failed: ${res.status}`);
  return await res.json();
}

function clampInt(n, lo, hi) {
  n = Math.floor(n);
  if (n < lo) return lo;
  if (n > hi) return hi;
  return n;
}

function computeTargets(state) {
  const rides = state.rides.slice();
  const totalWorkers = state.workers_summary.total;
  const minPerRide = 1;

  const base = new Map(rides.map((r) => [r.ride_id, minPerRide]));
  let remaining = Math.max(0, totalWorkers - minPerRide * rides.length);

  const weights = rides.map((r) => {
    const pop = 1 / Math.max(1, r.popularity_rank);
    const q = Math.max(0, r.queue_size);
    const qd = Math.max(0, r.queue_delta);
    const w = pop * 2.2 + q * 0.22 + qd * 0.75;
    return { id: r.ride_id, w };
  });
  const sumW = weights.reduce((s, x) => s + x.w, 0) || 1;

  for (const { id, w } of weights) {
    const add = clampInt((remaining * w) / sumW, 0, remaining);
    base.set(id, (base.get(id) || 0) + add);
  }

  // Fix rounding: distribute leftover one-by-one to highest weights.
  let used = 0;
  for (const v of base.values()) used += v;
  let left = Math.max(0, totalWorkers - used);
  weights.sort((a, b) => b.w - a.w);
  for (let i = 0; i < left; i++) {
    const id = weights[i % weights.length].id;
    base.set(id, (base.get(id) || 0) + 1);
  }
  return base;
}

function buildMoves(state, targets) {
  const limit = state.rules.max_moves_per_turn;
  const rides = state.rides.map((r) => r.ride_id);

  const stationedByRide = new Map(rides.map((id) => [id, 0]));
  for (const r of state.rides) stationedByRide.set(r.ride_id, r.active_workers);

  const gateAvail = state.workers_summary.at_gate;

  const deficit = rides
    .map((id) => ({
      id,
      need: Math.max(0, (targets.get(id) || 0) - (stationedByRide.get(id) || 0) - (state.rides.find((r) => r.ride_id === id)?.inbound_workers || 0)),
    }))
    .filter((x) => x.need > 0)
    .sort((a, b) => b.need - a.need);

  const surplus = rides
    .map((id) => ({
      id,
      extra: Math.max(0, (stationedByRide.get(id) || 0) - (targets.get(id) || 0)),
    }))
    .filter((x) => x.extra > 0)
    .sort((a, b) => b.extra - a.extra);

  const moves = [];
  let movesLeft = limit;

  // First: send from gate.
  let gateLeft = gateAvail;
  for (const d of deficit) {
    if (movesLeft <= 0 || gateLeft <= 0) break;
    const send = Math.min(d.need, gateLeft);
    if (send > 0) {
      moves.push({ from: "gate", to: d.id, count: send });
      movesLeft -= 1;
      gateLeft -= send;
      d.need -= send;
    }
  }

  // Then: rebalance from surplus rides.
  let si = 0;
  for (const d of deficit) {
    while (d.need > 0 && movesLeft > 0 && si < surplus.length) {
      const s = surplus[si];
      if (s.extra <= 0) {
        si += 1;
        continue;
      }
      const send = Math.min(d.need, s.extra);
      moves.push({ from: s.id, to: d.id, count: send });
      movesLeft -= 1;
      s.extra -= send;
      d.need -= send;
    }
    if (movesLeft <= 0) break;
  }

  return moves;
}

async function main() {
  const baseUrl = normBaseUrl(process.argv[2]);
  if (!baseUrl) {
    console.error("usage: node /app/solver.mjs <base_url>");
    process.exit(2);
  }

  while (true) {
    const state = await getJSON(`${baseUrl}/state`);
    if (state.status === "complete") {
      console.log(JSON.stringify({ done: true, score: state.score, end_reason: state.end_reason }));
      return;
    }

    const targets = computeTargets(state);

    // At the start of each day, do a big dispatch from gate.
    // Otherwise, only rebalance if queues are growing.
    const pressure = state.rides.reduce((s, r) => s + Math.max(0, r.queue_delta), 0);
    const doRebalance = state.turn_in_day === 0 || pressure >= Math.max(3, state.rides.length / 2);

    const moves = doRebalance ? buildMoves(state, targets) : [];
    await postJSON(`${baseUrl}/act`, { moves });

    // Tiny backoff to be nice to the server.
    await sleep(5);
  }
}

await main();
JS
