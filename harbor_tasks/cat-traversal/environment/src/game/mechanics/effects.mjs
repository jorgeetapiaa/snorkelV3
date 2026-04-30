import { SPIKE_MULTIPLIER, TILE_TYPES } from "../world/tiles.mjs";

export function applySpike(cat) {
  const before = cat.power;
  const after = Math.floor(cat.power * SPIKE_MULTIPLIER);
  cat.power = after;
  return { before, after };
}

export function consumeTile(state, x, y) {
  state.tiles[y][x] = { x, y, type: TILE_TYPES.EMPTY };
}

export function clearBuildingTile(state, x, y) {
  state.tiles[y][x] = { x, y, type: TILE_TYPES.EMPTY };
}
