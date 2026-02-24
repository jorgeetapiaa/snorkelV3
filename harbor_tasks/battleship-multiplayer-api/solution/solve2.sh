#!/bin/bash
set -e
mkdir -p /app/data

# Database layer: schema and helpers; uses game engine for state
cat > /app/db.js << 'DBJS'
const Database = require('better-sqlite3');
const path = require('path');
const fs = require('fs');
const dir = path.join('/app', 'data');
if (!fs.existsSync(dir)) fs.mkdirSync(dir, { recursive: true });
const dbPath = path.join(dir, 'games.db');
const db = new Database(dbPath);

db.exec(`
  CREATE TABLE IF NOT EXISTS players (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    created_at TEXT DEFAULT (datetime('now'))
  );
  CREATE TABLE IF NOT EXISTS games (
    id TEXT PRIMARY KEY,
    player1_id TEXT NOT NULL,
    player2_id TEXT,
    state TEXT NOT NULL,
    created_at TEXT DEFAULT (datetime('now')),
    FOREIGN KEY (player1_id) REFERENCES players(id),
    FOREIGN KEY (player2_id) REFERENCES players(id)
  );
  CREATE TABLE IF NOT EXISTS shots (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    game_id TEXT NOT NULL,
    row INTEGER NOT NULL,
    col INTEGER NOT NULL,
    result TEXT NOT NULL,
    FOREIGN KEY (game_id) REFERENCES games(id)
  );
  CREATE TABLE IF NOT EXISTS scores (
    player_id TEXT PRIMARY KEY,
    wins INTEGER DEFAULT 0,
    total_games INTEGER DEFAULT 0,
    FOREIGN KEY (player_id) REFERENCES players(id)
  );
`);

function ensurePlayer(id, name) {
  const stmt = db.prepare('INSERT OR IGNORE INTO players (id, name) VALUES (?, ?)');
  stmt.run(id, name);
}

function createGameRecord(gameId, player1Id, player2Id, state) {
  db.prepare('INSERT INTO games (id, player1_id, player2_id, state) VALUES (?, ?, ?, ?)').run(gameId, player1Id, player2Id || null, state);
}

function recordShot(gameId, row, col, result) {
  db.prepare('INSERT INTO shots (game_id, row, col, result) VALUES (?, ?, ?, ?)').run(gameId, row, col, result);
}

function updateScores(winnerId, loserId) {
  db.prepare('INSERT INTO scores (player_id, wins, total_games) VALUES (?, 1, 1) ON CONFLICT(player_id) DO UPDATE SET wins = wins + 1, total_games = total_games + 1').run(winnerId);
  db.prepare('INSERT INTO scores (player_id, wins, total_games) VALUES (?, 0, 1) ON CONFLICT(player_id) DO UPDATE SET total_games = total_games + 1').run(loserId);
}

function getScores() {
  return db.prepare('SELECT p.id AS playerId, p.name AS name, COALESCE(s.wins, 0) AS wins, COALESCE(s.total_games, 0) AS totalGames FROM players p LEFT JOIN scores s ON p.id = s.player_id').all();
}

function getGameRecord(id) {
  return db.prepare('SELECT * FROM games WHERE id = ?').get(id);
}

module.exports = { db, ensurePlayer, createGameRecord, recordShot, updateScores, getScores, getGameRecord };
DBJS

# Demonstrate M2: use engine + db together (no API yet)
node -e "
  const engine = require('/app/game-engine.js');
  const db = require('/app/db.js');
  const g = engine.createGame();
  db.ensurePlayer('p1', 'Alice');
  db.ensurePlayer('p2', 'Bob');
  engine.placeShips(g.id, 'p1', [{row:0,col:0,length:5,orientation:'horizontal'},{row:2,col:0,length:4,orientation:'horizontal'},{row:4,col:0,length:3,orientation:'horizontal'},{row:6,col:0,length:3,orientation:'horizontal'},{row:8,col:0,length:2,orientation:'horizontal'}]);
  engine.placeShips(g.id, 'p2', [{row:0,col:6,length:5,orientation:'vertical'},{row:6,col:6,length:4,orientation:'vertical'},{row:0,col:8,length:3,orientation:'vertical'},{row:4,col:8,length:3,orientation:'vertical'},{row:8,col:8,length:2,orientation:'vertical'}]);
  db.createGameRecord(g.id, 'p1', 'p2', 'active');
  const r = engine.fireShot(g.id, 0, 0);
  db.recordShot(g.id, 0, 0, r.result);
" 2>/dev/null || true
