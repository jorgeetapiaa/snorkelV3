import { stepFrom } from "../map/neighbors.mjs";
import { isWalkableLand } from "../map/cells.mjs";

export function applyMove(game, worker, dir) {
  if (worker.boarded_float_id || worker.busy) return "blocked";
  const next = stepFrom(worker, dir);
  if (!next || !isWalkableLand(game, next.x, next.y)) return "blocked";
  worker.x = next.x;
  worker.y = next.y;
  return "moved";
}
