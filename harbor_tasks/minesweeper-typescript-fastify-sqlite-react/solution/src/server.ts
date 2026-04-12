import cors from "@fastify/cors";
import Fastify from "fastify";
import { createGameRecord, initDb, updateGameState } from "./db.js";
import { createGame, getGame, getVisibleBoard, revealCell, toggleFlag } from "./engine.js";

initDb();

type GameIdParams = { Params: { gameId: string } };
type RevealBody = { Body: { row?: unknown; col?: unknown } };

async function buildApp() {
  const app = Fastify();
  await app.register(cors);

  app.get("/health", async (_req, reply) => {
    return reply.code(200).send({ status: "ok" });
  });

  app.post("/games", async (_req, reply) => {
    const game = createGame();
    createGameRecord(game.id);
    return reply.code(201).send({ gameId: game.id });
  });

  app.get<GameIdParams>("/games/:gameId", async (req, reply) => {
    const game = getGame(req.params.gameId);
    if (!game) {
      return reply.code(404).send({ error: "game not found" });
    }
    const state = game.won ? "won" : game.lost ? "lost" : "active";
    return reply.code(200).send({
      gameId: game.id,
      state,
      gameOver: game.gameOver,
      won: game.won,
      lost: game.lost,
    });
  });

  app.get<GameIdParams>("/games/:gameId/board", async (req, reply) => {
    const game = getGame(req.params.gameId);
    if (!game) {
      return reply.code(404).send({ error: "game not found" });
    }
    return reply.code(200).send({ board: getVisibleBoard(game) });
  });

  app.post<GameIdParams & RevealBody>("/games/:gameId/reveal", async (req, reply) => {
    const game = getGame(req.params.gameId);
    if (!game) {
      return reply.code(404).send({ error: "game not found" });
    }

    const row = req.body?.row;
    const col = req.body?.col;
    if (
      typeof row !== "number" ||
      typeof col !== "number" ||
      !Number.isInteger(row) ||
      !Number.isInteger(col)
    ) {
      return reply.code(400).send({ error: "invalid input" });
    }

    try {
      revealCell(game, row, col);
    } catch (error) {
      return reply.code(400).send({ error: (error as Error).message });
    }

    if (game.gameOver) {
      updateGameState(game.id, game.won ? "won" : "lost");
    }

    return reply.code(200).send({
      board: getVisibleBoard(game),
      gameOver: game.gameOver,
      won: game.won,
      lost: game.lost,
    });
  });

  app.post<GameIdParams & RevealBody>("/games/:gameId/flag", async (req, reply) => {
    const game = getGame(req.params.gameId);
    if (!game) {
      return reply.code(404).send({ error: "game not found" });
    }
    const row = req.body?.row;
    const col = req.body?.col;
    if (
      typeof row !== "number" ||
      typeof col !== "number" ||
      !Number.isInteger(row) ||
      !Number.isInteger(col)
    ) {
      return reply.code(400).send({ error: "invalid input" });
    }
    try {
      toggleFlag(game, row, col);
    } catch (error) {
      return reply.code(400).send({ error: (error as Error).message });
    }
    return reply.code(200).send({ board: getVisibleBoard(game) });
  });

  app.setNotFoundHandler(async (_req, reply) => {
    return reply.code(404).send({ error: "Not found" });
  });

  return app;
}

const port = Number(process.env.PORT ?? "5000");
void (async () => {
  const app = await buildApp();
  await app.listen({ port, host: "0.0.0.0" });
  process.stdout.write(`server listening on ${port}\n`);
})();
