#!/bin/bash
set -e

cat > /app/server.js << 'EOF'
const express = require("express");
const engine = require("./game-engine");
const db = require("./db");

const app = express();
app.use(express.json());

const PORT = process.env.PORT || 3000;

function createId(prefix) {
  return `${prefix}_${Date.now()}_${Math.random().toString(36).slice(2, 10)}`;
}

function apiError(res, code, message) {
  return res.status(code).json({ error: message });
}

function getGameOr404(gameId, res) {
  const record = db.getGame(gameId);
  if (!record) {
    apiError(res, 404, "Game not found");
    return null;
  }
  return record;
}

function playerInGame(gameRecord, playerId) {
  return gameRecord.player1_id === playerId || gameRecord.player2_id === playerId;
}

app.get("/health", (_req, res) => {
  res.status(200).json({ status: "ok" });
});

app.post("/register", (req, res) => {
  const name = typeof req.body?.name === "string" && req.body.name.trim() ? req.body.name.trim() : "Player";
  const playerId = createId("player");
  db.ensurePlayer(playerId, name);
  res.status(201).json({ playerId, name });
});

app.post("/games", (req, res) => {
  const playerId = req.body?.playerId;
  if (typeof playerId !== "string" || playerId.length === 0) {
    return apiError(res, 400, "playerId is required");
  }
  db.ensurePlayer(playerId, playerId);
  const gameId = engine.createGame();
  db.createGameRow(gameId, playerId);
  res.status(201).json({ gameId, playerId, status: "waiting" });
});

app.post("/games/:gameId/join", (req, res) => {
  const { gameId } = req.params;
  const playerId = req.body?.playerId;
  if (typeof playerId !== "string" || playerId.length === 0) {
    return apiError(res, 400, "playerId is required");
  }
  const game = getGameOr404(gameId, res);
  if (!game) {
    return;
  }
  if (game.player2_id) {
    return apiError(res, 400, "Game already full");
  }
  db.ensurePlayer(playerId, playerId);
  db.joinGameRow(gameId, playerId);
  return res.status(200).json({ gameId, status: "active" });
});

app.post("/games/:gameId/place", (req, res) => {
  const { gameId } = req.params;
  const playerId = req.body?.playerId;
  const ships = req.body?.ships;
  if (typeof playerId !== "string" || !Array.isArray(ships)) {
    return apiError(res, 400, "playerId and ships are required");
  }
  const game = getGameOr404(gameId, res);
  if (!game) {
    return;
  }
  if (!playerInGame(game, playerId)) {
    return apiError(res, 404, "Player not in game");
  }
  try {
    engine.placeShips(gameId, playerId, ships);
    return res.status(200).json({ ok: true });
  } catch (error) {
    return apiError(res, 400, error.message);
  }
});

app.post("/games/:gameId/shots", (req, res) => {
  const { gameId } = req.params;
  const playerId = req.body?.playerId;
  const row = req.body?.row;
  const col = req.body?.col;

  if (typeof playerId !== "string" || !Number.isInteger(row) || !Number.isInteger(col)) {
    return apiError(res, 400, "playerId, row and col are required");
  }
  const gameRecord = getGameOr404(gameId, res);
  if (!gameRecord) {
    return;
  }
  if (!playerInGame(gameRecord, playerId)) {
    return apiError(res, 404, "Player not in game");
  }

  try {
    const state = engine.getGameState(gameId);
    if (state.currentTurn !== playerId) {
      return apiError(res, 400, "Not your turn");
    }
    const shot = engine.fireShot(gameId, row, col);
    db.recordShot(gameId, row, col, shot.result, playerId);

    if (shot.gameOver) {
      db.markFinished(gameId);
      db.updateScoresOnFinish(shot.winner, gameRecord.player1_id, gameRecord.player2_id);
    }

    return res.status(200).json({
      result: shot.result,
      gameOver: shot.gameOver,
      winner: shot.gameOver ? shot.winner : null,
    });
  } catch (error) {
    const code = error.message.includes("not found") ? 404 : 400;
    return apiError(res, code, error.message);
  }
});

app.get("/games/:gameId", (req, res) => {
  const { gameId } = req.params;
  const gameRecord = getGameOr404(gameId, res);
  if (!gameRecord) {
    return;
  }
  return res.status(200).json({
    gameId: gameRecord.id,
    status: gameRecord.status,
    player1Id: gameRecord.player1_id,
    player2Id: gameRecord.player2_id,
  });
});

app.get("/scores", (_req, res) => {
  const rows = db.getScores();
  const scores = rows.map((row) => ({
    playerId: row.player_id,
    name: row.name,
    wins: row.wins,
    totalGames: row.total_games,
  }));
  return res.status(200).json({ scores });
});

app.use((_req, res) => {
  return apiError(res, 404, "Not found");
});

app.listen(PORT, () => {
  // no-op for tests
});
EOF
