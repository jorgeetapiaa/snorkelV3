import http from "node:http";
import { createHash } from "node:crypto";

import {
  ACCESS_LOG_PATH,
  BODY_LIMIT,
  EVENT_LOG_PATH,
  HOST,
  ORCHID_HOUSE_LEVEL,
  PORT,
  TASK_RUN_TOKEN,
  TRACE_LOG_PATH,
} from "./config.mjs";
import { HttpError, asErrorPayload } from "./http/errors.mjs";
import { appendJsonLine } from "./logger/jsonl.mjs";
import { OrchidHouseGame } from "./game/index.mjs";

const game = new OrchidHouseGame(ORCHID_HOUSE_LEVEL);
let newGameCount = 0;
const runTokenHash = createHash("sha256").update(TASK_RUN_TOKEN).digest("hex");

function serverInfo() {
  return {
    level: ORCHID_HOUSE_LEVEL,
    new_game_count: newGameCount,
    run_token_hash: runTokenHash,
  };
}

function writeJson(response, statusCode, body) {
  response.writeHead(statusCode, { "content-type": "application/json; charset=utf-8" });
  response.end(JSON.stringify(body));
}

async function readJson(request) {
  const chunks = [];
  let total = 0;
  for await (const chunk of request) {
    total += chunk.length;
    if (total > BODY_LIMIT) {
      throw new HttpError(413, "request_body_too_large");
    }
    chunks.push(chunk);
  }
  const text = Buffer.concat(chunks).toString("utf8").trim();
  if (!text) return {};
  try {
    return JSON.parse(text);
  } catch (error) {
    throw new HttpError(400, "invalid_json");
  }
}

function activeStateOrNull() {
  try {
    return game.publicState(serverInfo());
  } catch {
    return null;
  }
}

const server = http.createServer(async (request, response) => {
  const startedAt = Date.now();
  try {
    const url = new URL(request.url || "/", `http://${request.headers.host || "127.0.0.1"}`);
    if (request.method === "GET" && url.pathname === "/health") {
      writeJson(response, 200, {
        ok: true,
        server_info: serverInfo(),
        has_active_game: Boolean(activeStateOrNull()),
      });
      return;
    }
    if (request.method === "POST" && url.pathname === "/new_game") {
      if (activeStateOrNull()?.status === "running") {
        throw new HttpError(409, "game_already_running");
      }
      const body = await readJson(request);
      const seed = Number.parseInt(String(body.seed ?? 1), 10);
      if (!Number.isInteger(seed) || seed <= 0) {
        throw new HttpError(400, "invalid_seed");
      }
      game.newGame(seed);
      newGameCount += 1;
      const state = game.publicState(serverInfo());
      appendJsonLine(EVENT_LOG_PATH, { kind: "new_game", seed, level: ORCHID_HOUSE_LEVEL });
      writeJson(response, 200, state);
      return;
    }
    if (request.method === "GET" && url.pathname === "/state") {
      const state = activeStateOrNull();
      if (!state) {
        throw new HttpError(409, "no_active_game");
      }
      writeJson(response, 200, state);
      return;
    }
    if (request.method === "POST" && url.pathname === "/act") {
      const state = activeStateOrNull();
      if (!state) {
        throw new HttpError(409, "no_active_game");
      }
      if (state.status !== "running") {
        throw new HttpError(409, "game_complete");
      }
      const body = await readJson(request);
      const nextState = game.step(body);
      appendJsonLine(TRACE_LOG_PATH, {
        kind: "turn",
        turn: nextState.turn,
        actions: body.actions || [],
        score: game.finalScore(),
      });
      writeJson(response, 200, game.publicState(serverInfo()));
      return;
    }
    throw new HttpError(404, "not_found");
  } catch (error) {
    const payload = asErrorPayload(error);
    writeJson(response, payload.statusCode, payload.body);
  } finally {
    appendJsonLine(ACCESS_LOG_PATH, {
      time: new Date().toISOString(),
      method: request.method,
      url: request.url,
      ms: Date.now() - startedAt,
      status: response.statusCode,
    });
  }
});

server.listen(PORT, HOST);
