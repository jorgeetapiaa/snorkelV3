import { CELL } from "../constants.mjs";
import { key } from "../util/keys.mjs";
import { stepFrom, eightNeighbors } from "../map/neighbors.mjs";
import { cellAt, isBorder } from "../map/cells.mjs";

function validMineTarget(game, worker, pos) {
  if (!pos || cellAt(game.map, worker.x, worker.y) !== CELL.GLACIER) return false;
  if (cellAt(game.map, pos.x, pos.y) !== CELL.GLACIER) return false;
  if (isBorder(game.map, pos.x, pos.y)) return false;
  if ((game.map.reserves.get(key(pos.x, pos.y)) || 0) <= 0) return false;
  for (const near of eightNeighbors(pos)) {
    if (cellAt(game.map, near.x, near.y) === CELL.WATER) return false;
  }
  return true;
}

export function advanceMining(game, worker) {
  if (!worker.busy) return false;
  worker.busy.remaining -= 1;
  if (worker.busy.remaining > 0) return true;
  const targetKey = key(worker.busy.x, worker.busy.y);
  const reserve = game.map.reserves.get(targetKey) || 0;
  if (reserve > 0 && worker.carrying === 0) {
    game.map.reserves.set(targetKey, reserve - 1);
    game.minedCells.add(targetKey);
    worker.carrying = 1;
    game.ledger.mined += 1;
  }
  worker.busy = null;
  return true;
}

export function applyMine(game, worker, dir) {
  if (worker.boarded_float_id || worker.busy || worker.carrying > 0) return "blocked";
  const pos = stepFrom(worker, dir);
  if (!validMineTarget(game, worker, pos)) return "blocked";
  const k = key(pos.x, pos.y);
  const produced = game.mineOutput.get(k) || 0;
  worker.busy = { action: "MINE", x: pos.x, y: pos.y, remaining: produced + 1 };
  game.mineOutput.set(k, produced + 1);
  return "mining";
}
