#!/usr/bin/env bash
# Milestone 3: Node TUI.

set -euo pipefail

cat > /app/package.json << 'PKG'
{
  "name": "battleship-tui",
  "version": "1.0.0",
  "dependencies": {
    "@nestjs/common": "10.4.15",
    "@nestjs/core": "10.4.15",
    "@nestjs/platform-express": "10.4.15",
    "@types/better-sqlite3": "7.6.12",
    "@types/node": "22.10.5",
    "better-sqlite3": "11.7.0",
    "blessed": "0.1.81",
    "reflect-metadata": "0.2.2",
    "rxjs": "7.8.1",
    "ts-node": "10.9.2",
    "typescript": "5.7.3"
  }
}
PKG

cd /app && npm install --omit=dev

mkdir -p /app/lib

cat > /app/lib/env.js << 'ENVJS'
"use strict";

function getApiBaseUrl() {
  return process.env.API_BASE_URL || "http://127.0.0.1:5000";
}

module.exports = { getApiBaseUrl };
ENVJS

cat > /app/lib/constants.js << 'CONSTANTS'
"use strict";

const BOARD_SIZE = 10;
const WATER_SYMBOL = ".";
const HIT_SYMBOL = "X";
const MISS_SYMBOL = "O";
const SINK_SYMBOL = "X";

module.exports = {
  BOARD_SIZE,
  WATER_SYMBOL,
  HIT_SYMBOL,
  MISS_SYMBOL,
  SINK_SYMBOL,
};
CONSTANTS

cat > /app/lib/symbols.js << 'SYMBOLS'
"use strict";

const { WATER_SYMBOL, HIT_SYMBOL, MISS_SYMBOL, SINK_SYMBOL } = require("./constants");

function symbolForResult(result) {
  switch (result) {
    case "hit":  return HIT_SYMBOL;
    case "sink": return SINK_SYMBOL;
    case "miss": return MISS_SYMBOL;
    default:     return WATER_SYMBOL;
  }
}

module.exports = { symbolForResult };
SYMBOLS

cat > /app/lib/grid.js << 'GRID'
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
GRID

cat > /app/lib/display.js << 'DISPLAY'
"use strict";

const blessed = require("blessed");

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

module.exports = { displayBoard };
DISPLAY

cat > /app/lib/api-client.js << 'APICLIENT'
"use strict";

const { getApiBaseUrl } = require("./env");

async function callApi(path, method = "GET", body = undefined) {
  const options = { method, headers: {} };
  if (body !== undefined) {
    options.headers["Content-Type"] = "application/json";
    options.body = JSON.stringify(body);
  }
  const res = await fetch(`${getApiBaseUrl()}${path}`, options);
  const text = await res.text();
  let data;
  try {
    data = text ? JSON.parse(text) : {};
  } catch {
    data = { raw: text };
  }
  if (!res.ok) {
    console.error(JSON.stringify(data));
    process.exit(1);
  }
  return data;
}

module.exports = { callApi };
APICLIENT

cat > /app/lib/args.js << 'ARGS'
"use strict";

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

module.exports = { parseArgs };
ARGS

cat > /app/lib/fleet-data.js << 'FLEETDATA'
"use strict";

const FLEET_P1 = [
  { row: 0, col: 0, length: 5, orientation: "horizontal" },
  { row: 2, col: 0, length: 4, orientation: "horizontal" },
  { row: 4, col: 0, length: 3, orientation: "horizontal" },
  { row: 6, col: 0, length: 3, orientation: "horizontal" },
  { row: 8, col: 0, length: 2, orientation: "horizontal" },
];

const FLEET_P2 = [
  { row: 0, col: 6, length: 5, orientation: "vertical" },
  { row: 1, col: 8, length: 4, orientation: "vertical" },
  { row: 6, col: 6, length: 3, orientation: "vertical" },
  { row: 6, col: 8, length: 3, orientation: "vertical" },
  { row: 8, col: 1, length: 2, orientation: "horizontal" },
];

module.exports = { FLEET_P1, FLEET_P2 };
FLEETDATA

cat > /app/lib/demo-runner.js << 'DEMORUNNER'
"use strict";

const { callApi } = require("./api-client");
const { FLEET_P1, FLEET_P2 } = require("./fleet-data");
const { createEmptyGrid, formatGrid, updateGridWithShots } = require("./grid");
const { displayBoard } = require("./display");

async function runDemo() {
  const p1 = await callApi("/register", "POST", { name: "TUI_1" });
  const p2 = await callApi("/register", "POST", { name: "TUI_2" });
  const game1 = await callApi("/games", "POST", { playerId: p1.playerId });
  await callApi(`/games/${game1.gameId}/join`, "POST", { playerId: p2.playerId });
  await callApi(`/games/${game1.gameId}/place`, "POST", { playerId: p1.playerId, ships: FLEET_P1 });
  await callApi(`/games/${game1.gameId}/place`, "POST", { playerId: p2.playerId, ships: FLEET_P2 });

  const p2ShipCells = [
    [0, 6], [1, 6], [2, 6], [3, 6], [4, 6],
    [1, 8], [2, 8], [3, 8], [4, 8],
    [6, 6], [7, 6], [8, 6],
    [6, 8], [7, 8], [8, 8],
    [8, 1], [8, 2],
  ];
  const p2MissCells = [
    [9, 9], [9, 8], [9, 7], [9, 6], [9, 5], [9, 4], [9, 3], [9, 2], [9, 1],
    [7, 9], [6, 9], [5, 9], [4, 9], [3, 9], [2, 9], [1, 9], [0, 9],
  ];
  const p1Shots = [];
  let gameOver = false;
  let winner = null;
  for (let idx = 0; idx < p2ShipCells.length; idx++) {
    const [row, col] = p2ShipCells[idx];
    const shot = await callApi(`/games/${game1.gameId}/shots`, "POST", {
      playerId: p1.playerId,
      row,
      col,
    });
    p1Shots.push({ row, col, result: shot.result });
    gameOver = shot.gameOver;
    winner = shot.winner;
    if (gameOver) break;
    const [mr, mc] = p2MissCells[idx % p2MissCells.length];
    const p2Shot = await callApi(`/games/${game1.gameId}/shots`, "POST", {
      playerId: p2.playerId,
      row: mr,
      col: mc,
    });
    gameOver = p2Shot.gameOver;
    winner = p2Shot.winner;
    if (gameOver) break;
  }

  const grid = createEmptyGrid();
  updateGridWithShots(grid, p1Shots);
  const boardText = formatGrid("Battleship - Target Board", grid);
  const footer = `\nWinner: ${winner || "N/A"}\n(. = water, O = miss, X = hit/sink)`;
  displayBoard(boardText + footer);
  process.exit(0);
}

module.exports = { runDemo };
DEMORUNNER

cat > /app/game-tui.js << 'TUI'
#!/usr/bin/env node
"use strict";

const { parseArgs } = require("./lib/args");
const { runDemo } = require("./lib/demo-runner");

async function main() {
  const args = parseArgs(process.argv.slice(2));
  if (args.demo !== undefined || process.argv.includes("--demo")) {
    return runDemo();
  }
  console.error("Usage: node game-tui.js --demo");
  process.exit(1);
}

main().catch((err) => {
  console.error(err && err.stack ? err.stack : String(err));
  process.exit(1);
});
TUI

chmod +x /app/game-tui.js
