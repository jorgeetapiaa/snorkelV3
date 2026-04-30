#!/usr/bin/env bash
set -euo pipefail

APP_DIR="${APP_DIR:-/app}"
mkdir -p "$APP_DIR"

cat > "$APP_DIR/solver2.mjs" <<'JS'
const baseUrl = process.argv[2] || process.env.TASK_BASE_URL;
if (!baseUrl) throw new Error("Usage: node /app/solver2.mjs <base_url>");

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
    g.get(edge.from).push({ to: edge.to, turns: edge.turns });
    g.get(edge.to).push({ to: edge.from, turns: edge.turns });
  }
  return g;
}

function nextHop(state, from, to) {
  if (from === to) return null;
  const g = graph(state);
  const queue = [{ node: from, cost: 0 }];
  const prev = new Map([[from, null]]);
  const best = new Map([[from, 0]]);
  while (queue.length) {
    queue.sort((a, b) => a.cost - b.cost);
    const current = queue.shift();
    if (current.node === to) break;
    for (const edge of g.get(current.node) || []) {
      const cost = current.cost + edge.turns;
      if (cost >= (best.get(edge.to) ?? Infinity)) continue;
      best.set(edge.to, cost);
      prev.set(edge.to, current.node);
      queue.push({ node: edge.to, cost });
    }
  }
  if (!prev.has(to)) return null;
  let walk = to;
  while (prev.get(walk) !== from) walk = prev.get(walk);
  return walk;
}

function atNodeCargo(state, node, type) {
  return state.cargo.find((cargo) => cargo.type === type && cargo.location.kind === "node" && cargo.location.node_id === node);
}

function cargosOnBoat(state, boat) {
  return boat.cargo.map((id) => state.cargo.find((cargo) => cargo.id === id)).filter(Boolean);
}

function estimateQuality(bridge) {
  return bridge.last_inspection ? bridge.last_inspection.quality - Math.floor(bridge.last_inspection.age / 6) : null;
}

function bridgeNeed(state, bridge) {
  const region = state.regions.find((entry) => entry.id === bridge.region_id);
  const q = estimateQuality(bridge);
  return (
    (q == null ? 50 : Math.max(0, 88 - q)) +
    (region?.warning === "critical" ? 35 : region?.warning === "poor" ? 20 : 0) +
    (!bridge.crew_ids.length && !bridge.active_repair ? 30 : 0) +
    (bridge.material_count === 0 && !bridge.active_repair ? 14 : -10) +
    (bridge.active_repair ? -45 : 0)
  );
}

function chooseBridge(state, claimed) {
  return [...state.bridges]
    .filter((bridge) => !claimed.has(bridge.id))
    .sort((a, b) => bridgeNeed(state, b) - bridgeNeed(state, a))[0] || state.bridges[0];
}

const boatTargets = new Map();

function usefulPickupAtBridge(state, boatNode) {
  const bridge = state.bridges.find((entry) => entry.node_id === boatNode);
  if (!bridge) return null;
  if (bridge.last_inspection && estimateQuality(bridge) >= 85 && !bridge.active_repair) {
    const crew = atNodeCargo(state, boatNode, "crew");
    if (crew) return crew;
    const inspector = atNodeCargo(state, boatNode, "inspector");
    if (inspector) return inspector;
  }
  return null;
}

function actionForBoat(state, boat, claimed) {
  if (boat.destination) return { boat_id: boat.id, type: "wait" };
  const carried = cargosOnBoat(state, boat);
  if (carried.length) {
    if (boat.node_id === "depot" && boatTargets.get(boat.id) === "depot") {
      return { boat_id: boat.id, type: "unload", cargo_id: carried[0].id };
    }
    if (boat.node_id === "depot" && carried.length < boat.capacity) {
      const target = state.bridges.find((bridge) => bridge.node_id === boatTargets.get(boat.id)) || chooseBridge(state, claimed);
      if (!target.last_inspection && !carried.some((cargo) => cargo.type === "inspector")) {
        const inspector = atNodeCargo(state, "depot", "inspector");
        if (inspector) return { boat_id: boat.id, type: "load", cargo_id: inspector.id };
      }
      if (!target.crew_ids.length && !target.active_repair && !carried.some((cargo) => cargo.type === "crew")) {
        const crew = atNodeCargo(state, "depot", "crew");
        if (crew) return { boat_id: boat.id, type: "load", cargo_id: crew.id };
      }
      const material = atNodeCargo(state, "depot", "material");
      if (material) return { boat_id: boat.id, type: "load", cargo_id: material.id };
    }
    if (boatTargets.get(boat.id) !== "depot" && state.bridges.some((bridge) => bridge.node_id === boat.node_id)) {
      return { boat_id: boat.id, type: "unload", cargo_id: carried[0].id };
    }
    const target = boatTargets.get(boat.id) || chooseBridge(state, claimed).node_id;
    return { boat_id: boat.id, type: "sail", to: nextHop(state, boat.node_id, target) || boat.node_id };
  }
  if (boat.node_id !== "depot") {
    const pickup = usefulPickupAtBridge(state, boat.node_id);
    if (pickup) {
      boatTargets.set(boat.id, "depot");
      return { boat_id: boat.id, type: "load", cargo_id: pickup.id };
    }
    return { boat_id: boat.id, type: "sail", to: nextHop(state, boat.node_id, "depot") || boat.node_id };
  }
  const target = chooseBridge(state, claimed);
  claimed.add(target.id);
  boatTargets.set(boat.id, target.node_id);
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
if (state.level !== 2) throw new Error(`solver2.mjs expected level 2, got ${state.level}`);
while (state.status === "running") {
  const claimed = new Set();
  for (const targetNode of boatTargets.values()) {
    const bridge = state.bridges.find((entry) => entry.node_id === targetNode);
    if (bridge) claimed.add(bridge.id);
  }
  state = await act({ actions: state.boats.map((boat) => actionForBoat(state, boat, claimed)) });
}
console.log(`Bridge Repair level ${state.level} score=${state.score} repairs=${state.ledger.completed_repairs}`);
JS
