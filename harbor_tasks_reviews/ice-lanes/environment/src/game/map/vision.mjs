import { VISION_RADIUS } from "../constants.mjs";
import { key } from "../util/keys.mjs";
import { cellAt, inBounds } from "./cells.mjs";

function revealAround(game, origin) {
  for (let dy = -VISION_RADIUS; dy <= VISION_RADIUS; dy += 1) {
    for (let dx = -VISION_RADIUS; dx <= VISION_RADIUS; dx += 1) {
      if (Math.abs(dx) + Math.abs(dy) > VISION_RADIUS) continue;
      const x = origin.x + dx;
      const y = origin.y + dy;
      if (!inBounds(game.map, x, y)) continue;
      game.knownCells.set(key(x, y), cellAt(game.map, x, y));
    }
  }
}

export function updateVision(game) {
  for (const worker of game.workers) {
    if (worker.boarded_float_id) {
      const float = game.floatById.get(worker.boarded_float_id);
      if (float) revealAround(game, float);
    } else {
      revealAround(game, worker);
    }
  }
  for (const float of game.floats) revealAround(game, float);
}
