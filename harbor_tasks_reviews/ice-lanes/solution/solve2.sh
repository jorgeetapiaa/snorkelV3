#!/usr/bin/env bash
set -euo pipefail

bash "$(dirname "$0")/solve1.sh"

node --input-type=module <<'JS'
import fs from "node:fs";

const path = `${process.env.APP_DIR || "/app"}/solver.mjs`;
let text = fs.readFileSync(path, "utf8");

const replacements = [
  [
    `const MAX_SUPPORTED_LEVEL = 1;`,
    `const MAX_SUPPORTED_LEVEL = 3;`
  ],
  [
    `function chooseSite(state, maps, float) {
  const sites = harvestSites(state, maps);
  if (!sites.length) return null;
  return sites.reduce((best, site) => {
    const d = Math.abs(site.water.x - float.x) + Math.abs(site.water.y - float.y);
    const bd = Math.abs(best.water.x - float.x) + Math.abs(best.water.y - float.y);
    return d < bd ? site : best;
  }, sites[0]);
}`,
    `function siteKey(site) {
  return key(site.stand.x, site.stand.y);
}

function workerNumber(worker) {
  return Number(worker.id.replace(/\\D/g, "")) || 1;
}

function exploreTarget(state, worker) {
  const n = state.workers.length;
  const idx = workerNumber(worker) - 1;
  const angle = (Math.PI * 2 * idx) / Math.max(1, n);
  const radius = state.level === 1 ? 9 : 18;
  return {
    x: Math.max(2, Math.min(state.rules.width - 3, Math.round(state.hub.x + Math.cos(angle) * radius))),
    y: Math.max(2, Math.min(state.rules.height - 3, Math.round(state.hub.y + Math.sin(angle) * radius)))
  };
}

function chooseSite(state, maps, float, context) {
  const occupied = new Set(state.floats.filter((row) => row.id !== float.id).map((row) => key(row.x, row.y)));
  const sites = harvestSites(state, maps).filter((site) => !context.claimedSites.has(siteKey(site)) && !context.claimedWaters.has(key(site.water.x, site.water.y)) && !occupied.has(key(site.water.x, site.water.y)));
  if (!sites.length) return null;
  const best = sites.reduce((winner, site) => {
    const d = Math.abs(site.water.x - float.x) + Math.abs(site.water.y - float.y);
    const wd = Math.abs(winner.water.x - float.x) + Math.abs(winner.water.y - float.y);
    return d < wd ? site : winner;
  }, sites[0]);
  context.claimedSites.add(siteKey(best));
  context.claimedWaters.add(key(best.water.x, best.water.y));
  return best;
}`
  ],
  [
    `function workerAction(state, maps, worker) {`,
    `function workerAction(state, maps, worker, context) {`
  ],
  [
    `  const site = chooseSite(state, maps, float);
  if (!site) return { worker_id: worker.id, action: "WAIT" };`,
    `  const site = chooseSite(state, maps, float, context);
  if (!site) return rowToward(worker, float, exploreTarget(state, worker));`
  ],
  [
    `  const maps = buildMaps(state);
  const actions = state.workers.map((worker) => workerAction(state, maps, worker));`,
    `  const maps = buildMaps(state);
  const context = { claimedSites: new Set(), claimedWaters: new Set() };
  const actions = state.workers.map((worker) => workerAction(state, maps, worker, context));`
  ]
];

for (const [from, to] of replacements) {
  if (!text.includes(from)) throw new Error(`solve2 patch could not find expected text: ${from.slice(0, 80)}`);
  text = text.replace(from, to);
}

fs.writeFileSync(path, text);
JS
