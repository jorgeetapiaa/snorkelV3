#!/usr/bin/env bash
set -euo pipefail

APP_DIR="${APP_DIR:-/app}"
mkdir -p "$APP_DIR"

cat > "$APP_DIR/solver3.mjs" <<'JS'
const baseUrl = process.argv[2] || process.env.TASK_BASE_URL;
if (!baseUrl) throw new Error("Usage: node /app/solver3.mjs <base_url>");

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

function buildGraph(state) {
  const g = new Map(state.nodes.map((node) => [node.id, []]));
  for (const edge of state.edges) {
    g.get(edge.from).push({ to: edge.to, turns: edge.turns });
    g.get(edge.to).push({ to: edge.from, turns: edge.turns });
  }
  return g;
}

function distanceAndHop(state, from, to) {
  if (from === to) return { distance: 0, hop: null };
  const graph = buildGraph(state);
  const open = [{ node: from, cost: 0 }];
  const prev = new Map([[from, null]]);
  const best = new Map([[from, 0]]);
  while (open.length) {
    open.sort((a, b) => a.cost - b.cost);
    const current = open.shift();
    if (current.node === to) break;
    for (const edge of graph.get(current.node) || []) {
      const cost = current.cost + edge.turns;
      if (cost >= (best.get(edge.to) ?? Infinity)) continue;
      best.set(edge.to, cost);
      prev.set(edge.to, current.node);
      open.push({ node: edge.to, cost });
    }
  }
  if (!best.has(to)) return { distance: Infinity, hop: null };
  let walk = to;
  while (prev.get(walk) !== from) walk = prev.get(walk);
  return { distance: best.get(to), hop: walk };
}

function atNodeCargo(state, node, type) {
  return state.cargo.find((cargo) => cargo.type === type && cargo.location.kind === "node" && cargo.location.node_id === node);
}

function allAtNode(state, node, type) {
  return state.cargo.filter((cargo) => cargo.type === type && cargo.location.kind === "node" && cargo.location.node_id === node);
}

function carried(state, boat) {
  return boat.cargo.map((id) => state.cargo.find((cargo) => cargo.id === id)).filter(Boolean);
}

function qualityEstimate(bridge) {
  return bridge.last_inspection ? bridge.last_inspection.quality - Math.floor(bridge.last_inspection.age / 5) : null;
}

function needScore(state, bridge) {
  const q = qualityEstimate(bridge);
  const region = state.regions.find((entry) => entry.id === bridge.region_id);
  const hiddenPressure = q == null ? 58 : 0;
  const healthPressure = q == null ? Math.max(0, 78 - (region?.aggregate_health ?? 65)) : Math.max(0, 92 - q);
  const crewPressure = !bridge.crew_ids.length && !bridge.active_repair ? 40 : -18 * bridge.crew_ids.length;
  const materialPressure = bridge.material_count < 2 && !bridge.active_repair ? 22 : -10 * Math.min(bridge.material_count, 4);
  const activeBonus = bridge.active_repair ? -70 : 0;
  const warning = region?.warning === "critical" ? 40 : region?.warning === "poor" ? 22 : region?.warning === "fair" ? 8 : 0;
  return hiddenPressure + healthPressure + crewPressure + materialPressure + activeBonus + warning;
}

function chooseTargetBridge(state, boat, claimed) {
  let best = null;
  for (const bridge of state.bridges) {
    const route = distanceAndHop(state, boat.node_id, bridge.node_id).distance;
    const score = needScore(state, bridge) - route * 1.8 - (claimed.has(bridge.id) ? 95 : 0);
    if (!best || score > best.score) best = { bridge, score };
  }
  return best.bridge;
}

function recoveryCargo(state, boatNode) {
  const bridge = state.bridges.find((entry) => entry.node_id === boatNode);
  if (!bridge || bridge.active_repair) return null;
  const q = qualityEstimate(bridge);
  if (q == null || q < 86) return null;
  return atNodeCargo(state, boatNode, "crew") || atNodeCargo(state, boatNode, "inspector");
}

const targets = new Map();

function chooseLoad(state, target, onBoat = []) {
  const hasInspector = onBoat.some((item) => item.type === "inspector");
  const hasCrew = onBoat.some((item) => item.type === "crew");
  const materialOnBoat = onBoat.filter((item) => item.type === "material").length;
  if (!target.last_inspection && !hasInspector) {
    const inspector = atNodeCargo(state, "depot", "inspector");
    if (inspector) return inspector;
  }
  if (!target.crew_ids.length && !target.active_repair && !hasCrew) {
    const crew = atNodeCargo(state, "depot", "crew");
    if (crew) return crew;
  }
  if (target.material_count + materialOnBoat < 3 || (!target.active_repair && materialOnBoat < 2)) {
    const material = atNodeCargo(state, "depot", "material");
    if (material) return material;
  }
  return null;
}

function actionForBoat(state, boat, claimed) {
  if (boat.destination) return { boat_id: boat.id, type: "wait" };
  const cargo = carried(state, boat);
  if (cargo.length) {
    if (boat.node_id === "depot" && targets.get(boat.id) === "depot") {
      return { boat_id: boat.id, type: "unload", cargo_id: cargo[0].id };
    }
    if (boat.node_id === "depot" && cargo.length < boat.capacity) {
      const target = state.bridges.find((bridge) => bridge.node_id === targets.get(boat.id)) || chooseTargetBridge(state, boat, claimed);
      const load = chooseLoad(state, target, cargo);
      if (load) return { boat_id: boat.id, type: "load", cargo_id: load.id };
    }
    if (targets.get(boat.id) !== "depot" && boat.node_id === targets.get(boat.id)) {
      const material = cargo.find((item) => item.type === "material");
      const other = cargo.find((item) => item.type !== "material");
      return { boat_id: boat.id, type: "unload", cargo_id: (other || material).id };
    }
    const targetNode = targets.get(boat.id) || chooseTargetBridge(state, boat, claimed).node_id;
    const { hop } = distanceAndHop(state, boat.node_id, targetNode);
    return { boat_id: boat.id, type: "sail", to: hop || boat.node_id };
  }
  if (boat.node_id !== "depot") {
    const pickup = recoveryCargo(state, boat.node_id);
    if (pickup) {
      targets.set(boat.id, "depot");
      return { boat_id: boat.id, type: "load", cargo_id: pickup.id };
    }
    const { hop } = distanceAndHop(state, boat.node_id, "depot");
    return { boat_id: boat.id, type: "sail", to: hop || boat.node_id };
  }
  const target = chooseTargetBridge(state, boat, claimed);
  claimed.add(target.id);
  targets.set(boat.id, target.node_id);
  const load = chooseLoad(state, target, []);
  if (load) return { boat_id: boat.id, type: "load", cargo_id: load.id };
  const richBridge = state.bridges
    .filter((bridge) => allAtNode(state, bridge.node_id, "crew").length && !bridge.active_repair)
    .sort((a, b) => (qualityEstimate(b) ?? 0) - (qualityEstimate(a) ?? 0))[0];
  if (richBridge) {
    const { hop } = distanceAndHop(state, boat.node_id, richBridge.node_id);
    return { boat_id: boat.id, type: "sail", to: hop || boat.node_id };
  }
  return { boat_id: boat.id, type: "wait" };
}

let state = await getState();
if (state.level !== 3) throw new Error(`solver3.mjs expected level 3, got ${state.level}`);
while (state.status === "running") {
  const claimed = new Set();
  for (const targetNode of targets.values()) {
    const bridge = state.bridges.find((entry) => entry.node_id === targetNode);
    if (bridge) claimed.add(bridge.id);
  }
  state = await act({ actions: state.boats.map((boat) => actionForBoat(state, boat, claimed)) });
}
console.log(`Bridge Repair level ${state.level} score=${state.score} repairs=${state.ledger.completed_repairs}`);
JS
