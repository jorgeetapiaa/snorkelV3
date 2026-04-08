"use strict";

const { BOARD_SIZE, WATER_SYMBOL } = require("./constants");
const { symbolForResult } = require("./symbols");

/**
 * Create a fresh 10x10 grid filled with water symbols.
 */
function createEmptyGrid() {
  return Array(BOARD_SIZE)
    .fill(null)
    .map(() => Array(BOARD_SIZE).fill(WATER_SYMBOL));
}

/**
 * Format a grid array into a displayable string with column headers and row
 * numbers.
 */
function formatGrid(title, grid) {
  const header =
    "   " + Array.from({ length: BOARD_SIZE }, (_, i) => i).join(" ");
  const rows = grid.map((row, i) => `${i}  ${row.join(" ")}`);
  return [title, "", header, ...rows].join("\n");
}

/**
 * Apply shot results to a grid. Iterates each shot and updates the cell at
 * (shot.row, shot.col) with the appropriate symbol via symbolForResult.
 */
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
