import { DIRECTION_OPPOSITE, DIRECTION_VECTORS } from "../world/catNames.mjs";
import { TILE_TYPES, isBuildingTile } from "../world/tiles.mjs";

export function inBounds(state, x, y) {
  return x >= 0 && y >= 0 && x < state.width && y < state.height;
}

export function tileAt(state, x, y) {
  return state.tiles[y][x];
}

export function computeIntents(state, cats) {
  const intents = new Map();
  for (const cat of cats) {
    if (cat.state === "arrived" || cat.state === "dead") {
      continue;
    }
    if (cat.state === "stomping") {
      intents.set(cat.id, { kind: "stomp_floor", endPosition: [...cat.position] });
      continue;
    }
    if (cat.state === "stuck_mud") {
      intents.set(cat.id, { kind: "wait_mud", endPosition: [...cat.position] });
      continue;
    }
    const [dx, dy] = DIRECTION_VECTORS[cat.direction];
    const tx = cat.position[0] + dx;
    const ty = cat.position[1] + dy;
    if (!inBounds(state, tx, ty) || tileAt(state, tx, ty).type === TILE_TYPES.BOULDER) {
      intents.set(cat.id, { kind: "blocked", endPosition: [...cat.position] });
      continue;
    }
    intents.set(cat.id, { kind: "move", endPosition: [tx, ty], targetPosition: [tx, ty] });
  }
  return intents;
}

export function reverseDirection(direction) {
  return DIRECTION_OPPOSITE[direction];
}

export function destinationKindOf(state, x, y, catColor) {
  const tile = tileAt(state, x, y);
  if (tile.type === TILE_TYPES.BED) {
    return tile.color === catColor ? "matching_bed" : "other_bed";
  }
  if (tile.type === TILE_TYPES.MUD) return "mud";
  if (tile.type === TILE_TYPES.SPIKE) return "spike";
  if (isBuildingTile(tile.type)) return "building";
  return "empty";
}
