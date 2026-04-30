import { DIRS, MAX_SPEED } from "../constants.mjs";
import { clamp, sign } from "../util/math.mjs";

export function applyRow(game, worker, dir) {
  if (!worker.boarded_float_id || worker.busy) return "blocked";
  const float = game.floatById.get(worker.boarded_float_id);
  const delta = DIRS[dir];
  if (!float || !delta) return "blocked";

  if (delta.axis === "x") {
    if (float.vy !== 0) return "axis_locked";
    float.vx = clamp(float.vx + delta.sign, -MAX_SPEED, MAX_SPEED);
    if (sign(float.vx) !== 0 && sign(float.vx) !== delta.sign && Math.abs(float.vx) > 0) float.vx = 0;
  } else {
    if (float.vx !== 0) return "axis_locked";
    float.vy = clamp(float.vy + delta.sign, -MAX_SPEED, MAX_SPEED);
    if (sign(float.vy) !== 0 && sign(float.vy) !== delta.sign && Math.abs(float.vy) > 0) float.vy = 0;
  }
  return "rowed";
}
