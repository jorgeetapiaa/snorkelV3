import { TREE_CELL } from "../constants.mjs";
import { DIRS, inBounds } from "../../util/grid.mjs";

export function walkWorker(state, worker, dir) {
  const delta = DIRS[dir];
  if (!delta) return { ok: false, detail: "bad direction" };
  const nx = worker.x + delta.dx;
  const ny = worker.y + delta.dy;
  if (!inBounds(state.config.width, state.config.height, nx, ny)) return { ok: false, detail: "edge" };
  if (state.rows[ny][nx] === TREE_CELL) return { ok: false, detail: "tree blocks walking" };
  worker.x = nx;
  worker.y = ny;
  return { ok: true, detail: "walked" };
}
