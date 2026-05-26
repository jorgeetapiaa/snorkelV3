import { neighbors, parseCell } from "./board.mjs";

function num(weights, name, fallback) {
  const value = weights?.[name];
  return Number.isFinite(value) ? value : fallback;
}

function edgeDistance(board, cell) {
  const { x, y } = parseCell(cell);
  return Math.min(x, y, board.width - 1 - x, board.height - 1 - y);
}

function frontierCount(board, cell, revealed) {
  return neighbors(board.width, board.height, cell).filter((other) => revealed.has(other)).length;
}

function cellScore(board, cell, revealed, strategy) {
  const weights = strategy.weights ?? {};
  const clue = board.clues[cell];
  const isMine = board.mines.includes(cell);
  return (
    (clue === 0 ? num(weights, "zero_bonus", 25) : num(weights, "number_bonus", 8) * (8 - clue))
    + num(weights, "frontier_bonus", 10) * frontierCount(board, cell, revealed)
    + edgeDistance(board, cell) * 2
    - num(weights, "edge_penalty", 2) * (edgeDistance(board, cell) === 0 ? 1 : 0)
    - num(weights, "risk_penalty", 80) * (isMine ? 1 : clue / 8)
  );
}

export function chooseCells(board, revealed, strategy, limit) {
  const openers = Array.isArray(strategy.opening_cells) ? strategy.opening_cells : [];
  const ordered = [];
  for (const cell of openers) {
    if (board.cells.includes(cell) && !ordered.includes(cell)) ordered.push(cell);
  }
  const ranked = board.cells
    .filter((cell) => !ordered.includes(cell))
    .sort((a, b) => cellScore(board, b, revealed, strategy) - cellScore(board, a, revealed, strategy) || a.localeCompare(b));
  return [...ordered, ...ranked].slice(0, limit);
}
