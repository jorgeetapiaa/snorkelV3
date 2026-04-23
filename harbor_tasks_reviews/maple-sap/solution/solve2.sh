#!/usr/bin/env bash
set -euo pipefail

APP_DIR="${APP_DIR:-/app}"
cat > "${APP_DIR}/solver2.mjs" <<'NODE'
const BASE_URL = process.argv[2] || process.env.TASK_BASE_URL || "http://127.0.0.1:8780";
const DIRS = { U: [0, -1], D: [0, 1], L: [-1, 0], R: [1, 0] };
const GRADE_SCORE = { LOW: 0.45, MEDIUM: 2.1, HIGH: 3.4 };

async function api(path, body = null) {
  const res = await fetch(`${BASE_URL}${path}`, body ? { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify(body) } : {});
  if (!res.ok) throw new Error(`${path} ${res.status}: ${await res.text()}`);
  return res.json();
}
function key(x, y) { return `${x},${y}`; }
function open(state, x, y) { return x >= 0 && y >= 0 && x < state.width && y < state.height && state.map_rows[y][x] !== "T"; }
function neighbors(state, cell) {
  return Object.entries(DIRS).map(([dir, [dx, dy]]) => ({ dir, x: cell.x + dx, y: cell.y + dy })).filter((n) => open(state, n.x, n.y));
}
function adjacentDir(worker, tree) {
  for (const [dir, [dx, dy]] of Object.entries(DIRS)) if (worker.x + dx === tree.x && worker.y + dy === tree.y) return dir;
  return null;
}
function cellsFor(state, tree) { return neighbors(state, tree); }
function firstSteps(state, start, goals, limit = 3) {
  const goalSet = new Set(goals.map((g) => key(g.x, g.y)));
  if (goalSet.has(key(start.x, start.y))) return [];
  const queue = [{ x: start.x, y: start.y, path: [] }];
  const seen = new Set([key(start.x, start.y)]);
  while (queue.length) {
    const cur = queue.shift();
    for (const next of neighbors(state, cur)) {
      const k = key(next.x, next.y);
      if (seen.has(k)) continue;
      const path = [...cur.path, next.dir];
      if (goalSet.has(k)) return path.slice(0, limit);
      seen.add(k);
      queue.push({ x: next.x, y: next.y, path });
    }
  }
  return [];
}
function distance(state, start, goals) {
  if (goals.some((g) => g.x === start.x && g.y === start.y)) return 0;
  const steps = firstSteps(state, start, goals, 999);
  return steps.length || 9999;
}
function sampleTotal(tree) { return Object.values(tree.sample_counts || {}).reduce((a, b) => a + b, 0); }
function estimate(tree) {
  if (tree.known_grade) return GRADE_SCORE[tree.known_grade] || 1;
  const counts = tree.sample_counts || {};
  const total = sampleTotal(tree);
  if (!total) return 1.9;
  return ((counts.HIGH || 0) * 3.3 + (counts.MEDIUM || 0) * 2.0 + (counts.LOW || 0) * 0.75) / total;
}
function treeRank(state, worker, tree) {
  const cells = cellsFor(state, tree);
  if (!cells.length) return null;
  const d = distance(state, worker, cells);
  const e = estimate(tree);
  const bucketNeed = Math.max(0, state.rules.worker_capacity - worker.load_units);
  let value = 0;
  if (tree.tapped && tree.bucket_units > 0) value = e * Math.min(bucketNeed, tree.bucket_units) * 28 + tree.bucket_units * 2;
  else if (!tree.tapped && sampleTotal(tree) > 0 && e >= 1.55) value = e * 36;
  else if (!tree.tapped && sampleTotal(tree) === 0 && state.turn < state.turn_limit * 0.55) value = 35;
  else if (!tree.tapped && e >= 2.1 && state.turn < state.turn_limit * 0.75) value = e * 26;
  else return null;
  value -= d * 5;
  return { tree, cells, value };
}
function bestAdjacent(state, worker, predicate) {
  return state.trees
    .map((tree) => ({ tree, dir: adjacentDir(worker, tree), score: estimate(tree) }))
    .filter((x) => x.dir && predicate(x.tree, x.score))
    .sort((a, b) => b.score * (b.tree.bucket_units || 1) - a.score * (a.tree.bucket_units || 1))[0] || null;
}
function localActions(state, worker) {
  const actions = [];
  const shadow = JSON.parse(JSON.stringify(worker));
  while (actions.length < 3) {
    if (shadow.load_units >= state.rules.worker_capacity) break;
    const collect = bestAdjacent(state, shadow, (tree, score) => tree.tapped && tree.bucket_units > 0 && (score >= 1.5 || tree.bucket_units >= 8));
    if (collect) {
      actions.push(`COLLECT ${collect.dir}`);
      shadow.load_units = Math.min(state.rules.worker_capacity, shadow.load_units + collect.tree.bucket_units);
      collect.tree.bucket_units = 0;
      continue;
    }
    const sample = bestAdjacent(state, shadow, (tree) => !tree.tapped && sampleTotal(tree) < 1 && state.turn < state.turn_limit * 0.45);
    if (sample) {
      actions.push(`SAMPLE ${sample.dir}`);
      sample.tree.sample_counts.MEDIUM = (sample.tree.sample_counts.MEDIUM || 0) + 1;
      break;
    }
    const tap = bestAdjacent(state, shadow, (tree, score) => !tree.tapped && (score >= 1.65 || (state.turn < 12 && sampleTotal(tree) === 0)));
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
    const candidate = treeRank(state, worker, tree);
    if (!candidate) continue;
    if (!best || candidate.value > best.value) best = candidate;
  }
  return best;
}
async function main() {
  let state = await api("/state");
  while (state.status === "active") {
    const actions = {};
    const reserved = new Set();
    for (const worker of state.workers) {
      const remaining = state.turn_limit - state.turn;
      let plan = [];
      const campDist = distance(state, worker, [state.camp]);
      if (worker.load_units >= state.rules.worker_capacity || (worker.load_units > 0 && remaining <= campDist + 2)) {
        plan = firstSteps(state, worker, [state.camp]).map((dir) => `WALK ${dir}`);
        if (!plan.length) plan = ["WAIT"];
      } else {
        plan = localActions(state, worker);
        if (!plan.length) {
          const target = chooseTarget(state, worker, reserved);
          if (target) {
            reserved.add(target.tree.id);
            plan = firstSteps(state, worker, target.cells).map((dir) => `WALK ${dir}`);
          } else if (worker.load_units > 0) {
            plan = firstSteps(state, worker, [state.camp]).map((dir) => `WALK ${dir}`);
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
