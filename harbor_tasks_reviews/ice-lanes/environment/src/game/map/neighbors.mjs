import { DIRS } from "../constants.mjs";

export function stepFrom(pos, dir) {
  const delta = DIRS[dir];
  if (!delta) return null;
  return { x: pos.x + delta.dx, y: pos.y + delta.dy };
}

export function fourNeighbors(pos) {
  return Object.entries(DIRS).map(([dir, delta]) => ({ dir, x: pos.x + delta.dx, y: pos.y + delta.dy }));
}

export function eightNeighbors(pos) {
  const rows = [];
  for (let dy = -1; dy <= 1; dy += 1) {
    for (let dx = -1; dx <= 1; dx += 1) {
      if (dx || dy) rows.push({ x: pos.x + dx, y: pos.y + dy });
    }
  }
  return rows;
}
