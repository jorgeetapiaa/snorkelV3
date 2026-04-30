#!/usr/bin/env bash
set -euo pipefail

bash "$(dirname "$0")/solve2.sh"

node --input-type=module <<'JS'
import fs from "node:fs";

const path = `${process.env.APP_DIR || "/app"}/solver.mjs`;
let text = fs.readFileSync(path, "utf8");

const replacements = [
  [
    `function harvestSites(state, maps) {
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
}`,
    `function bestMineDir(state, maps, x, y) {
  const targets = neighbors({ x, y }).filter((n) => validMineTarget(maps, state, n.x, n.y));
  if (!targets.length) return null;
  return targets.reduce((best, target) => {
    const score = maps.outputs.get(key(target.x, target.y)) || 0;
    const bestScore = maps.outputs.get(key(best.x, best.y)) || 0;
    return score < bestScore ? target : best;
  }, targets[0]);
}

function harvestSites(state, maps) {
  const rows = [];
  for (const cell of state.known_cells || []) {
    if (!isKnownWalkableLand(maps, cell.x, cell.y) || cell.type !== "GLACIER") continue;
    const water = neighbors(cell).filter((n) => cellAt(maps, n.x, n.y) === "WATER");
    if (!water.length) continue;
    const target = bestMineDir(state, maps, cell.x, cell.y);
    if (!target) continue;
    const freshness = maps.outputs.get(key(target.x, target.y)) || 0;
    for (const landing of water) rows.push({ stand: { x: cell.x, y: cell.y }, water: { x: landing.x, y: landing.y }, mineDir: target.dir, freshness });
  }
  return rows;
}`
  ],
  [
    `function chooseSite(state, maps, float, context) {`,
    `function shouldReturn(state, float) {
  const remaining = state.turn_limit - state.turn;
  const softCargo = state.level === 3 ? 4 : state.level === 2 ? 6 : float.capacity;
  const horizonReserve = state.level === 3 ? 700 : state.level === 2 ? 120 : 60;
  const returnFraction = state.level === 3 ? 0.62 : 0.55;
  return float.cargo >= float.capacity || (float.cargo >= softCargo && remaining < state.turn_limit * returnFraction) || (remaining < horizonReserve && float.cargo > 0);
}

function rowPath(state, maps, worker, float, target) {
  if (float.vx !== 0 || float.vy !== 0 || (float.x === target.x && float.y === target.y)) return rowToward(worker, float, target);
  if (cellAt(maps, target.x, target.y) !== "WATER") return rowToward(worker, float, target);
  const startKey = key(float.x, float.y);
  const targetKey = key(target.x, target.y);
  const queue = [{ x: float.x, y: float.y }];
  const prev = new Map([[startKey, null]]);
  const blockedFloats = new Set(state.floats.filter((row) => row.id !== float.id).map((row) => key(row.x, row.y)));
  for (let qi = 0; qi < queue.length; qi += 1) {
    const cur = queue[qi];
    if (key(cur.x, cur.y) === targetKey) break;
    for (const n of neighbors(cur)) {
      const nk = key(n.x, n.y);
      if (prev.has(nk) || blockedFloats.has(nk)) continue;
      if (nk !== targetKey && cellAt(maps, n.x, n.y) !== "WATER") continue;
      prev.set(nk, key(cur.x, cur.y));
      queue.push({ x: n.x, y: n.y });
    }
  }
  if (!prev.has(targetKey)) return rowToward(worker, float, target);
  let cursor = targetKey;
  let before = prev.get(cursor);
  while (before && before !== startKey) {
    cursor = before;
    before = prev.get(cursor);
  }
  const [x, y] = cursor.split(",").map(Number);
  return rowToward(worker, float, { x, y });
}

function chooseSite(state, maps, float, context) {`
  ],
  [
    `  const radius = state.level === 1 ? 9 : 18;`,
    `  const radius = state.level === 1 ? 9 : state.level === 2 ? 18 : 28;`
  ],
  [
    `  const best = sites.reduce((winner, site) => {
    const d = Math.abs(site.water.x - float.x) + Math.abs(site.water.y - float.y);
    const wd = Math.abs(winner.water.x - float.x) + Math.abs(winner.water.y - float.y);
    return d < wd ? site : winner;
  }, sites[0]);`,
    `  const best = sites.reduce((winner, site) => {
    const d = Math.abs(site.water.x - float.x) + Math.abs(site.water.y - float.y) + site.freshness * 3;
    const wd = Math.abs(winner.water.x - float.x) + Math.abs(winner.water.y - float.y) + winner.freshness * 3;
    return d < wd ? site : winner;
  }, sites[0]);`
  ],
  [
    `  if (float.cargo >= float.capacity || (state.turn_limit - state.turn < 60 && float.cargo > 0)) {`,
    `  if (shouldReturn(state, float)) {`
  ],
  [
    `  const unloading = float.cargo >= float.capacity || (state.turn_limit - state.turn < 60 && float.cargo > 0);`,
    `  const unloading = shouldReturn(state, float);`
  ],
  [
    `  const target = neighbors(here).find((n) => validMineTarget(maps, state, n.x, n.y));
  if (target) return { worker_id: worker.id, action: "MINE", dir: target.dir };`,
    `  const target = bestMineDir(state, maps, here.x, here.y);
  if (target) return { worker_id: worker.id, action: "MINE", dir: target.dir };`
  ],
  [
    `  const site = chooseSite(state, maps, float, context);
  if (!site) return rowToward(worker, float, exploreTarget(state, worker));`,
    `  const site = chooseSite(state, maps, float, context);
  if (!site) {
    if (float.cargo > 0) return rowPath(state, maps, worker, float, nearestHubWater(state, float));
    return rowToward(worker, float, exploreTarget(state, worker));
  }`
  ],
  [
    `    if (float.x !== target.x || float.y !== target.y || float.vx || float.vy) return rowToward(worker, float, target);`,
    `    if (float.x !== target.x || float.y !== target.y || float.vx || float.vy) return rowPath(state, maps, worker, float, target);`
  ],
  [
    `  if (float.x !== site.water.x || float.y !== site.water.y || float.vx || float.vy) return rowToward(worker, float, site.water);`,
    `  if (float.x !== site.water.x || float.y !== site.water.y || float.vx || float.vy) return rowPath(state, maps, worker, float, site.water);`
  ]
];

for (const [from, to] of replacements) {
  if (!text.includes(from)) throw new Error(`solve3 patch could not find expected text: ${from.slice(0, 80)}`);
  text = text.replace(from, to);
}

fs.writeFileSync(path, text);
JS
