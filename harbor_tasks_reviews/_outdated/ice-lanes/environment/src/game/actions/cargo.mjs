import { CELL } from "../constants.mjs";
import { key } from "../util/keys.mjs";
import { stepFrom } from "../map/neighbors.mjs";
import { cellAt, isWalkableLand } from "../map/cells.mjs";

export function applyDropoff(game, worker, dir) {
  if (worker.boarded_float_id || worker.busy || worker.carrying <= 0) return "blocked";
  const pos = stepFrom(worker, dir);
  if (!pos || !isWalkableLand(game, pos.x, pos.y)) return "blocked";
  const k = key(pos.x, pos.y);
  game.looseBlocks.set(k, (game.looseBlocks.get(k) || 0) + 1);
  worker.carrying = 0;
  return "dropped";
}

export function applyPickup(game, worker, dir) {
  if (worker.boarded_float_id || worker.busy || worker.carrying > 0) return "blocked";
  const pos = stepFrom(worker, dir);
  if (!pos) return "blocked";
  const k = key(pos.x, pos.y);
  const count = game.looseBlocks.get(k) || 0;
  if (count <= 0) return "blocked";
  if (count === 1) game.looseBlocks.delete(k);
  else game.looseBlocks.set(k, count - 1);
  worker.carrying = 1;
  return "picked";
}

export function applyLoad(game, worker, dir) {
  if (worker.boarded_float_id || worker.busy || worker.carrying <= 0) return "blocked";
  const pos = stepFrom(worker, dir);
  const float = pos ? game.floats.find((row) => row.x === pos.x && row.y === pos.y) : null;
  if (!float || float.cargo >= float.capacity || float.vx !== 0 || float.vy !== 0) return "blocked";
  float.cargo += 1;
  worker.carrying = 0;
  return "loaded";
}

export function applyUnload(game, worker, dir) {
  if (worker.boarded_float_id || worker.busy) return "blocked";
  if (cellAt(game.map, worker.x, worker.y) !== CELL.HUB) return "blocked";
  const pos = stepFrom(worker, dir);
  const float = pos ? game.floats.find((row) => row.x === pos.x && row.y === pos.y) : null;
  if (!float || float.cargo <= 0 || float.vx !== 0 || float.vy !== 0) return "blocked";
  float.cargo -= 1;
  game.score += 1;
  game.ledger.delivered += 1;
  return "unloaded";
}
