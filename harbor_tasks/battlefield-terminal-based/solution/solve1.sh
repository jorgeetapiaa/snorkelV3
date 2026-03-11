#!/bin/bash
set -e

mkdir -p /app

cat > /app/package.json << 'EOF'
{
  "name": "battlefield-terminal-based",
  "version": "1.0.0",
  "description": "Terminal-based Battleship multiplayer API",
  "main": "server.js",
  "scripts": {
    "start": "node server.js"
  },
  "dependencies": {
    "better-sqlite3": "11.6.0",
    "express": "4.21.0"
  }
}
EOF

cat > /app/game-engine.js << 'EOF'
const BOARD_SIZE = 10;
const REQUIRED_FLEET = [5, 4, 3, 3, 2];

const games = new Map();

function createGame() {
  const id = `game_${Date.now()}_${Math.random().toString(36).slice(2, 10)}`;
  games.set(id, {
    id,
    players: [],
    boards: new Map(),
    ships: new Map(),
    placedPlayers: new Set(),
    currentTurn: null,
    gameOver: false,
    winner: null,
  });
  return id;
}

function getGameState(gameId) {
  const game = games.get(gameId);
  if (!game) {
    throw new Error("Game not found");
  }
  return game;
}

function normalizeFleet(placements) {
  return [...placements].map((p) => p.length).sort((a, b) => b - a);
}

function getShipCells(ship) {
  const cells = [];
  for (let i = 0; i < ship.length; i += 1) {
    const row = ship.orientation === "vertical" ? ship.row + i : ship.row;
    const col = ship.orientation === "horizontal" ? ship.col + i : ship.col;
    cells.push([row, col]);
  }
  return cells;
}

function validatePlacements(placements) {
  if (!Array.isArray(placements) || placements.length !== REQUIRED_FLEET.length) {
    throw new Error("Wrong number of ships");
  }

  const actual = normalizeFleet(placements);
  const expected = [...REQUIRED_FLEET].sort((a, b) => b - a);
  if (JSON.stringify(actual) !== JSON.stringify(expected)) {
    throw new Error("Wrong fleet composition");
  }

  const occupied = new Set();
  const shipsCells = [];

  for (const ship of placements) {
    const { row, col, length, orientation } = ship;
    if (!Number.isInteger(row) || !Number.isInteger(col) || !Number.isInteger(length)) {
      throw new Error("Invalid ship fields");
    }
    if (orientation !== "horizontal" && orientation !== "vertical") {
      throw new Error("Invalid orientation");
    }
    const cells = getShipCells(ship);
    for (const [r, c] of cells) {
      if (r < 0 || r >= BOARD_SIZE || c < 0 || c >= BOARD_SIZE) {
        throw new Error("Out of bounds");
      }
      const key = `${r},${c}`;
      if (occupied.has(key)) {
        throw new Error("Overlap");
      }
      occupied.add(key);
    }
    shipsCells.push(cells);
  }

  for (const cells of shipsCells) {
    for (const [r, c] of cells) {
      for (let dr = -1; dr <= 1; dr += 1) {
        for (let dc = -1; dc <= 1; dc += 1) {
          if (dr === 0 && dc === 0) {
            continue;
          }
          const nr = r + dr;
          const nc = c + dc;
          if (nr < 0 || nr >= BOARD_SIZE || nc < 0 || nc >= BOARD_SIZE) {
            continue;
          }
          const neighborIsSameShip = cells.some(([sr, sc]) => sr === nr && sc === nc);
          if (!neighborIsSameShip && occupied.has(`${nr},${nc}`)) {
            throw new Error("Ships adjacent");
          }
        }
      }
    }
  }

  return shipsCells;
}

function placeShips(gameId, playerId, placements) {
  const game = getGameState(gameId);
  if (typeof playerId !== "string" || playerId.length === 0) {
    throw new Error("Invalid player");
  }
  if (game.placedPlayers.has(playerId)) {
    throw new Error("Ships already placed for player");
  }

  const shipCells = validatePlacements(placements);
  const board = Array.from({ length: BOARD_SIZE }, () => Array(BOARD_SIZE).fill(0));
  const shipState = shipCells.map((cells, idx) => {
    const keySet = new Set();
    for (const [r, c] of cells) {
      board[r][c] = idx + 1;
      keySet.add(`${r},${c}`);
    }
    return { id: idx + 1, cells: keySet, hits: new Set() };
  });

  game.boards.set(playerId, board);
  game.ships.set(playerId, shipState);
  game.placedPlayers.add(playerId);
  if (!game.players.includes(playerId)) {
    game.players.push(playerId);
  }
  if (game.players.length === 2 && game.currentTurn === null) {
    game.currentTurn = game.players[0];
  }
}

function fireShot(gameId, row, col) {
  const game = getGameState(gameId);
  if (game.gameOver) {
    throw new Error("Game already finished");
  }
  if (!Number.isInteger(row) || !Number.isInteger(col) || row < 0 || row >= BOARD_SIZE || col < 0 || col >= BOARD_SIZE) {
    throw new Error("Invalid coordinates");
  }
  if (game.players.length !== 2 || game.placedPlayers.size !== 2) {
    throw new Error("Both players must place ships first");
  }

  const attacker = game.currentTurn;
  const defender = game.players.find((p) => p !== attacker);
  const board = game.boards.get(defender);
  const cell = board[row][col];

  if (cell < 0) {
    throw new Error("Cell already shot");
  }

  let result = "miss";
  if (cell > 0) {
    board[row][col] = -cell;
    const ship = game.ships.get(defender).find((s) => s.id === cell);
    ship.hits.add(`${row},${col}`);
    result = ship.hits.size === ship.cells.size ? "sink" : "hit";
  } else {
    board[row][col] = -99;
  }

  const defenderShips = game.ships.get(defender);
  const defenderAllSunk = defenderShips.every((ship) => ship.hits.size === ship.cells.size);
  if (defenderAllSunk) {
    game.gameOver = true;
    game.winner = attacker;
  } else {
    game.currentTurn = defender;
  }

  return {
    result,
    gameOver: game.gameOver,
    winner: game.gameOver ? game.winner : null,
  };
}

module.exports = {
  createGame,
  placeShips,
  fireShot,
  getGameState,
};
EOF

cd /app
npm install --no-package-lock
