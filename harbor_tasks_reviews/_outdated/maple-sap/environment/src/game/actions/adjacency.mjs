import { TREE_CELL } from "../constants.mjs";
import { neighborOf, inBounds } from "../../util/grid.mjs";

export function adjacentTree(state, worker, dir) {
  const cell = neighborOf(worker, dir);
  if (!cell || !inBounds(state.config.width, state.config.height, cell.x, cell.y)) return null;
  if (state.rows[cell.y][cell.x] !== TREE_CELL) return null;
  return state.treeByCell.get(`${cell.x},${cell.y}`) || null;
}
