import { stepFrom } from "../map/neighbors.mjs";
import { isWalkableLand } from "../map/cells.mjs";

export function applyBoard(game, worker, dir) {
  if (worker.boarded_float_id || worker.busy) return "blocked";
  const pos = stepFrom(worker, dir);
  const float = pos ? game.floats.find((row) => row.x === pos.x && row.y === pos.y) : null;
  if (!float) return "blocked";
  worker.boarded_float_id = float.id;
  worker.x = null;
  worker.y = null;
  return "boarded";
}

export function applyUnboard(game, worker, dir) {
  if (!worker.boarded_float_id || worker.busy) return "blocked";
  const float = game.floatById.get(worker.boarded_float_id);
  if (!float || float.vx !== 0 || float.vy !== 0) return "blocked";
  const pos = stepFrom(float, dir);
  if (!pos || !isWalkableLand(game, pos.x, pos.y)) return "blocked";
  worker.boarded_float_id = null;
  worker.x = pos.x;
  worker.y = pos.y;
  return "unboarded";
}
