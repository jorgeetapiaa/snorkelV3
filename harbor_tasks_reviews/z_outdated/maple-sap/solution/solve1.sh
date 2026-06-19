#!/usr/bin/env bash
set -euo pipefail

APP_DIR="${APP_DIR:-/app}"
cat > "${APP_DIR}/solver.mjs" <<'NODE'
const BASE_URL = process.argv[2] || process.env.TASK_BASE_URL || "http://127.0.0.1:8780";
const DIRS = { U: [0, -1], D: [0, 1], L: [-1, 0], R: [1, 0] };
const GRADE_SCORE = { LOW: 0.55, MEDIUM: 2.0, HIGH: 3.2 };

async function api(path, body = null) {
  const res = await fetch(`${BASE_URL}${path}`, body ? { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify(body) } : {});
  if (!res.ok) throw new Error(`${path} ${res.status}: ${await res.text()}`);
  return res.json();
}
function key(x, y) { return `${x},${y}`; }
function open(state, x, y) { return x >= 0 && y >= 0 && x < state.width && y < state.height && state.map_rows[y][x] !== "T"; }
function neighbors(state, cell) { return Object.entries(DIRS).map(([dir, [dx, dy]]) => ({ dir, x: cell.x + dx, y: cell.y + dy })).filter((n) => open(state, n.x, n.y)); }
function cellsFor(state, tree) { return neighbors(state, tree); }
function adjacentDir(worker, tree) {
  for (const [dir, [dx, dy]] of Object.entries(DIRS)) if (worker.x + dx === tree.x && worker.y + dy === tree.y) return dir;
  return null;
}
function sampleCount(tree) { return Object.values(tree.sample_counts || {}).reduce((a, b) => a + b, 0); }
function estimate(tree) {
  if (tree.known_grade) return GRADE_SCORE[tree.known_grade] || 1;
  const c = tree.sample_counts || {};
  const n = sampleCount(tree);
  if (!n) return 1.9;
  return ((c.HIGH || 0) * 3.2 + (c.MEDIUM || 0) * 2.0 + (c.LOW || 0) * 0.8) / n;
}
function pathTo(state, start, goals, limit = 3) {
  const goalSet = new Set(goals.map((g) => key(g.x, g.y)));
  if (goalSet.has(key(start.x, start.y))) return [];
  const queue = [{ x: start.x, y: start.y, path: [] }];
  const seen = new Set([key(start.x, start.y)]);
  while (queue.length) {
    const cur = queue.shift();
    for (const n of neighbors(state, cur)) {
      const k = key(n.x, n.y);
      if (seen.has(k)) continue;
      const path = [...cur.path, n.dir];
      if (goalSet.has(k)) return path.slice(0, limit);
      seen.add(k);
      queue.push({ x: n.x, y: n.y, path });
    }
  }
  return [];
}
function distance(state, start, goals) {
  if (goals.some((g) => g.x === start.x && g.y === start.y)) return 0;
  const steps = pathTo(state, start, goals, 999);
  return steps.length || 9999;
}
function bestAdjacent(state, worker, pred) {
  return state.trees
    .map((tree) => ({ tree, dir: adjacentDir(worker, tree), score: estimate(tree) }))
    .filter((x) => x.dir && pred(x.tree, x.score))
    .sort((a, b) => b.score * (b.tree.bucket_units || 1) - a.score * (a.tree.bucket_units || 1))[0] || null;
}
function localActions(state, worker) {
  const actions = [];
  const shadow = JSON.parse(JSON.stringify(worker));
  while (actions.length < 3 && shadow.load_units < state.rules.worker_capacity) {
    const collect = bestAdjacent(state, shadow, (tree, score) => tree.tapped && tree.bucket_units > 0 && (score >= 1.45 || tree.bucket_units >= 7));
    if (collect) {
      actions.push(`COLLECT ${collect.dir}`);
      shadow.load_units = Math.min(state.rules.worker_capacity, shadow.load_units + collect.tree.bucket_units);
      collect.tree.bucket_units = 0;
      continue;
    }
    const sample = bestAdjacent(state, shadow, (tree) => !tree.tapped && sampleCount(tree) < 1 && state.turn < state.turn_limit * 0.4);
    if (sample) {
      actions.push(`SAMPLE ${sample.dir}`);
      sample.tree.sample_counts.MEDIUM = (sample.tree.sample_counts.MEDIUM || 0) + 1;
      break;
    }
    const tap = bestAdjacent(state, shadow, (tree, score) => !tree.tapped && (score >= 1.55 || (state.turn < 8 && sampleCount(tree) === 0)));
    if (tap) {
      actions.push(`TAP ${tap.dir}`);
      tap.tree.tapped = true;
      continue;
    }
    break;
  }
  return actions;
}
function chooseTarget(state, worker, reserved) {
  let best = null;
  for (const tree of state.trees) {
    if (reserved.has(tree.id)) continue;
    const cells = cellsFor(state, tree);
    if (!cells.length) continue;
    const d = distance(state, worker, cells);
    const score = estimate(tree);
    const remaining = state.turn_limit - state.turn;
    let value = -d * 5;
    if (tree.tapped && tree.bucket_units > 0) value += score * Math.min(tree.bucket_units, state.rules.worker_capacity - worker.load_units) * 30;
    else if (!tree.tapped && sampleCount(tree) === 0 && remaining > d + 12) value += 28;
    else if (!tree.tapped && score >= 1.55 && remaining > d + 9) value += score * 30;
    else continue;
    if (!best || value > best.value) best = { tree, cells, value };
  }
  return best;
}
async function main() {
  let state = await api("/state");
  while (state.status === "active") {
    const reserved = new Set();
    const actions = {};
    for (const worker of state.workers) {
      const remaining = state.turn_limit - state.turn;
      const campDist = distance(state, worker, [state.camp]);
      let plan = [];
      if (worker.load_units >= state.rules.worker_capacity || (worker.load_units > 0 && remaining <= campDist + 2)) {
        plan = pathTo(state, worker, [state.camp]).map((dir) => `WALK ${dir}`);
        if (!plan.length) plan = ["WAIT"];
      } else {
        plan = localActions(state, worker);
        if (!plan.length) {
          const target = chooseTarget(state, worker, reserved);
          if (target) {
            reserved.add(target.tree.id);
            plan = pathTo(state, worker, target.cells).map((dir) => `WALK ${dir}`);
          } else if (worker.load_units > 0) {
            plan = pathTo(state, worker, [state.camp]).map((dir) => `WALK ${dir}`);
          }
        }
      }
      actions[worker.id] = (plan.length ? plan : ["WAIT"]).slice(0, 3).join(" ");
    }
    state = await api("/act", { actions });
  }
}
main().catch((err) => { console.error(err); process.exit(1); });
NODE
