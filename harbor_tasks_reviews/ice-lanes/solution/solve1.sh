#!/usr/bin/env bash
set -euo pipefail

APP_DIR="${APP_DIR:-/app}"
mkdir -p "$APP_DIR"

cat > "$APP_DIR/solver.mjs" <<'JS'
const baseUrl = process.argv[2] || process.env.TASK_BASE_URL;
if (!baseUrl) {
  console.error("Usage: node /app/solver.mjs <base_url>");
  process.exit(1);
}

async function getState() {
  const res = await fetch(`${baseUrl}/state`);
  if (!res.ok) throw new Error(`GET /state ${res.status}: ${await res.text()}`);
  return res.json();
}

async function act(body) {
  const res = await fetch(`${baseUrl}/act`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body)
  });
  if (!res.ok) throw new Error(`POST /act ${res.status}: ${await res.text()}`);
  return res.json();
}

const DIRS = {
  N: { dx: 0, dy: -1 },
  E: { dx: 1, dy: 0 },
  S: { dx: 0, dy: 1 },
  W: { dx: -1, dy: 0 }
};

const OPP = { N: "S", S: "N", E: "W", W: "E" };

function key(x, y) {
  return `${x},${y}`;
}

function dirBetween(a, b) {
  for (const [dir, d] of Object.entries(DIRS)) {
    if (a.x + d.dx === b.x && a.y + d.dy === b.y) return dir;
  }
  return null;
}

function buildMaps(state) {
  const cells = new Map();
  for (const cell of state.known_cells || []) cells.set(key(cell.x, cell.y), cell.type);
  const mined = new Set((state.mined_cells || []).map((cell) => key(cell.x, cell.y)));
  const depleted = new Set((state.depleted_cells || []).map((cell) => key(cell.x, cell.y)));
  const outputs = new Map((state.mine_outputs || []).map((cell) => [key(cell.x, cell.y), cell.count]));
  return { cells, mined, depleted, outputs };
}

function cellAt(maps, x, y) {
  return maps.cells.get(key(x, y));
}

function minedAt(maps, x, y) {
  return maps.mined.has(key(x, y));
}

function neighbors(pos) {
  return Object.entries(DIRS).map(([dir, d]) => ({ dir, x: pos.x + d.dx, y: pos.y + d.dy }));
}

function isKnownWalkableLand(maps, x, y) {
  const type = cellAt(maps, x, y);
  return type === "HUB" || (type === "GLACIER" && !minedAt(maps, x, y));
}

function validMineTarget(maps, state, x, y) {
  if (cellAt(maps, x, y) !== "GLACIER") return false;
  if (maps.depleted.has(key(x, y))) return false;
  if (x <= 0 || y <= 0 || x >= state.rules.width - 1 || y >= state.rules.height - 1) return false;
  for (let dy = -1; dy <= 1; dy += 1) {
    for (let dx = -1; dx <= 1; dx += 1) {
      if (dx || dy) {
        const t = cellAt(maps, x + dx, y + dy);
        if (t === "WATER") return false;
      }
    }
  }
  return true;
}

function harvestSites(state, maps) {
  const rows = [];
  for (const cell of state.known_cells || []) {
    if (!isKnownWalkableLand(maps, cell.x, cell.y) || cell.type !== "GLACIER") continue;
    const water = neighbors(cell).filter((n) => cellAt(maps, n.x, n.y) === "WATER");
    if (!water.length) continue;
    const targets = neighbors(cell).filter((n) => validMineTarget(maps, state, n.x, n.y));
    for (const landing of water) {
      for (const target of targets) rows.push({ stand: { x: cell.x, y: cell.y }, water: { x: landing.x, y: landing.y }, mineDir: target.dir });
    }
  }
  return rows;
}

function nearestHubWater(state, float) {
  const ring = [];
  const hubRadius = state.rules.hub_radius || 1;
  const r = hubRadius + 1;
  for (let x = state.hub.x - hubRadius; x <= state.hub.x + hubRadius; x += 1) {
    ring.push({ x, y: state.hub.y - r }, { x, y: state.hub.y + r });
  }
  for (let y = state.hub.y - hubRadius; y <= state.hub.y + hubRadius; y += 1) {
    ring.push({ x: state.hub.x - r, y }, { x: state.hub.x + r, y });
  }
  const occupied = new Set(state.floats.filter((row) => row.id !== float.id).map((row) => key(row.x, row.y)));
  const openRing = ring.filter((spot) => !occupied.has(key(spot.x, spot.y)));
  const all = openRing.length ? openRing : ring;
  return all.reduce((best, p) => Math.abs(p.x - float.x) + Math.abs(p.y - float.y) < Math.abs(best.x - float.x) + Math.abs(best.y - float.y) ? p : best, all[0]);
}

function rowToward(worker, float, target) {
  if (float.x === target.x && float.y === target.y) {
    if (float.vx > 0) return { worker_id: worker.id, action: "ROW", dir: "W" };
    if (float.vx < 0) return { worker_id: worker.id, action: "ROW", dir: "E" };
    if (float.vy > 0) return { worker_id: worker.id, action: "ROW", dir: "N" };
    if (float.vy < 0) return { worker_id: worker.id, action: "ROW", dir: "S" };
    return { worker_id: worker.id, action: "WAIT" };
  }
  if (float.vx !== 0) {
    const want = Math.sign(target.x - float.x);
    if (want === Math.sign(float.vx) && Math.abs(target.x - float.x) > 0) return { worker_id: worker.id, action: "WAIT" };
    return { worker_id: worker.id, action: "ROW", dir: float.vx > 0 ? "W" : "E" };
  }
  if (float.vy !== 0) {
    const want = Math.sign(target.y - float.y);
    if (want === Math.sign(float.vy) && Math.abs(target.y - float.y) > 0) return { worker_id: worker.id, action: "WAIT" };
    return { worker_id: worker.id, action: "ROW", dir: float.vy > 0 ? "N" : "S" };
  }
  if (float.x !== target.x) return { worker_id: worker.id, action: "ROW", dir: target.x > float.x ? "E" : "W" };
  if (float.y !== target.y) return { worker_id: worker.id, action: "ROW", dir: target.y > float.y ? "S" : "N" };
  return { worker_id: worker.id, action: "WAIT" };
}

function chooseSite(state, maps, float) {
  const sites = harvestSites(state, maps);
  if (!sites.length) return null;
  return sites.reduce((best, site) => {
    const d = Math.abs(site.water.x - float.x) + Math.abs(site.water.y - float.y);
    const bd = Math.abs(best.water.x - float.x) + Math.abs(best.water.y - float.y);
    return d < bd ? site : best;
  }, sites[0]);
}

function landAction(state, maps, worker, float) {
  if (worker.busy) return { worker_id: worker.id, action: "WAIT" };
  const here = { x: worker.x, y: worker.y };
  if (cellAt(maps, here.x, here.y) === "HUB") {
    const adj = neighbors(here).find((n) => n.x === float.x && n.y === float.y);
    if (adj && float.cargo > 0) return { worker_id: worker.id, action: "UNLOAD", dir: adj.dir };
    if (adj) return { worker_id: worker.id, action: "BOARD", dir: adj.dir };
    return { worker_id: worker.id, action: "WAIT" };
  }
  const adjFloat = neighbors(here).find((n) => n.x === float.x && n.y === float.y);
  if (worker.carrying > 0) {
    if (adjFloat) return { worker_id: worker.id, action: "LOAD", dir: adjFloat.dir };
    return { worker_id: worker.id, action: "WAIT" };
  }
  if (float.cargo >= float.capacity || (state.turn_limit - state.turn < 60 && float.cargo > 0)) {
    if (adjFloat) return { worker_id: worker.id, action: "BOARD", dir: adjFloat.dir };
    return { worker_id: worker.id, action: "WAIT" };
  }
  const target = neighbors(here).find((n) => validMineTarget(maps, state, n.x, n.y));
  if (target) return { worker_id: worker.id, action: "MINE", dir: target.dir };
  if (adjFloat) return { worker_id: worker.id, action: "BOARD", dir: adjFloat.dir };
  return { worker_id: worker.id, action: "WAIT" };
}

function workerAction(state, maps, worker) {
  const float = state.floats.find((row) => row.id === (worker.boarded_float_id || `f${worker.id.slice(1)}`));
  if (!float) return { worker_id: worker.id, action: "WAIT" };
  if (!worker.boarded_float_id) return landAction(state, maps, worker, float);

  const unloading = float.cargo >= float.capacity || (state.turn_limit - state.turn < 60 && float.cargo > 0);
  if (unloading) {
    const target = nearestHubWater(state, float);
    if (float.x !== target.x || float.y !== target.y || float.vx || float.vy) return rowToward(worker, float, target);
    const hubRadius = state.rules.hub_radius || 1;
    const hub = neighbors(float).find((n) => n.x >= state.hub.x - hubRadius && n.x <= state.hub.x + hubRadius && n.y >= state.hub.y - hubRadius && n.y <= state.hub.y + hubRadius);
    return hub ? { worker_id: worker.id, action: "UNBOARD", dir: hub.dir } : { worker_id: worker.id, action: "WAIT" };
  }

  const site = chooseSite(state, maps, float);
  if (!site) return { worker_id: worker.id, action: "WAIT" };
  if (float.x !== site.water.x || float.y !== site.water.y || float.vx || float.vy) return rowToward(worker, float, site.water);
  const dir = dirBetween(float, site.stand);
  return dir ? { worker_id: worker.id, action: "UNBOARD", dir } : { worker_id: worker.id, action: "WAIT" };
}

const MAX_SUPPORTED_LEVEL = 1;
let state = await getState();
if (state.level > MAX_SUPPORTED_LEVEL) throw new Error(`starter solver supports level ${MAX_SUPPORTED_LEVEL}, got ${state.level}`);

while (state.status === "running") {
  const maps = buildMaps(state);
  const actions = state.workers.map((worker) => workerAction(state, maps, worker));
  state = await act({ actions });
}
console.log(`Ice Lanes level ${state.level} score=${state.score} delivered=${state.ledger.delivered}`);
JS

if [ "$APP_DIR" != "/app" ]; then
  APP_DIR="$APP_DIR" node --input-type=module <<'JS'
import fs from "node:fs";
const path = `${process.env.APP_DIR}/solver.mjs`;
let text = fs.readFileSync(path, "utf8");
text = text.replaceAll("/app/solver.mjs", `${process.env.APP_DIR}/solver.mjs`);
fs.writeFileSync(path, text);
JS
fi
