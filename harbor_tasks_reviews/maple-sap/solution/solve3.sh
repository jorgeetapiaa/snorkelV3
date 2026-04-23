#!/usr/bin/env bash
set -euo pipefail

APP_DIR="${APP_DIR:-/app}"
cat > "${APP_DIR}/solver3.mjs" <<'NODE'
const BASE_URL = process.argv[2] || process.env.TASK_BASE_URL || "http://127.0.0.1:8780";
const DIRS = { U: [0, -1], D: [0, 1], L: [-1, 0], R: [1, 0] };
const VALUE = { LOW: 0.35, MEDIUM: 2.15, HIGH: 3.55 };

async function api(path, body = null) {
  const init = body ? { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify(body) } : {};
  const res = await fetch(`${BASE_URL}${path}`, init);
  if (!res.ok) throw new Error(`${path} ${res.status}: ${await res.text()}`);
  return res.json();
}
function key(x, y) { return `${x},${y}`; }
function numericId(id) { return Number.parseInt(String(id).replace(/\D+/g, ""), 10) || 0; }
function isOpen(state, x, y) { return x >= 0 && y >= 0 && x < state.width && y < state.height && state.map_rows[y][x] !== "T"; }
function neighbors(state, cell) {
  return Object.entries(DIRS).map(([dir, [dx, dy]]) => ({ dir, x: cell.x + dx, y: cell.y + dy })).filter((n) => isOpen(state, n.x, n.y));
}
function adjDir(worker, tree) {
  for (const [dir, [dx, dy]] of Object.entries(DIRS)) if (worker.x + dx === tree.x && worker.y + dy === tree.y) return dir;
  return null;
}
function sampleCount(tree) { return Object.values(tree.sample_counts || {}).reduce((a, b) => a + b, 0); }
function directEstimate(tree) {
  if (tree.known_grade) return VALUE[tree.known_grade] || 1;
  const c = tree.sample_counts || {};
  const n = sampleCount(tree);
  if (!n) return 1.95;
  const raw = ((c.HIGH || 0) * 3.5 + (c.MEDIUM || 0) * 2.05 + (c.LOW || 0) * 0.55) / n;
  return raw + ((c.HIGH || 0) > 0 ? 0.25 : 0) - ((c.LOW || 0) > 1 ? 0.25 : 0);
}
function clamp(value, min, max) { return Math.max(min, Math.min(max, value)); }
function treeDistance(a, b) { return Math.abs(a.x - b.x) + Math.abs(a.y - b.y); }
function estimate(state, tree) {
  if (tree.known_grade) return directEstimate(tree);
  const ownSamples = sampleCount(tree);
  const own = directEstimate(tree);
  let weightedSignal = 0;
  let weightTotal = 0;
  for (const other of state.trees) {
    if (other.id === tree.id) continue;
    if (!other.known_grade && sampleCount(other) === 0) continue;
    const d = treeDistance(tree, other);
    if (d > 7) continue;
    const confidence = other.known_grade ? 1.35 : Math.min(1, 0.35 + sampleCount(other) * 0.22);
    const weight = confidence / (1 + d * d * 0.22);
    weightedSignal += (directEstimate(other) - 1.95) * weight;
    weightTotal += weight;
  }
  const neighbor = weightTotal > 0 ? weightedSignal / weightTotal : 0;
  const neighborScale = ownSamples || tree.known_grade ? 0.24 : 0.72;
  return clamp(own + neighbor * neighborScale, 0.25, 3.75);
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
function dist(state, start, goals) {
  if (goals.some((g) => g.x === start.x && g.y === start.y)) return 0;
  const p = pathTo(state, start, goals, 999);
  return p.length || 9999;
}
function cellsFor(state, tree) { return neighbors(state, tree); }
function actionTurns(actions) { return Math.ceil(actions / 3); }
function clusterScore(state, tree) {
  let score = 0;
  for (const other of state.trees) {
    if (other.id === tree.id) continue;
    const d = treeDistance(tree, other);
    if (d <= 5) score += (6 - d) * (other.tapped ? 0.35 : 1);
  }
  return score;
}
function bestLocal(state, worker, pred) {
  return state.trees
    .map((tree) => ({ tree, dir: adjDir(worker, tree), ev: estimate(state, tree) }))
    .filter((x) => x.dir && pred(x.tree, x.ev))
    .sort((a, b) => (b.ev * 8 + b.tree.bucket_units) - (a.ev * 8 + a.tree.bucket_units))[0] || null;
}
function localPlan(state, worker) {
  const actions = [];
  const shadow = JSON.parse(JSON.stringify(worker));
  while (actions.length < 3 && shadow.load_units < state.rules.worker_capacity) {
    const collect = bestLocal(state, shadow, (tree, ev) => tree.tapped && tree.bucket_units > 0 && (ev >= 1.42 || tree.bucket_units >= 7));
    if (collect) {
      actions.push(`COLLECT ${collect.dir}`);
      shadow.load_units = Math.min(state.rules.worker_capacity, shadow.load_units + collect.tree.bucket_units);
      collect.tree.bucket_units = 0;
      continue;
    }
    const sample = bestLocal(
      state,
      shadow,
      (tree, ev) =>
        !tree.tapped &&
        sampleCount(tree) < (state.turn < state.turn_limit * 0.25 ? 2 : 1) &&
        state.turn < state.turn_limit * 0.52 &&
        (ev >= 1.68 || state.turn < 12)
    );
    if (sample) {
      actions.push(`SAMPLE ${sample.dir}`);
      sample.tree.sample_counts.MEDIUM = (sample.tree.sample_counts.MEDIUM || 0) + 1;
      break;
    }
    const tap = bestLocal(state, shadow, (tree, ev) => !tree.tapped && (ev >= 1.74 || (state.turn < 8 && sampleCount(tree) === 0)));
    if (tap) {
      actions.push(`TAP ${tap.dir}`);
      tap.tree.tapped = true;
      continue;
    }
    break;
  }
  return actions;
}
function targetScore(state, worker, tree) {
  const cells = cellsFor(state, tree);
  if (!cells.length) return null;
  const d = dist(state, worker, cells);
  if (d > 999) return null;
  const travelTurns = actionTurns(d);
  const ev = estimate(state, tree);
  const remaining = state.turn_limit - state.turn;
  let score = -travelTurns * 8 - d * 0.9;
  if (tree.tapped && tree.bucket_units > 0) score += ev * Math.min(tree.bucket_units, state.rules.worker_capacity - worker.load_units) * 38 + tree.bucket_units * 1.4;
  else if (!tree.tapped && sampleCount(tree) === 0 && remaining > travelTurns + 18 && (ev >= 1.5 || state.turn < 22)) {
    score += 14 + ev * 19 + clusterScore(state, tree) * 1.25 - travelTurns * 2;
  } else if (!tree.tapped && ev >= 1.82 && remaining > travelTurns + 12) score += ev * 45 + sampleCount(tree) * 3;
  else return null;
  const campPull = Math.abs(tree.x - state.camp.x) + Math.abs(tree.y - state.camp.y);
  score -= campPull * 0.18;
  return { tree, cells, score };
}
function chooseTarget(state, worker, reserved) {
  let best = null;
  for (const tree of state.trees) {
    if (reserved.has(tree.id)) continue;
    const candidate = targetScore(state, worker, tree);
    if (!candidate) continue;
    if (!best || candidate.score > best.score) best = candidate;
  }
  return best;
}
function chooseScoutTarget(state, worker, reserved) {
  let best = null;
  const workerNum = numericId(worker.id);
  for (const tree of state.trees) {
    if (reserved.has(tree.id) || tree.tapped || sampleCount(tree) > 0) continue;
    const cells = cellsFor(state, tree);
    if (!cells.length) continue;
    const d = dist(state, worker, cells);
    if (d > 999) continue;
    const travelTurns = actionTurns(d);
    if (travelTurns > 9) continue;
    const eastBias = workerNum % 4 === 0 ? tree.x - state.camp.x : state.camp.x - tree.x;
    const northBias = workerNum % 3 === 0 ? state.camp.y - tree.y : tree.y - state.camp.y;
    const score = clusterScore(state, tree) * 2.2 + Math.max(0, eastBias) * 0.35 + Math.max(0, northBias) * 0.25 - travelTurns * 5;
    if (!best || score > best.score) best = { tree, cells, score };
  }
  return best;
}
async function main() {
  let state = await api("/state");
  while (state.status === "active") {
    const actions = {};
    const reserved = new Set();
    const workers = [...state.workers].sort((a, b) => b.load_units - a.load_units);
    for (const worker of workers) {
      const remaining = state.turn_limit - state.turn;
      const campDistance = dist(state, worker, [state.camp]);
      let plan = [];
      if (worker.load_units >= state.rules.worker_capacity || (worker.load_units > 0 && remaining <= actionTurns(campDistance) + 3)) {
        plan = pathTo(state, worker, [state.camp]).map((dir) => `WALK ${dir}`);
        if (!plan.length) plan = ["WAIT"];
      } else {
        const workerNum = numericId(worker.id);
        if (worker.load_units === 0 && state.turn < 24 && workerNum >= 7) {
          const scout = chooseScoutTarget(state, worker, reserved);
          if (scout) {
            reserved.add(scout.tree.id);
            plan = pathTo(state, worker, scout.cells).map((dir) => `WALK ${dir}`);
          }
        }
        if (!plan.length) plan = localPlan(state, worker);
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
