"use strict";

const { BOARD_SIZE, WATER_SYMBOL } = require("./constants");
const { inBounds } = require("./coords");
const { resultToSymbol } = require("./shot-symbols");

/**
 * Create a fresh BOARD_SIZE grid filled with water symbols.
 */
function createEmptyGrid() {
  return Array(BOARD_SIZE)
    .fill(null)
    .map(() => Array(BOARD_SIZE).fill(WATER_SYMBOL));
}

/**
 * Format a grid array into a displayable string with column headers and row labels.
 */
function formatGrid(title, grid) {
  const header =
    "   " + Array.from({ length: BOARD_SIZE }, (_, i) => i).join(" ");
  const rows = grid.map((row, i) => `${i}  ${row.join(" ")}`);
  return [title, "", header, ...rows].join("\n");
}

/**
 * Apply shot results to a grid.
 * @param {string[][]} grid
 * @param {{ row: number, col: number, result: string }[]} shots
 */
function updateGridWithShots(grid, shots) {
  for (const shot of shots) {
    if (inBounds(shot.row, shot.col, BOARD_SIZE)) {
      const sym = resultToSymbol(shot.result);
      if (sym) {
        grid[shot.row][shot.col] = sym;
      }
    }
  }
}

module.exports = {
  createEmptyGrid,
  formatGrid,
  updateGridWithShots,
};
