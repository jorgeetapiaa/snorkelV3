#!/bin/bash
set -e
mkdir -p /app/data

cat > /app/db.js << 'DBJS'
const fs = require('fs');
const path = require('path');
const Database = require('better-sqlite3');

const dataDir = path.join('/app', 'data');
if (!fs.existsSync(dataDir)) fs.mkdirSync(dataDir, { recursive: true });
const dbPath = path.join(dataDir, 'games.db');
const db = new Database(dbPath);

db.exec(`
  CREATE TABLE IF NOT EXISTS players (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL
  );

  CREATE TABLE IF NOT EXISTS games (
    id TEXT PRIMARY KEY,
    player1_id TEXT NOT NULL,
    player2_id TEXT,
    state TEXT NOT NULL,
    FOREIGN KEY (player1_id) REFERENCES players(id),
    FOREIGN KEY (player2_id) REFERENCES players(id)
  );

  CREATE TABLE IF NOT EXISTS shots (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    game_id TEXT NOT NULL,
    shooter_id TEXT NOT NULL,
    row INTEGER NOT NULL,
    col INTEGER NOT NULL,
    result TEXT NOT NULL,
    FOREIGN KEY (game_id) REFERENCES games(id)
  );

  CREATE TABLE IF NOT EXISTS scores (
    player_id TEXT PRIMARY KEY,
    wins INTEGER NOT NULL DEFAULT 0,
    total_games INTEGER NOT NULL DEFAULT 0,
    FOREIGN KEY (player_id) REFERENCES players(id)
  );
`);

function insertPlayer(id, name) {
  db.prepare('INSERT OR IGNORE INTO players (id, name) VALUES (?, ?)').run(id, name);
}

function createGameRecord(id, player1Id) {
  db.prepare(
    'INSERT INTO games (id, player1_id, player2_id, state) VALUES (?, ?, ?, ?)'
  ).run(id, player1Id, null, 'waiting');
}

function joinGameRecord(id, player2Id) {
  db.prepare('UPDATE games SET player2_id = ?, state = ? WHERE id = ?').run(
    player2Id,
    'active',
    id
  );
}

function getGameRecord(id) {
  return db.prepare('SELECT * FROM games WHERE id = ?').get(id);
}

function recordShot(gameId, shooterId, row, col, result) {
  db.prepare(
    'INSERT INTO shots (game_id, shooter_id, row, col, result) VALUES (?, ?, ?, ?, ?)'
  ).run(gameId, shooterId, row, col, result);
}

function getHistory(gameId) {
  return db
    .prepare(
      'SELECT shooter_id, row, col, result FROM shots WHERE game_id = ? ORDER BY id ASC'
    )
    .all(gameId);
}

function markFinished(gameId) {
  db.prepare('UPDATE games SET state = ? WHERE id = ?').run('finished', gameId);
}

function updateScores(winnerId, loserId) {
  db.prepare(
    'INSERT INTO scores (player_id, wins, total_games) VALUES (?, 1, 1) ON CONFLICT(player_id) DO UPDATE SET wins = wins + 1, total_games = total_games + 1'
  ).run(winnerId);
  db.prepare(
    'INSERT INTO scores (player_id, wins, total_games) VALUES (?, 0, 1) ON CONFLICT(player_id) DO UPDATE SET total_games = total_games + 1'
  ).run(loserId);
}

function getScores() {
  return db
    .prepare(
      `SELECT p.id AS playerId, p.name AS name,
              COALESCE(s.wins, 0) AS wins,
              COALESCE(s.total_games, 0) AS totalGames
         FROM players p
         LEFT JOIN scores s ON s.player_id = p.id
        ORDER BY p.id ASC`
    )
    .all();
}

module.exports = {
  db,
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

# Touch persistence layer so /app/data/games.db and schema are present for milestone 2.
node -e "require('/app/db.js')"
