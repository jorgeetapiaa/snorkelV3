#!/bin/bash
set -e
mkdir -p /app

# package.json with pinned deps (used by M2 and M3)
cat > /app/package.json << 'PKG'
{
  "name": "battleship-multiplayer",
  "version": "1.0.0",
  "main": "server.js",
  "dependencies": {
    "express": "4.21.0",
    "better-sqlite3": "11.6.0"
  }
}
PKG

# Game engine: 10x10, fleet 5,4,3,3,2; createGame, placeShips, fireShot
cat > /app/game-engine.js << 'ENGINE'
const SHIP_LENGTHS = [5, 4, 3, 3, 2];
const SIZE = 10;

function createGame() {
  const gameId = 'g_' + Date.now() + '_' + Math.random().toString(36).slice(2, 9);
  const state = {
    id: gameId,
    boards: { p1: null, p2: null },
    ships: { p1: [], p2: [] },
    shots: { p1: [], p2: [] },
    currentTurn: 'p1',
    gameOver: false,
    winner: null,
  };
  games.set(gameId, state);
  return gameId;
}

const games = new Map();
function getGame(gameId) {
  const g = games.get(gameId);
  if (!g) throw new Error('Game not found');
  return g;
}

function isAdjacent(r1, c1, r2, c2) {
  return Math.abs(r1 - r2) <= 1 && Math.abs(c1 - c2) <= 1;
}

function cellsForPlacement(row, col, length, orientation) {
  const cells = [];
  for (let i = 0; i < length; i++) {
    if (orientation === 'horizontal') cells.push([row, col + i]);
    else cells.push([row + i, col]);
  }
  return cells;
}

function placeShips(gameId, playerId, placements) {
  const g = getGame(gameId);
  if (placements.length !== SHIP_LENGTHS.length) throw new Error('Wrong number of ships');
  const board = Array(SIZE).fill(null).map(() => Array(SIZE).fill(0));
  const ships = [];
  const used = new Set();
  for (let i = 0; i < placements.length; i++) {
    const { row, col, length, orientation } = placements[i];
    if (length !== SHIP_LENGTHS[i]) throw new Error('Wrong ship length');
    if (orientation !== 'horizontal' && orientation !== 'vertical') throw new Error('Invalid orientation');
    const cells = cellsForPlacement(row, col, length, orientation);
    for (const [r, c] of cells) {
      if (r < 0 || r >= SIZE || c < 0 || c >= SIZE) throw new Error('Out of bounds');
      if (board[r][c]) throw new Error('Overlap');
      const key = r + ',' + c;
      used.add(key);
      board[r][c] = i + 1;
    }
    ships.push(cells);
  }
  for (const ship of ships) {
    for (const [r, c] of ship) {
      for (let dr = -1; dr <= 1; dr++) {
        for (let dc = -1; dc <= 1; dc++) {
          if (dr === 0 && dc === 0) continue;
          const nr = r + dr, nc = c + dc;
          if (nr >= 0 && nr < SIZE && nc >= 0 && nc < SIZE && board[nr][nc] > 0) {
            const sameShip = ship.some(([sr, sc]) => sr === nr && sc === nc);
            if (!sameShip) throw new Error('Ships adjacent');
          }
        }
      }
    }
  }
  g.boards[playerId] = board;
  g.ships[playerId] = ships;
}

function fireShot(gameId, row, col) {
  const g = getGame(gameId);
  if (g.gameOver) throw new Error('Game over');
  const attacker = g.currentTurn;
  const defender = attacker === 'p1' ? 'p2' : 'p1';
  const board = g.boards[defender];
  if (!board) throw new Error('Ships not placed');
  if (row < 0 || row >= SIZE || col < 0 || col >= SIZE) throw new Error('Out of bounds');
  if (g.shots[attacker].some((s) => s.row === row && s.col === col)) {
    throw new Error('Already shot here');
  }
  const cell = board[row][col];
  let result = 'miss';
  if (cell > 0) {
    board[row][col] = -cell;
    const shipIndex = cell - 1;
    const ship = g.ships[defender][shipIndex];
    const allHit = ship.every(([r, c]) => board[r][c] < 0);
    result = allHit ? 'sink' : 'hit';
    if (g.ships[defender].every((shipCells) => shipCells.every(([r, c]) => board[r][c] < 0))) {
      g.gameOver = true;
      g.winner = attacker;
    }
  }
  g.shots[attacker].push({ row, col, result });
  g.currentTurn = defender;
  return { result, gameOver: g.gameOver, winner: g.winner };
}

module.exports = { createGame, placeShips, fireShot, getGame, games };
ENGINE

cd /app && npm install --no-package-lock 2>/dev/null || true
