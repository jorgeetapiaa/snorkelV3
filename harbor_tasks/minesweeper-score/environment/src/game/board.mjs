import { shuffle } from "../util/rng.mjs";

export function cellId(x, y) {
  return `${x},${y}`;
}

export function allCells(width, height) {
  const cells = [];
  for (let y = 0; y < height; y += 1) {
    for (let x = 0; x < width; x += 1) cells.push(cellId(x, y));
  }
  return cells;
}

export function parseCell(id) {
  const [x, y] = String(id).split(",").map((part) => Number.parseInt(part, 10));
  return { x, y };
}

export function neighbors(width, height, id) {
  const { x, y } = parseCell(id);
  const out = [];
  for (let dy = -1; dy <= 1; dy += 1) {
    for (let dx = -1; dx <= 1; dx += 1) {
      if (dx === 0 && dy === 0) continue;
      const nx = x + dx;
      const ny = y + dy;
      if (nx >= 0 && nx < width && ny >= 0 && ny < height) out.push(cellId(nx, ny));
    }
  }
  return out;
}

export function buildBoard(width, height, mineCount, seed) {
  const cells = allCells(width, height);
  const mines = new Set(shuffle(cells, seed).slice(0, mineCount));
  const clues = Object.fromEntries(
    cells.map((cell) => [cell, neighbors(width, height, cell).filter((other) => mines.has(other)).length]),
  );
  return { width, height, mine_count: mineCount, cells, mines: [...mines].sort(), clues };
}
