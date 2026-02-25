#!/bin/bash
set -euo pipefail

# Express server: uses game-engine.js and db.js
cat > /app/server.js << 'SERVER'
const express = require('express');
const engine = require('./game-engine.js');
const db = require('./db.js');

const app = express();
app.use(express.json());

const PORT = process.env.PORT || 3000;

function playerToSide(gameRecord, playerId) {
  if (!gameRecord) return null;
  if (gameRecord.player1_id === playerId) return 'p1';
  if (gameRecord.player2_id === playerId) return 'p2';
  return null;
}

app.get('/health', (req, res) => res.status(200).json({ status: 'ok' }));

app.post('/register', (req, res) => {
  const name = (req.body && req.body.name) || 'Player';
  const playerId = 'pl_' + Date.now() + '_' + Math.random().toString(36).slice(2, 11);
  db.ensurePlayer(playerId, name);
  res.status(201).json({ playerId, name });
});

app.post('/games', (req, res) => {
  const playerId = req.body && req.body.playerId;
  if (!playerId) return res.status(400).json({ error: 'playerId required' });
  const g = engine.createGame();
  db.ensurePlayer(playerId, playerId);
  db.createGameRecord(g.id, playerId, null, 'waiting');
  res.status(201).json({ gameId: g.id, playerId, status: 'waiting' });
});

app.post('/games/:gameId/join', (req, res) => {
  const { gameId } = req.params;
  const playerId = req.body && req.body.playerId;
  if (!playerId) return res.status(400).json({ error: 'playerId required' });
  const rec = db.getGameRecord(gameId);
  if (!rec) return res.status(404).json({ error: 'Game not found' });
  if (rec.player2_id) return res.status(400).json({ error: 'Game full' });
  db.db.prepare('UPDATE games SET player2_id = ?, state = ? WHERE id = ?').run(playerId, 'active', gameId);
  res.status(200).json({ gameId, status: 'active', message: 'Joined successfully' });
});

app.post('/games/:gameId/place', (req, res) => {
  const { gameId } = req.params;
  const { playerId, ships } = req.body || {};
  if (!playerId || !ships) return res.status(400).json({ error: 'playerId and ships required' });
  const rec = db.getGameRecord(gameId);
  const side = playerToSide(rec, playerId);
  if (!rec || !side) return res.status(404).json({ error: 'Game or player not found' });
  try {
    engine.placeShips(gameId, side, ships);
    res.status(200).json({ ok: true });
  } catch (e) {
    res.status(400).json({ error: e.message });
  }
});

app.post('/games/:gameId/shots', (req, res) => {
  const { gameId } = req.params;
  const { playerId, row, col } = req.body || {};
  if (playerId == null || row == null || col == null) return res.status(400).json({ error: 'playerId, row, col required' });
  const rec = db.getGameRecord(gameId);
  const side = playerToSide(rec, playerId);
  if (!rec || !side) return res.status(404).json({ error: 'Game or player not found' });
  try {
    const g = engine.getGame(gameId);
    if (g.currentTurn !== side) return res.status(400).json({ error: 'Not your turn' });
    const result = engine.fireShot(gameId, row, col);
    db.recordShot(gameId, row, col, result.result);
    if (result.gameOver && result.winner) {
      const winnerId = result.winner === 'p1' ? rec.player1_id : rec.player2_id;
      const loserId = result.winner === 'p1' ? rec.player2_id : rec.player1_id;
      db.updateScores(winnerId, loserId);
      db.db.prepare('UPDATE games SET state = ? WHERE id = ?').run('finished', gameId);
    }
    res.status(200).json({ result: result.result, gameOver: result.gameOver || false, winner: result.winner ? (result.winner === 'p1' ? rec.player1_id : rec.player2_id) : null });
  } catch (e) {
    res.status(400).json({ error: e.message });
  }
});

app.get('/games/:gameId', (req, res) => {
  const { gameId } = req.params;
  const rec = db.getGameRecord(gameId);
  if (!rec) return res.status(404).json({ error: 'Game not found' });
  let g;
  try { g = engine.getGame(gameId); } catch (_) { return res.status(404).json({ error: 'Game not found' }); }
  res.status(200).json({
    gameId,
    status: g.gameOver ? 'finished' : (rec.player2_id ? 'active' : 'waiting'),
    player1Id: rec.player1_id,
    player2Id: rec.player2_id,
    currentTurn: g.currentTurn === 'p1' ? rec.player1_id : rec.player2_id,
  });
});

app.get('/scores', (req, res) => {
  const rows = db.getScores();
  res.status(200).json({ scores: rows.map(r => ({ playerId: r.playerId, name: r.name, wins: r.wins, totalGames: r.totalGames })) });
});

app.listen(PORT, () => {});
SERVER
