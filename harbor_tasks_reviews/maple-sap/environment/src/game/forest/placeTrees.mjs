import { CAMP_CELL, OPEN_CELL, TREE_CELL } from "../constants.mjs";
import { key, cardinalNeighbors, inBounds } from "../../util/grid.mjs";
import { manhattan } from "../../util/math.mjs";
import { groveInfluence, gradeFromScore } from "./noise.mjs";
import { makeTree } from "./tree.mjs";

function makeRows(width, height, camp) {
  const rows = Array.from({ length: height }, () => Array.from({ length: width }, () => OPEN_CELL));
  rows[camp.y][camp.x] = CAMP_CELL;
  return rows;
}

function treeWeight(cell, groves, camp) {
  const nearGrove = Math.max(0.2, Math.abs(groveInfluence(cell, groves)) + 0.25);
  const campPenalty = manhattan(cell, camp) <= 2 ? 0.04 : 1;
  const edgeBonus = cell.x === 0 || cell.y === 0 ? 0.55 : 1;
  return nearGrove * campPenalty * edgeBonus;
}

function hasOpenAdjacent(rows, width, height, cell) {
  return cardinalNeighbors(cell).some((n) => inBounds(width, height, n.x, n.y) && rows[n.y][n.x] !== TREE_CELL);
}

export function placeTrees(rng, config, camp, groves) {
  const rows = makeRows(config.width, config.height, camp);
  const candidates = [];
  for (let y = 0; y < config.height; y += 1) {
    for (let x = 0; x < config.width; x += 1) {
      if (x === camp.x && y === camp.y) continue;
      if (manhattan({ x, y }, camp) <= 1) continue;
      candidates.push({ x, y, weight: treeWeight({ x, y }, groves, camp) });
    }
  }

  const trees = [];
  const used = new Set();
  let guard = 0;
  while (trees.length < config.treeCount && guard < config.treeCount * 80) {
    guard += 1;
    const total = candidates.reduce((sum, c) => sum + (used.has(key(c.x, c.y)) ? 0 : c.weight), 0);
    let cursor = rng.float() * total;
    let chosen = candidates[0];
    for (const candidate of candidates) {
      if (used.has(key(candidate.x, candidate.y))) continue;
      cursor -= candidate.weight;
      if (cursor <= 0) {
        chosen = candidate;
        break;
      }
    }
    const cellKey = key(chosen.x, chosen.y);
    if (used.has(cellKey)) continue;
    rows[chosen.y][chosen.x] = TREE_CELL;
    if (!hasOpenAdjacent(rows, config.width, config.height, chosen)) {
      rows[chosen.y][chosen.x] = OPEN_CELL;
      used.add(cellKey);
      continue;
    }
    const score = groveInfluence(chosen, groves) + (rng.float() - 0.5) * 0.5;
    const grade = gradeFromScore(score);
    trees.push(makeTree(trees.length + 1, chosen.x, chosen.y, grade));
    used.add(cellKey);
  }
  return { rows: rows.map((row) => row.join("")), trees };
}
