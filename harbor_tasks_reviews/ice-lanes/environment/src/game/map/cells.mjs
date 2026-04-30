import { CELL } from "../constants.mjs";
import { key } from "../util/keys.mjs";

export function inBounds(map, x, y) {
  return x >= 0 && y >= 0 && x < map.width && y < map.height;
}

export function cellAt(map, x, y) {
  if (!inBounds(map, x, y)) return null;
  return map.cells[y][x];
}

export function setCell(map, x, y, type) {
  if (inBounds(map, x, y)) map.cells[y][x] = type;
}

export function isWater(map, x, y) {
  return cellAt(map, x, y) === CELL.WATER;
}

export function isWalkableLand(game, x, y) {
  const type = cellAt(game.map, x, y);
  if (type === CELL.HUB) return true;
  if (type !== CELL.GLACIER) return false;
  return !game.minedCells.has(key(x, y));
}

export function isBorder(map, x, y) {
  return x <= 0 || y <= 0 || x >= map.width - 1 || y >= map.height - 1;
}
