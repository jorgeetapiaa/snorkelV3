import crypto from "node:crypto";
import http from "node:http";
import { loadConfig } from "./config.mjs";
import { CandleLineGame } from "./game/index.mjs";
import { asHttpError, HttpError } from "./http/errors.mjs";
import { createJsonlLogger } from "./logger/jsonl.mjs";

const config = loadConfig();
const accessLog = createJsonlLogger(config.accessLogPath);
const eventLog = createJsonlLogger(config.eventLogPath);
const traceLog = createJsonlLogger(config.traceLogPath);
const runTokenHash = crypto.createHash("sha256").update(config.taskRunToken).digest("hex");
let newGameCount = 0;
const traceEntries = [];

function pushTrace(entry) {
  const stamped = { ts: new Date().toISOString(), ...entry };
  traceEntries.push(stamped);
  if (traceEntries.length > 1000) traceEntries.shift();
  traceLog.append(stamped);
}

const game = new CandleLineGame({
  level: config.level,
  onTrace: pushTrace,
});

function serverInfo() {
  return {
    level: config.level,
    run_token_hash: runTokenHash,
    new_game_count: newGameCount,
  };
}

function sendJson(response, statusCode, payload) {
  response.writeHead(statusCode, { "content-type": "application/json; charset=utf-8" });
  response.end(JSON.stringify(payload));
}

function readJson(request) {
  return new Promise((resolve, reject) => {
    let raw = "";
    let tooLarge = false;
    request.on("data", (chunk) => {
      if (tooLarge) return;
      raw += chunk;
      if (raw.length > 1_000_000) {
        tooLarge = true;
        reject(new HttpError(413, "request body too large"));
      }
    });
    request.on("end", () => {
      if (tooLarge) return;
      if (!raw) {
        resolve({});
        return;
      }
      try {
        resolve(JSON.parse(raw));
      } catch {
        reject(new HttpError(400, "invalid json"));
      }
    });
    request.on("error", reject);
  });
}

const server = http.createServer(async (request, response) => {
  const startedAt = Date.now();
  try {
    const url = new URL(request.url, `http://${request.headers.host || `${config.host}:${config.port}`}`);
    if (request.method === "GET" && url.pathname === "/health") {
      sendJson(response, 200, {
        ok: true,
        has_active_game: game.status === "running",
        server_info: serverInfo(),
      });
    } else if (request.method === "POST" && url.pathname === "/new_game") {
      if (game.status === "running") throw new HttpError(409, "a game is already running");
      const body = await readJson(request);
      if (!Number.isInteger(body.seed)) throw new HttpError(400, "seed must be an integer");
      newGameCount += 1;
      const payload = game.newGame(body.seed, serverInfo());
      eventLog.append({ event_type: "new_game", seed: body.seed, server_info: serverInfo() });
      sendJson(response, 200, payload);
    } else if (request.method === "GET" && url.pathname === "/state") {
      pushTrace({ category: "state_read", turn: game.turn, week: game.week });
      sendJson(response, 200, game.getPublicState(serverInfo()));
    } else if (request.method === "POST" && url.pathname === "/act") {
      const body = await readJson(request);
      const payload = game.act(body, serverInfo());
      eventLog.append({ event_type: "action_applied", turn: payload.turn, score: payload.score });
      sendJson(response, 200, payload);
    } else if (request.method === "GET" && url.pathname === "/trace") {
      const limit = Math.max(1, Math.min(500, Number(url.searchParams.get("limit") || 100)));
      sendJson(response, 200, {
        trace_count: traceEntries.length,
        entries: traceEntries.slice(-limit),
      });
    } else {
      throw new HttpError(404, "not found");
    }
  } catch (error) {
    const httpError = asHttpError(error);
    sendJson(response, httpError.statusCode, { error: httpError.message });
  } finally {
    accessLog.append({
      method: request.method,
      url: request.url,
      duration_ms: Date.now() - startedAt,
      status: response.statusCode,
    });
  }
});

server.listen(config.port, config.host, () => {
  eventLog.append({
    event_type: "server_start",
    host: config.host,
    port: config.port,
    server_info: serverInfo(),
  });
});
