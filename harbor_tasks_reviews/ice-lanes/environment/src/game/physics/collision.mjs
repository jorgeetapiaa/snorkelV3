import { CELL } from "../constants.mjs";
import { cellAt } from "../map/cells.mjs";
import { occupiedFloatAt } from "../entities.mjs";

export function blocksFloat(game, float, x, y) {
  const cell = cellAt(game.map, x, y);
  if (!cell || cell === CELL.GLACIER || cell === CELL.ROCK || cell === CELL.HUB) return true;
  return Boolean(occupiedFloatAt(game, x, y, float.id));
}

export function applyImpact(float, speed) {
  if (speed >= 3) float.cargo = 0;
  else if (speed === 2) float.cargo = Math.floor(float.cargo / 2);
  float.vx = 0;
  float.vy = 0;
}
