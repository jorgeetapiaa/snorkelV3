#!/usr/bin/env node

const blessed = require("blessed");
const API_BASE_URL = process.env.API_BASE_URL || "http://127.0.0.1:5000";

const BOARD_SIZE = 10;
const WATER_SYMBOL = ".";
const HIT_SYMBOL = "X";
const MISS_SYMBOL = "O";
const SINK_SYMBOL = "X";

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
 * (shot.row, shot.col) with the appropriate symbol.
 */
function updateGridWithShots(grid, shots) {
  for (const shot of shots) {
    if (
      shot.row >= 0 &&
      shot.row < BOARD_SIZE &&
      shot.col >= 0 &&
      shot.col < BOARD_SIZE
    ) {
      // TODO: set grid[shot.row][shot.col] to the correct symbol
      // based on shot.result ("hit", "miss", or "sink")
    }
  }
}

/**
 * Display content using a blessed terminal box, or fall back to plain stdout.
 */
function displayBoard(content) {
  if (process.stdout.isTTY) {
    const screen = blessed.screen({ smartCSR: true });
    const box = blessed.box({
      content,
      top: "center",
      left: "center",
      width: "shrink",
      height: "shrink",
      border: { type: "line" },
      style: { border: { fg: "cyan" } },
    });
    screen.append(box);
    screen.render();
    screen.destroy();
  } else {
    process.stdout.write(content + "\n");
  }
}

function parseArgs(argv) {
  const out = {};
  for (let i = 0; i < argv.length; i++) {
    const token = argv[i];
    if (token.startsWith("--")) {
      const key = token.slice(2);
      out[key] = argv[i + 1];
      i += 1;
    }
  }
  return out;
}

// TODO: implement runDemo — register two players, create/join a game, place
// ships, fire shots via the API, then render the board with the helpers above.

async function main() {
  const args = parseArgs(process.argv.slice(2));
  if (args.demo !== undefined || process.argv.includes("--demo")) {
    // TODO: call your runDemo function here
    console.error("Demo mode not yet implemented");
    process.exit(1);
  }
  console.error("Usage: node game-tui.js --demo");
  process.exit(1);
}

main().catch((err) => {
  console.error(err && err.stack ? err.stack : String(err));
  process.exit(1);
});
