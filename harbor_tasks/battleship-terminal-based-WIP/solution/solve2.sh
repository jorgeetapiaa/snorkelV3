#!/bin/bash
set -e

mkdir -p /app/data

cat > /app/db.js << 'EOF'
const fs = require("fs");
const path = require("path");
const Database = require("better-sqlite3");

const dataDir = path.join("/app", "data");
if (!fs.existsSync(dataDir)) {
  fs.mkdirSync(dataDir, { recursive: true });
}
const dbPath = path.join(dataDir, "games.db");
const db = new Database(dbPath);

function initSchema() {
  db.exec(`
    CREATE TABLE IF NOT EXISTS players (
      id TEXT PRIMARY KEY,
      name TEXT NOT NULL
    );

    CREATE TABLE IF NOT EXISTS games (
      id TEXT PRIMARY KEY,
      player1_id TEXT NOT NULL,
      player2_id TEXT,
      status TEXT NOT NULL CHECK(status IN ('waiting', 'active', 'finished'))
    );

    CREATE TABLE IF NOT EXISTS shots (
      game_id TEXT NOT NULL,
      row INTEGER NOT NULL,
      col INTEGER NOT NULL,
      result TEXT,
      player_id TEXT
    );

    CREATE TABLE IF NOT EXISTS scores (
      player_id TEXT PRIMARY KEY,
      wins INTEGER NOT NULL DEFAULT 0,
      total_games INTEGER NOT NULL DEFAULT 0
    );
  `);
}

function ensurePlayer(playerId, name) {
  db.prepare(
    "INSERT OR IGNORE INTO players (id, name) VALUES (?, ?)"
  ).run(playerId, name);
}

function createGameRow(gameId, playerId) {
  db.prepare(
    "INSERT INTO games (id, player1_id, player2_id, status) VALUES (?, ?, NULL, 'waiting')"
  ).run(gameId, playerId);
}

function joinGameRow(gameId, playerId) {
  db.prepare(
    "UPDATE games SET player2_id = ?, status = 'active' WHERE id = ? AND player2_id IS NULL"
  ).run(playerId, gameId);
}

function markFinished(gameId) {
  db.prepare("UPDATE games SET status = 'finished' WHERE id = ?").run(gameId);
}

function getGame(gameId) {
  return db.prepare("SELECT * FROM games WHERE id = ?").get(gameId);
}

function recordShot(gameId, row, col, result, playerId) {
  db.prepare(
    "INSERT INTO shots (game_id, row, col, result, player_id) VALUES (?, ?, ?, ?, ?)"
  ).run(gameId, row, col, result, playerId);
}

function updateScoresOnFinish(winnerId, player1Id, player2Id) {
  const tx = db.transaction(() => {
    db.prepare(
      "INSERT INTO scores (player_id, wins, total_games) VALUES (?, 1, 1) ON CONFLICT(player_id) DO UPDATE SET wins = wins + 1, total_games = total_games + 1"
    ).run(winnerId);
    const loserId = winnerId === player1Id ? player2Id : player1Id;
    db.prepare(
      "INSERT INTO scores (player_id, wins, total_games) VALUES (?, 0, 1) ON CONFLICT(player_id) DO UPDATE SET total_games = total_games + 1"
    ).run(loserId);
  });
  tx();
}

function getScores() {
  return db.prepare(`
    SELECT p.id AS player_id, p.name AS name, COALESCE(s.wins, 0) AS wins, COALESCE(s.total_games, 0) AS total_games
    FROM players p
    LEFT JOIN scores s ON s.player_id = p.id
    ORDER BY wins DESC, total_games DESC, p.id ASC
  `).all();
}

initSchema();

module.exports = {
  db,
  initSchema,
  ensurePlayer,
  createGameRow,
  joinGameRow,
  markFinished,
  getGame,
  recordShot,
  updateScoresOnFinish,
  getScores,
};
EOF

# Force DB/module initialization during solve stage so milestone 2 artifacts
# (data directory + games.db schema) exist even before server startup.
node -e "require('/app/db.js')"
