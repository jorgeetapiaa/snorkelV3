#!/bin/bash
set -e

# Milestone tests start the server process themselves; this script only rewrites /app/server.js.
# DB is initialized when db.js is required (before any API request).
cat > /app/server.js << 'SERVER'
const express = require('express');
const engine = require('./game-engine');
const db = require('./db');

const app = express();
app.use(express.json());

const PORT = process.env.PORT || 3000;

function sideForPlayer(gameRecord, playerId) {
  if (!gameRecord) return null;
  if (gameRecord.player1_id === playerId) return 'p1';
  if (gameRecord.player2_id === playerId) return 'p2';
  return null;
}

function sideToPlayer(gameRecord, side) {
  return side === 'p1' ? gameRecord.player1_id : gameRecord.player2_id;
}

app.get('/health', (_req, res) => {
  res.status(200).json({ status: 'ok' });
});

app.post('/register', (req, res) => {
  const name = (req.body && req.body.name) || 'Player';
  const playerId = `pl_${Date.now()}_${Math.random().toString(36).slice(2, 9)}`;
  db.insertPlayer(playerId, name);
  res.status(201).json({ playerId, name });
});

app.post('/games', (req, res) => {
  const playerId = req.body && req.body.playerId;
  if (!playerId) return res.status(400).json({ error: 'playerId required' });
  db.insertPlayer(playerId, playerId);
  const game = engine.createGame();
  db.createGameRecord(game.id, playerId);
  return res.status(201).json({ gameId: game.id, playerId, status: 'waiting' });
});

app.post('/games/:gameId/join', (req, res) => {
  const playerId = req.body && req.body.playerId;
  if (!playerId) return res.status(400).json({ error: 'playerId required' });
  const record = db.getGameRecord(req.params.gameId);
  if (!record) return res.status(404).json({ error: 'Game not found' });
  if (record.player2_id) return res.status(400).json({ error: 'Game full' });
  db.insertPlayer(playerId, playerId);
  db.joinGameRecord(req.params.gameId, playerId);
  return res.status(200).json({ gameId: req.params.gameId, status: 'active' });
});

app.post('/games/:gameId/place', (req, res) => {
  const { playerId, ships } = req.body || {};
  if (!playerId || !ships) return res.status(400).json({ error: 'playerId and ships required' });
  const record = db.getGameRecord(req.params.gameId);
  const side = sideForPlayer(record, playerId);
  if (!record || !side) return res.status(404).json({ error: 'Game or player not found' });
  try {
    engine.placeShips(req.params.gameId, side, ships);
    res.status(200).json({ ok: true });
  } catch (error) {
    res.status(400).json({ error: error.message });
  }
});

app.post('/games/:gameId/shots', (req, res) => {
  const { playerId, row, col } = req.body || {};
  if (playerId == null || row == null || col == null) {
    return res.status(400).json({ error: 'playerId, row, col required' });
  }
  const record = db.getGameRecord(req.params.gameId);
  const playerSide = sideForPlayer(record, playerId);
  if (!record || !playerSide) return res.status(404).json({ error: 'Game or player not found' });

  try {
    const gameState = engine.getGame(req.params.gameId);
    if (gameState.currentTurn !== playerSide) {
      return res.status(400).json({ error: 'Not your turn' });
    }
    const shotResult = engine.fireShot(req.params.gameId, row, col);
    db.recordShot(req.params.gameId, playerId, row, col, shotResult.result);

    let winnerPlayerId = null;
    if (shotResult.gameOver && shotResult.winner) {
      winnerPlayerId = sideToPlayer(record, shotResult.winner);
      const loserSide = shotResult.winner === 'p1' ? 'p2' : 'p1';
      const loserPlayerId = sideToPlayer(record, loserSide);
      db.updateScores(winnerPlayerId, loserPlayerId);
      db.markFinished(req.params.gameId);
    }
    return res.status(200).json({
      result: shotResult.result,
      gameOver: Boolean(shotResult.gameOver),
      winner: winnerPlayerId,
    });
  } catch (error) {
    return res.status(400).json({ error: error.message });
  }
});

app.get('/games/:gameId', (req, res) => {
  const record = db.getGameRecord(req.params.gameId);
  if (!record) return res.status(404).json({ error: 'Game not found' });
  let currentTurnPlayer = null;
  try {
    const game = engine.getGame(req.params.gameId);
    currentTurnPlayer = sideToPlayer(record, game.currentTurn);
  } catch (_error) {
    return res.status(404).json({ error: 'Game not found' });
  }
  return res.status(200).json({
    gameId: record.id,
    status: record.state,
    player1Id: record.player1_id,
    player2Id: record.player2_id,
    currentTurn: currentTurnPlayer,
  });
});

app.get('/games/:gameId/history', (req, res) => {
  const record = db.getGameRecord(req.params.gameId);
  if (!record) return res.status(404).json({ error: 'Game not found' });
  const history = db.getHistory(req.params.gameId).map((row) => ({
    shooterId: row.shooter_id,
    row: row.row,
    col: row.col,
    result: row.result,
  }));
  return res.status(200).json({ gameId: req.params.gameId, history });
});

app.get('/scores', (_req, res) => {
  return res.status(200).json({ scores: db.getScores() });
});

app.use((_req, res) => {
  res.status(404).json({ error: 'Not found' });
});

app.listen(PORT, () => {});
SERVER
