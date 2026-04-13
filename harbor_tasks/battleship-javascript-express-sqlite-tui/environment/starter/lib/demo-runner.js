"use strict";

const { createEmptyGrid, formatGrid, updateGridWithShots } = require("./grid");
const { displayBoard } = require("./display");

/**
 * Intended for --demo: orchestrate API registration, placements, shots, then render.
 * Starter leaves this unwired; agents connect fetch + game loop here.
 */
async function runDemo() {
  // Example scaffolding only — replace with real API calls.
  const grid = createEmptyGrid();
  updateGridWithShots(grid, []);
  displayBoard(formatGrid("Board (placeholder)", grid));
}

module.exports = { runDemo };
