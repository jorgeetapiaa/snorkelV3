#!/bin/bash
set -e
mkdir -p /app

cat > /app/package.json << 'PKG'
{
  "name": "terminal-board-game-api",
  "version": "1.0.0",
  "main": "server.js",
  "scripts": {
    "start": "node server.js"
  },
  "dependencies": {
    "better-sqlite3": "11.6.0",
    "express": "4.21.0"
  }
}
PKG

cat > /app/game-engine.js << 'ENGINE'
const SIZE = 10;
const FLEET = [5, 4, 3, 3, 2];
const games = new Map();

function createGame() {
  const id = `g_${Date.now()}_${Math.random().toString(36).slice(2, 9)}`;
  games.set(id, {
    id,
    boards: {},
    ships: {},
    sides: [],
    currentTurn: null,
    shots: [],
    gameOver: false,
    winner: null,
  });
  return { id };
}

function getGame(gameId) {
  const game = games.get(gameId);
  if (!game) throw new Error('Game not found');
  return game;
}

function _cells(row, col, length, orientation) {
  const out = [];
  for (let i = 0; i < length; i += 1) {
    out.push(orientation === 'horizontal' ? [row, col + i] : [row + i, col]);
  }
  return out;
}

function _inBounds(row, col) {
  return row >= 0 && row < SIZE && col >= 0 && col < SIZE;
}

function placeShips(gameId, playerId, placements) {
  const game = getGame(gameId);
  if (!Array.isArray(placements) || placements.length !== FLEET.length) {
    throw new Error('Invalid fleet');
  }
  const sortedLengths = placements.map((p) => p.length).sort((a, b) => a - b);
  const targetLengths = [...FLEET].sort((a, b) => a - b);
  if (JSON.stringify(sortedLengths) !== JSON.stringify(targetLengths)) {
    throw new Error('Invalid fleet lengths');
  }
  const board = Array.from({ length: SIZE }, () => Array(SIZE).fill(0));
  const ships = [];

  for (let idx = 0; idx < placements.length; idx += 1) {
    const { row, col, length, orientation } = placements[idx];
    if (orientation !== 'horizontal' && orientation !== 'vertical') {
      throw new Error('Invalid orientation');
    }
    const cells = _cells(row, col, length, orientation);
    for (const [r, c] of cells) {
      if (!_inBounds(r, c)) throw new Error('Out of bounds');
      if (board[r][c] !== 0) throw new Error('Overlap');
      board[r][c] = idx + 1;
    }
    ships.push(cells);
  }

  // Reject touching ships (orthogonal + diagonal).
  for (const shipCells of ships) {
    for (const [r, c] of shipCells) {
      for (let dr = -1; dr <= 1; dr += 1) {
        for (let dc = -1; dc <= 1; dc += 1) {
          if (dr === 0 && dc === 0) continue;
          const nr = r + dr;
          const nc = c + dc;
          if (!_inBounds(nr, nc)) continue;
          if (board[nr][nc] === 0) continue;
          const sameShip = shipCells.some(([sr, sc]) => sr === nr && sc === nc);
          if (!sameShip) throw new Error('Ships cannot touch');
        }
      }
    }
  }

  if (!game.sides.includes(playerId)) {
    if (game.sides.length >= 2) throw new Error('Game full');
    game.sides.push(playerId);
    if (game.sides.length === 2) game.currentTurn = game.sides[0];
  }
  game.boards[playerId] = board;
  game.ships[playerId] = ships;
}

function fireShot(gameId, row, col) {
  const game = getGame(gameId);
  if (game.gameOver) throw new Error('Game already finished');
  if (!_inBounds(row, col)) throw new Error('Out of bounds');
  const shooter = game.currentTurn;
  if (!shooter || game.sides.length !== 2) {
    throw new Error('Both players must place ships before shooting');
  }
  const target = game.sides[0] === shooter ? game.sides[1] : game.sides[0];
  const targetBoard = game.boards[target];
  if (!targetBoard) {
    throw new Error('Both players must place ships before shooting');
  }
  if (targetBoard[row][col] < 0) throw new Error('Cell already shot');

  let result = 'miss';
  const value = targetBoard[row][col];
  if (value > 0) {
    targetBoard[row][col] = -value;
    const ship = game.ships[target][value - 1];
    const sunk = ship.every(([sr, sc]) => targetBoard[sr][sc] < 0);
    result = sunk ? 'sink' : 'hit';
    const noShipsLeft = game.ships[target].every((shipCells) =>
      shipCells.every(([sr, sc]) => targetBoard[sr][sc] < 0)
    );
    if (noShipsLeft) {
      game.gameOver = true;
      game.winner = shooter;
    }
  } else {
    targetBoard[row][col] = -999;
  }

  game.shots.push({ shooter, row, col, result });
  game.currentTurn = target;
  return { result, gameOver: game.gameOver, winner: game.winner };
}

module.exports = { createGame, placeShips, fireShot, getGame, games };
ENGINE

cat > /app/server.js << 'SERVER'
const express = require('express');
const { createGame } = require('./game-engine');

const app = express();
app.use(express.json());

const PORT = process.env.PORT || 3000;
const players = new Map();
const games = new Map();

app.get('/health', (_req, res) => {
  res.status(200).json({ status: 'ok' });
});

app.post('/register', (req, res) => {
  const name = (req.body && req.body.name) || 'Player';
  const playerId = `pl_${Date.now()}_${Math.random().toString(36).slice(2, 9)}`;
  players.set(playerId, { id: playerId, name });
  res.status(201).json({ playerId, name });
});

app.post('/games', (req, res) => {
  const playerId = req.body && req.body.playerId;
  if (!playerId) return res.status(400).json({ error: 'playerId required' });
  const game = createGame();
  games.set(game.id, { player1Id: playerId, player2Id: null, status: 'waiting' });
  return res.status(201).json({ gameId: game.id, playerId, status: 'waiting' });
});

app.post('/games/:gameId/join', (req, res) => {
  const { gameId } = req.params;
  const playerId = req.body && req.body.playerId;
  if (!playerId) return res.status(400).json({ error: 'playerId required' });
  const game = games.get(gameId);
  if (!game) return res.status(404).json({ error: 'Game not found' });
  if (game.player2Id) return res.status(400).json({ error: 'Game full' });
  game.player2Id = playerId;
  game.status = 'active';
  return res.status(200).json({ gameId, status: 'active' });
});

app.get('/games/:gameId', (req, res) => {
  const { gameId } = req.params;
  const game = games.get(gameId);
  if (!game) return res.status(404).json({ error: 'Game not found' });
  return res.status(200).json({
    gameId,
    status: game.status,
    player1Id: game.player1Id,
    player2Id: game.player2Id,
  });
});

app.listen(PORT, () => {});
SERVER

cd /app
npm install --no-package-lock
