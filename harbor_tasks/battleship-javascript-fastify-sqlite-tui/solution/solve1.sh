#!/usr/bin/env bash
# Milestone 1: Game engine, SQLite persistence, Fastify API.

set -euo pipefail
mkdir -p /app /app/data /app/output

cat > /app/game_engine.js << 'ENGINE'
"use strict";

const SIZE = 10;
const FLEET = [5, 4, 3, 3, 2];
const games = {};

let _idCounter = 0;
function _randomId() {
  _idCounter++;
  return "g_" + Date.now() + "_" + _idCounter + "_" + Math.random().toString(36).slice(2, 11);
}

function createGame() {
  const gameId = _randomId();
  games[gameId] = {
    id: gameId,
    boards: {},
    ships: {},
    sides: [],
    currentTurn: null,
    shots: [],
    gameOver: false,
    winner: null,
  };
  return { id: gameId };
}

function getGame(gameId) {
  if (!games[gameId]) throw new Error("Game not found");
  return games[gameId];
}

function _cells(row, col, length, orientation) {
  const out = [];
  for (let i = 0; i < length; i++) {
    if (orientation === "horizontal") {
      out.push([row, col + i]);
    } else {
      out.push([row + i, col]);
    }
  }
  return out;
}

function _inBounds(row, col) {
  return row >= 0 && row < SIZE && col >= 0 && col < SIZE;
}

function placeShips(gameId, playerId, placements) {
  const game = getGame(gameId);
  if (!Array.isArray(placements) || placements.length !== FLEET.length) {
    throw new Error("Invalid fleet");
  }
  const expectedLens = [...FLEET].sort((a, b) => b - a);
  const gotLens = placements.map((p) => p.length).sort((a, b) => b - a);
  if (gotLens.length !== expectedLens.length || gotLens.some((v, i) => v !== expectedLens[i])) {
    throw new Error("Invalid fleet lengths");
  }
  const board = Array.from({ length: SIZE }, () => new Array(SIZE).fill(0));
  const ships = [];

  for (let idx = 0; idx < placements.length; idx++) {
    const p = placements[idx];
    const row = p.row;
    const col = p.col;
    const length = p.length;
    const orientation = p.orientation || "horizontal";
    if (orientation !== "horizontal" && orientation !== "vertical") {
      throw new Error("Invalid orientation");
    }
    const cells = _cells(row, col, length, orientation);
    for (const [r, c] of cells) {
      if (!_inBounds(r, c)) throw new Error("Out of bounds");
      if (board[r][c] !== 0) throw new Error("Overlap");
      board[r][c] = idx + 1;
    }
    ships.push(cells);
  }

  for (const shipCells of ships) {
    for (const [r, c] of shipCells) {
      for (let dr = -1; dr <= 1; dr++) {
        for (let dc = -1; dc <= 1; dc++) {
          if (dr === 0 && dc === 0) continue;
          const nr = r + dr;
          const nc = c + dc;
          if (!_inBounds(nr, nc)) continue;
          if (board[nr][nc] === 0) continue;
          const found = shipCells.some(([sr, sc]) => sr === nr && sc === nc);
          if (!found) throw new Error("Ships cannot touch");
        }
      }
    }
  }

  if (!game.sides.includes(playerId)) {
    if (game.sides.length >= 2) throw new Error("Game full");
    game.sides.push(playerId);
    if (game.sides.length === 2) {
      game.currentTurn = game.sides[0];
    }
  }
  game.boards[playerId] = board;
  game.ships[playerId] = ships;
}

function fireShot(gameId, row, col) {
  const game = getGame(gameId);
  if (game.gameOver) throw new Error("Game already finished");
  if (!_inBounds(row, col)) throw new Error("Out of bounds");
  const shooter = game.currentTurn;
  if (!shooter || game.sides.length !== 2) {
    throw new Error("Both players must place ships before shooting");
  }
  const target = game.sides[0] === shooter ? game.sides[1] : game.sides[0];
  const targetBoard = game.boards[target];
  if (!targetBoard) throw new Error("Both players must place ships before shooting");
  if (targetBoard[row][col] < 0) throw new Error("Cell already shot");

  let result = "miss";
  const value = targetBoard[row][col];
  if (value > 0) {
    targetBoard[row][col] = -value;
    const ship = game.ships[target][value - 1];
    const sunk = ship.every(([sr, sc]) => targetBoard[sr][sc] < 0);
    result = sunk ? "sink" : "hit";
    const noShipsLeft = game.ships[target].every((s) =>
      s.every(([sr, sc]) => targetBoard[sr][sc] < 0)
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
  return {
    result,
    game_over: game.gameOver,
    winner: game.winner,
  };
}

module.exports = { createGame, getGame, placeShips, fireShot };
module.exports.create_game = createGame;
module.exports.place_ships = placeShips;
module.exports.fire_shot = fireShot;
ENGINE

cat > /app/db.js << 'DBJS'
"use strict";

const path = require("path");
const fs = require("fs");
const Database = require("better-sqlite3");

const DATA_DIR = "/app/data";
const DB_PATH = path.join(DATA_DIR, "games.db");

let _db = null;

function getDb() {
  if (!_db) {
    fs.mkdirSync(DATA_DIR, { recursive: true });
    _db = new Database(DB_PATH);
    _db.pragma("journal_mode = WAL");
  }
  return _db;
}

function initDb() {
  const db = getDb();
  db.exec(`
    CREATE TABLE IF NOT EXISTS players (
      id TEXT PRIMARY KEY,
      name TEXT NOT NULL
    );
    CREATE TABLE IF NOT EXISTS games (
      id TEXT PRIMARY KEY,
      player1_id TEXT NOT NULL,
      player2_id TEXT,
      state TEXT NOT NULL
    );
    CREATE TABLE IF NOT EXISTS shots (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      game_id TEXT NOT NULL,
      shooter_id TEXT NOT NULL,
      row INTEGER NOT NULL,
      col INTEGER NOT NULL,
      result TEXT NOT NULL
    );
    CREATE TABLE IF NOT EXISTS scores (
      player_id TEXT PRIMARY KEY,
      wins INTEGER NOT NULL DEFAULT 0,
      total_games INTEGER NOT NULL DEFAULT 0
    );
  `);
}

function insertPlayer(playerId, name) {
  const db = getDb();
  db.prepare("INSERT OR IGNORE INTO players (id, name) VALUES (?, ?)").run(playerId, name);
}

function createGameRecord(gameId, player1Id) {
  const db = getDb();
  db.prepare("INSERT INTO games (id, player1_id, player2_id, state) VALUES (?, ?, ?, ?)").run(
    gameId, player1Id, null, "waiting"
  );
}

function joinGameRecord(gameId, player2Id) {
  const db = getDb();
  db.prepare("UPDATE games SET player2_id = ?, state = ? WHERE id = ?").run(
    player2Id, "active", gameId
  );
}

function getGameRecord(gameId) {
  const db = getDb();
  const row = db.prepare("SELECT id, player1_id, player2_id, state FROM games WHERE id = ?").get(gameId);
  if (!row) return null;
  return {
    id: row.id,
    player1_id: row.player1_id,
    player2_id: row.player2_id,
    state: row.state,
  };
}

function recordShot(gameId, shooterId, row, col, result) {
  const db = getDb();
  db.prepare("INSERT INTO shots (game_id, shooter_id, row, col, result) VALUES (?, ?, ?, ?, ?)").run(
    gameId, shooterId, row, col, result
  );
}

function getHistory(gameId) {
  const db = getDb();
  const rows = db.prepare("SELECT shooter_id, row, col, result FROM shots WHERE game_id = ? ORDER BY id ASC").all(gameId);
  return rows.map((r) => ({
    shooterId: r.shooter_id,
    row: r.row,
    col: r.col,
    result: r.result,
  }));
}

function markFinished(gameId) {
  const db = getDb();
  db.prepare("UPDATE games SET state = ? WHERE id = ?").run("finished", gameId);
}

function updateScores(winnerId, loserId) {
  const db = getDb();
  db.prepare(
    `INSERT INTO scores (player_id, wins, total_games) VALUES (?, 1, 1)
     ON CONFLICT(player_id) DO UPDATE SET wins = wins + 1, total_games = total_games + 1`
  ).run(winnerId);
  db.prepare(
    `INSERT INTO scores (player_id, wins, total_games) VALUES (?, 0, 1)
     ON CONFLICT(player_id) DO UPDATE SET total_games = total_games + 1`
  ).run(loserId);
}

function getScores() {
  const db = getDb();
  const rows = db.prepare(`
    SELECT p.id, p.name, COALESCE(s.wins, 0) as wins, COALESCE(s.total_games, 0) as total_games
    FROM players p
    LEFT JOIN scores s ON s.player_id = p.id
    ORDER BY p.id ASC
  `).all();
  return rows.map((r) => ({
    playerId: r.id,
    name: r.name,
    wins: r.wins,
    totalGames: r.total_games,
  }));
}

module.exports = {
  initDb,
  insertPlayer,
  createGameRecord,
  joinGameRecord,
  getGameRecord,
  recordShot,
  getHistory,
  markFinished,
  updateScores,
  getScores,
};
DBJS

cat > /app/server.js << 'SERVER'
"use strict";

const fastify = require("fastify")({ logger: false });
const { createGame, placeShips, fireShot, getGame } = require("./game_engine");
const db = require("./db");

db.initDb();

function _randomPlayerId() {
  return "pl_" + Date.now() + "_" + Math.random().toString(36).slice(2, 11);
}

function sideForPlayer(record, playerId) {
  if (!record) return null;
  if (record.player1_id === playerId) return "p1";
  if (record.player2_id === playerId) return "p2";
  return null;
}

function sideToPlayer(record, side) {
  return side === "p1" ? record.player1_id : record.player2_id;
}

fastify.get("/health", async () => {
  return { status: "ok" };
});

fastify.post("/register", async (request, reply) => {
  const name = (request.body && request.body.name) || "Player";
  const playerId = _randomPlayerId();
  db.insertPlayer(playerId, name);
  reply.code(201);
  return { playerId, name };
});

fastify.post("/games", async (request, reply) => {
  const playerId = request.body && request.body.playerId;
  if (!playerId) {
    reply.code(400);
    return { error: "playerId required" };
  }
  db.insertPlayer(playerId, playerId);
  const game = createGame();
  const gameId = game.id;
  db.createGameRecord(gameId, playerId);
  reply.code(201);
  return { gameId, playerId, status: "waiting" };
});

fastify.post("/games/:gameId/join", async (request, reply) => {
  const { gameId } = request.params;
  const playerId = request.body && request.body.playerId;
  if (!playerId) {
    reply.code(400);
    return { error: "playerId required" };
  }
  const record = db.getGameRecord(gameId);
  if (!record) {
    reply.code(404);
    return { error: "Game not found" };
  }
  if (record.player2_id) {
    reply.code(400);
    return { error: "Game full" };
  }
  db.insertPlayer(playerId, playerId);
  db.joinGameRecord(gameId, playerId);
  return { gameId, status: "active" };
});

fastify.post("/games/:gameId/place", async (request, reply) => {
  const { gameId } = request.params;
  const playerId = request.body && request.body.playerId;
  const ships = request.body && request.body.ships;
  if (!playerId || !ships) {
    reply.code(400);
    return { error: "playerId and ships required" };
  }
  const record = db.getGameRecord(gameId);
  const side = sideForPlayer(record, playerId);
  if (!record || !side) {
    reply.code(404);
    return { error: "Game or player not found" };
  }
  try {
    placeShips(gameId, side, ships);
    return { ok: true };
  } catch (e) {
    reply.code(400);
    return { error: e.message };
  }
});

fastify.post("/games/:gameId/shots", async (request, reply) => {
  const { gameId } = request.params;
  const playerId = request.body && request.body.playerId;
  const row = request.body && request.body.row;
  const col = request.body && request.body.col;
  if (playerId == null || row == null || col == null) {
    reply.code(400);
    return { error: "playerId, row, col required" };
  }
  const record = db.getGameRecord(gameId);
  const playerSide = sideForPlayer(record, playerId);
  if (!record || !playerSide) {
    reply.code(404);
    return { error: "Game or player not found" };
  }
  try {
    const gameState = getGame(gameId);
    if (gameState.currentTurn !== playerSide) {
      reply.code(400);
      return { error: "Not your turn" };
    }
    const shotResult = fireShot(gameId, row, col);
    db.recordShot(gameId, playerId, row, col, shotResult.result);

    let winnerPlayerId = null;
    if (shotResult.game_over && shotResult.winner) {
      winnerPlayerId = sideToPlayer(record, shotResult.winner);
      const loserSide = shotResult.winner === "p1" ? "p2" : "p1";
      const loserPlayerId = sideToPlayer(record, loserSide);
      db.updateScores(winnerPlayerId, loserPlayerId);
      db.markFinished(gameId);
    }
    return {
      result: shotResult.result,
      gameOver: Boolean(shotResult.game_over),
      winner: winnerPlayerId,
    };
  } catch (e) {
    reply.code(400);
    return { error: e.message };
  }
});

fastify.get("/games/:gameId", async (request, reply) => {
  const { gameId } = request.params;
  const record = db.getGameRecord(gameId);
  if (!record) {
    reply.code(404);
    return { error: "Game not found" };
  }
  let currentTurnPlayer = null;
  try {
    const game = getGame(gameId);
    currentTurnPlayer = sideToPlayer(record, game.currentTurn);
  } catch (_e) {
    reply.code(404);
    return { error: "Game not found" };
  }
  return {
    gameId: record.id,
    status: record.state,
    player1Id: record.player1_id,
    player2Id: record.player2_id,
    currentTurn: currentTurnPlayer,
  };
});

fastify.get("/games/:gameId/history", async (request, reply) => {
  const { gameId } = request.params;
  const record = db.getGameRecord(gameId);
  if (!record) {
    reply.code(404);
    return { error: "Game not found" };
  }
  const history = db.getHistory(gameId);
  return { gameId, history };
});

fastify.get("/scores", async () => {
  return { scores: db.getScores() };
});

fastify.setNotFoundHandler(async (_request, reply) => {
  reply.code(404);
  return { error: "Not found" };
});

const port = parseInt(process.env.PORT || "5000", 10);
fastify.listen({ port, host: "0.0.0.0" }).then(() => {
  console.log(`Server listening on 0.0.0.0:${port}`);
});
SERVER
