import cors from "cors";
import express from "express";
import { createGameRecord, initDb, updateGameState } from "./db.js";
import { createGame, getGame, getVisibleBoard, revealCell, toggleFlag } from "./engine.js";

initDb();

const app = express();
app.use(cors());
app.use(express.json());

app.get("/health", (_req, res) => {
  res.status(200).json({ status: "ok" });
});

app.post("/games", (_req, res) => {
  const game = createGame();
  createGameRecord(game.id);
  res.status(201).json({ gameId: game.id });
});

app.get("/games/:gameId", (req, res) => {
  const game = getGame(req.params.gameId);
  if (!game) {
    res.status(404).json({ error: "game not found" });
    return;
  }
  const state = game.won ? "won" : game.lost ? "lost" : "active";
  res.status(200).json({
    gameId: game.id,
    state,
    gameOver: game.gameOver,
    won: game.won,
    lost: game.lost
  });
});

app.get("/games/:gameId/board", (req, res) => {
  const game = getGame(req.params.gameId);
  if (!game) {
    res.status(404).json({ error: "game not found" });
    return;
  }
  res.status(200).json({ board: getVisibleBoard(game) });
});

app.post("/games/:gameId/reveal", (req, res) => {
  const game = getGame(req.params.gameId);
  if (!game) {
    res.status(404).json({ error: "game not found" });
    return;
  }

  const row = req.body?.row;
  const col = req.body?.col;
  if (!Number.isInteger(row) || !Number.isInteger(col)) {
    res.status(400).json({ error: "invalid input" });
    return;
  }

  try {
    revealCell(game, row, col);
  } catch (error) {
    res.status(400).json({ error: (error as Error).message });
    return;
  }

  if (game.gameOver) {
    updateGameState(game.id, game.won ? "won" : "lost");
  }

  res.status(200).json({
    board: getVisibleBoard(game),
    gameOver: game.gameOver,
    won: game.won,
    lost: game.lost
  });
});

app.post("/games/:gameId/flag", (req, res) => {
  const game = getGame(req.params.gameId);
  if (!game) {
    res.status(404).json({ error: "game not found" });
    return;
  }
  const row = req.body?.row;
  const col = req.body?.col;
  if (!Number.isInteger(row) || !Number.isInteger(col)) {
    res.status(400).json({ error: "invalid input" });
    return;
  }
  try {
    toggleFlag(game, row, col);
  } catch (error) {
    res.status(400).json({ error: (error as Error).message });
    return;
  }
  res.status(200).json({ board: getVisibleBoard(game) });
});

app.use((_req, res) => {
  res.status(404).json({ error: "Not found" });
});

const port = Number(process.env.PORT ?? "5000");
app.listen(port, "0.0.0.0", () => {
  process.stdout.write(`server listening on ${port}\n`);
});
