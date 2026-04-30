import { normalizeActions } from "./normalize.mjs";
import { advanceMining, applyMine } from "./mine.mjs";
import { applyMove } from "./movement.mjs";
import { applyBoard, applyUnboard } from "./boarding.mjs";
import { applyDropoff, applyPickup, applyLoad, applyUnload } from "./cargo.mjs";
import { applyRow } from "./row.mjs";
import { moveFloats } from "../physics/floatMotion.mjs";
import { updateVision } from "../map/vision.mjs";

function dispatch(game, worker, action) {
  if (advanceMining(game, worker)) return "busy";
  switch (action.action) {
    case "MOVE":
      return applyMove(game, worker, action.dir);
    case "BOARD":
      return applyBoard(game, worker, action.dir);
    case "UNBOARD":
      return applyUnboard(game, worker, action.dir);
    case "DROPOFF":
      return applyDropoff(game, worker, action.dir);
    case "PICKUP":
      return applyPickup(game, worker, action.dir);
    case "LOAD":
      return applyLoad(game, worker, action.dir);
    case "UNLOAD":
      return applyUnload(game, worker, action.dir);
    case "ROW":
      return applyRow(game, worker, action.dir);
    case "MINE":
      return applyMine(game, worker, action.dir);
    default:
      return "wait";
  }
}

export function applyTurn(game, body) {
  const normalized = normalizeActions(body, game.workers);
  const results = [];
  for (const action of normalized) {
    const worker = game.workerById.get(action.worker_id);
    if (!worker) continue;
    results.push({ worker_id: worker.id, result: dispatch(game, worker, action) });
  }
  moveFloats(game);
  game.turn += 1;
  if (game.turn >= game.levelSpec.turn_limit) {
    game.status = "complete";
    game.end_reason = "horizon";
  }
  updateVision(game);
  game.last_action = { turn: game.turn, results };
}
