export const DIRS = {
  U: { dx: 0, dy: -1 },
  D: { dx: 0, dy: 1 },
  L: { dx: -1, dy: 0 },
  R: { dx: 1, dy: 0 },
};

export const DIR_NAMES = Object.keys(DIRS);

export function key(x, y) {
  return `${x},${y}`;
}

export function inBounds(width, height, x, y) {
  return x >= 0 && x < width && y >= 0 && y < height;
}

export function neighborOf(origin, dir) {
  const delta = DIRS[dir];
  if (!delta) return null;
  return { x: origin.x + delta.dx, y: origin.y + delta.dy };
}

export function cardinalNeighbors(cell) {
  return DIR_NAMES.map((dir) => ({ dir, x: cell.x + DIRS[dir].dx, y: cell.y + DIRS[dir].dy }));
}
