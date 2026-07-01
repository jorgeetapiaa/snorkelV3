import { cardinalNeighbors, inBounds } from "../util/grid.mjs";

export function buildWorkers(config, camp, rows) {
  const starts = [{ ...camp }];
  for (const n of cardinalNeighbors(camp)) {
    if (inBounds(config.width, config.height, n.x, n.y) && rows[n.y][n.x] !== "T") {
      starts.push({ x: n.x, y: n.y });
    }
  }
  const workers = [];
  for (let i = 0; i < config.workerCount; i += 1) {
    const start = starts[i % starts.length];
    workers.push({
      id: `w${i + 1}`,
      x: start.x,
      y: start.y,
      loadUnits: 0,
      loadValue: 0,
      soldUnits: 0,
    });
  }
  return workers;
}
