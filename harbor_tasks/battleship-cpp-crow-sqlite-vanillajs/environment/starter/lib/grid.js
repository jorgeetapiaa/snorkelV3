"use strict";

const { BOARD_SIZE, WATER_SYMBOL } = require("./constants");
const { symbolForResult } = require("./symbols");

function createEmptyGrid() {
  return Array(BOARD_SIZE)
    .fill(null)
    .map(() => Array(BOARD_SIZE).fill(WATER_SYMBOL));
}

function formatGrid(title, grid) {
  const header =
    "   " + Array.from({ length: BOARD_SIZE }, (_, i) => i).join(" ");
  const rows = grid.map((row, i) => `${i}  ${row.join(" ")}`);
  return [title, "", header, ...rows].join("\n");
}

function updateGridWithShots(grid, shots) {
  for (const shot of shots) {
    if (
      shot.row >= 0 &&
      shot.row < BOARD_SIZE &&
      shot.col >= 0 &&
      shot.col < BOARD_SIZE
    ) {
      grid[shot.row][shot.col] = symbolForResult(shot.result);
    }
  }
}

module.exports = { createEmptyGrid, formatGrid, updateGridWithShots };
