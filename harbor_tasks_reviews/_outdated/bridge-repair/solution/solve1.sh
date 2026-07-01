#!/usr/bin/env bash
set -euo pipefail

APP_DIR="${APP_DIR:-/app}"
mkdir -p "$APP_DIR"

cat > "$APP_DIR/solver.mjs" <<'JS'
const baseUrl = process.argv[2] || process.env.TASK_BASE_URL;
if (!baseUrl) throw new Error("Usage: node /app/solver.mjs <base_url>");

async function request(method, path, payload) {
  const options = { method, headers: {} };
  if (payload !== undefined) {
    options.headers["content-type"] = "application/json";
    options.body = JSON.stringify(payload);
  }
  const response = await fetch(`${baseUrl}${path}`, options);
  const text = await response.text();
  if (!response.ok) throw new Error(`${method} ${path} failed ${response.status}: ${text}`);
  return JSON.parse(text);
}

const getState = () => request("GET", "/state");
const act = (payload) => request("POST", "/act", payload);

function graph(state) {
  const g = new Map(state.nodes.map((node) => [node.id, []]));
  for (const edge of state.edges) {
    g.get(edge.from).push(edge.to);
    g.get(edge.to).push(edge.from);
  }
  return g;
}

function nextHop(state, from, to) {
  if (from === to) return null;
  const g = graph(state);
  const queue = [from];
  const prev = new Map([[from, null]]);
  for (let i = 0; i < queue.length; i += 1) {
    for (const n of g.get(queue[i]) || []) {
      if (prev.has(n)) continue;
      prev.set(n, queue[i]);
      if (n === to) {
        let walk = n;
        while (prev.get(walk) !== from) walk = prev.get(walk);
        return walk;
      }
      queue.push(n);
    }
  }
  return null;
}

function atNodeCargo(state, node, type) {
  return state.cargo.find((cargo) => cargo.type === type && cargo.location.kind === "node" && cargo.location.node_id === node);
}

function cargoOnBoat(state, boat, type = null) {
  return boat.cargo.map((id) => state.cargo.find((cargo) => cargo.id === id)).filter((cargo) => cargo && (!type || cargo.type === type));
}

function estimateQuality(state, bridge) {
  if (bridge.last_inspection) {
    return bridge.last_inspection.quality - Math.floor(bridge.last_inspection.age / Math.max(1, state.rules.decay_every || 7));
  }
  const region = state.regions.find((r) => r.id === bridge.region_id);
  return region?.aggregate_health ?? 55;
}

function chooseBridge(state) {
  return [...state.bridges].sort((a, b) => {
    const qa = estimateQuality(state, a);
    const qb = estimateQuality(state, b);
    const needA =
      (a.last_inspection ? 0 : 38) +
      (a.crew_ids.length || a.active_repair ? 0 : 24) +
      (a.active_repair ? -35 : 0) +
      (a.material_count > 0 ? -12 : 0) +
      Math.max(0, 80 - qa);
    const needB =
      (b.last_inspection ? 0 : 38) +
      (b.crew_ids.length || b.active_repair ? 0 : 24) +
      (b.active_repair ? -35 : 0) +
      (b.material_count > 0 ? -12 : 0) +
      Math.max(0, 80 - qb);
    return needB - needA;
  })[0];
}

const boatTargets = new Map();

function actionForBoat(state, boat) {
  if (boat.destination) return { boat_id: boat.id, type: "wait" };
  const carried = cargoOnBoat(state, boat);
  if (carried.length) {
    if (boat.node_id === "depot" && carried.length < boat.capacity) {
      const target = state.bridges.find((bridge) => bridge.node_id === boatTargets.get(boat.id)) || chooseBridge(state);
      if (!target.crew_ids.length && !target.active_repair && !carried.some((cargo) => cargo.type === "crew")) {
        const crew = atNodeCargo(state, "depot", "crew");
        if (crew) return { boat_id: boat.id, type: "load", cargo_id: crew.id };
      }
      const material = atNodeCargo(state, "depot", "material");
      if (material) return { boat_id: boat.id, type: "load", cargo_id: material.id };
    }
    if (state.bridges.some((bridge) => bridge.node_id === boat.node_id)) {
      return { boat_id: boat.id, type: "unload", cargo_id: carried[0].id };
    }
    const target = boatTargets.get(boat.id) || chooseBridge(state).node_id;
    boatTargets.set(boat.id, target);
    return { boat_id: boat.id, type: "sail", to: nextHop(state, boat.node_id, target) || boat.node_id };
  }
  const target = chooseBridge(state);
  boatTargets.set(boat.id, target.node_id);
  if (boat.node_id !== "depot") {
    return { boat_id: boat.id, type: "sail", to: nextHop(state, boat.node_id, "depot") || boat.node_id };
  }
  if (!target.last_inspection) {
    const inspector = atNodeCargo(state, "depot", "inspector");
    if (inspector) return { boat_id: boat.id, type: "load", cargo_id: inspector.id };
  }
  if (!target.crew_ids.length && !target.active_repair) {
    const crew = atNodeCargo(state, "depot", "crew");
    if (crew) return { boat_id: boat.id, type: "load", cargo_id: crew.id };
  }
  const material = atNodeCargo(state, "depot", "material");
  if (material) return { boat_id: boat.id, type: "load", cargo_id: material.id };
  return { boat_id: boat.id, type: "wait" };
}

let state = await getState();
if (state.level !== 1) throw new Error(`solver.mjs expected level 1, got ${state.level}`);
while (state.status === "running") {
  state = await act({ actions: state.boats.map((boat) => actionForBoat(state, boat)) });
}
console.log(`Bridge Repair level ${state.level} score=${state.score} repairs=${state.ledger.completed_repairs}`);
JS
