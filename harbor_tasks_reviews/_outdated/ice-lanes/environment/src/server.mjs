import http from "node:http";
import crypto from "node:crypto";
import { URL } from "node:url";
import { ACCESS_LOG_PATH, BODY_LIMIT, EVENT_LOG_PATH, GAME_LEVEL, HOST, PORT, RUNTIME_DIR, SERVER_VERSION, TRACE_LIMIT, TRACE_LOG_PATH } from "./config.mjs";
import { IceLanesGame } from "./game/index.mjs";
import { HTTPErrorJSON } from "./http/errors.mjs";
import { JSONLLogger, safeCopy } from "./logger/jsonl.mjs";

function sendJson(res, statusCode, payload) {
  const body = Buffer.from(JSON.stringify(payload), "utf8");
  res.writeHead(statusCode, { "Content-Type": "application/json; charset=utf-8", "Content-Length": String(body.length) });
  res.end(body);
}

async function readJsonBody(req) {
  const chunks = [];
  let total = 0;
  for await (const chunk of req) {
    total += chunk.length;
    if (total > BODY_LIMIT) throw new HTTPErrorJSON(400, "Request body too large");
    chunks.push(chunk);
  }
  if (!chunks.length) return {};
  const raw = Buffer.concat(chunks).toString("utf8");
  if (!raw.trim()) return {};
  try {
    return JSON.parse(raw);
  } catch {
    throw new HTTPErrorJSON(400, "Invalid JSON");
  }
}

function summarizeState(state) {
  return {
    level: state?.level ?? null,
    status: state?.status ?? null,
    end_reason: state?.end_reason ?? null,
    turn: state?.turn ?? null,
    turn_limit: state?.turn_limit ?? null,
    score: state?.score ?? null,
    delivered: state?.ledger?.delivered ?? null
  };
}

function summarizeAction(body) {
  return {
    payload_type: body === null ? "null" : Array.isArray(body) ? "array" : typeof body,
    payload_keys: body && typeof body === "object" && !Array.isArray(body) ? Object.keys(body).sort() : [],
    action_count: Array.isArray(body?.actions) ? body.actions.length : Array.isArray(body) ? body.length : body?.worker_id ? 1 : 0
  };
}

function parseSeed(value) {
  if (typeof value === "number" && Number.isInteger(value)) return value;
  if (typeof value === "string" && /^[0-9]+$/.test(value.trim())) return Number(value);
  return NaN;
}

class ServerState {
  constructor() {
    this.logger = new JSONLLogger(RUNTIME_DIR, ACCESS_LOG_PATH, EVENT_LOG_PATH, TRACE_LOG_PATH);
    this.currentGame = null;
    this.newGameCount = 0;
    this.requestCount = 0;
    this.traceSeq = 0;
    this.traceEntries = [];
    this.shuttingDown = false;
    const token = process.env.TASK_RUN_TOKEN || process.env.ICE_LANES_RUN_TOKEN || `${Date.now()}::${crypto.randomUUID()}`;
    this.runTokenHash = crypto.createHash("sha256").update(token).digest("hex");
  }

  serverInfo() {
    return {
      new_game_count: this.newGameCount,
      request_count: this.requestCount,
      level: GAME_LEVEL,
      run_token_hash: this.runTokenHash,
      server_version: SERVER_VERSION
    };
  }

  addTrace(category, message, fields = {}) {
    this.traceSeq += 1;
    const entry = { seq: this.traceSeq, ts_unix: Date.now() / 1000, category, message, fields: safeCopy(fields) };
    this.traceEntries.push(entry);
    if (this.traceEntries.length > TRACE_LIMIT) this.traceEntries.splice(0, this.traceEntries.length - TRACE_LIMIT);
    this.logger.trace(category, entry);
  }

  traceSnapshot(limit) {
    const bounded = Math.max(1, Math.min(TRACE_LIMIT, limit));
    return {
      server_info: this.serverInfo(),
      has_active_game: this.currentGame !== null,
      trace_count: Math.min(bounded, this.traceEntries.length),
      entries: this.traceEntries.slice(-bounded),
      request_count: this.requestCount,
      new_game_count: this.newGameCount,
      current_game_summary: this.currentGame ? summarizeState(this.currentGame.publicState()) : null
    };
  }
}

const STATE = new ServerState();

async function handleRequest(req, res) {
  STATE.requestCount += 1;
  const parsed = new URL(req.url || "/", `http://${req.headers.host || "localhost"}`);
  let responseStatus = 500;
  let detail = "internal_error";

  try {
    if (req.method === "GET" && parsed.pathname === "/health") {
      const payload = {
        status: "healthy",
        server_info: STATE.serverInfo(),
        has_active_game: STATE.currentGame !== null,
        game_status: STATE.currentGame ? STATE.currentGame.status : null,
        game_turn: STATE.currentGame ? STATE.currentGame.turn : null
      };
      responseStatus = 200;
      detail = "health";
      STATE.logger.event("health_checked", payload);
      sendJson(res, 200, payload);
      return;
    }

    if (req.method === "POST" && parsed.pathname === "/new_game") {
      if (STATE.currentGame) throw new HTTPErrorJSON(409, "game already active");
      const body = await readJsonBody(req);
      const seed = parseSeed(body?.seed);
      if (!Number.isInteger(seed)) throw new HTTPErrorJSON(400, "new_game requires an integer seed");
      STATE.currentGame = new IceLanesGame({ seed, level: GAME_LEVEL });
      STATE.newGameCount += 1;
      const payload = { ...STATE.currentGame.publicState(), server_info: STATE.serverInfo() };
      responseStatus = 200;
      detail = "new_game";
      STATE.logger.event("new_game", { new_game_count: STATE.newGameCount, ...summarizeState(payload) });
      STATE.addTrace("new_game", "initialized Ice Lanes game", summarizeState(payload));
      sendJson(res, 200, payload);
      return;
    }

    if (req.method === "GET" && parsed.pathname === "/state") {
      if (!STATE.currentGame) throw new HTTPErrorJSON(400, "No game active.");
      const payload = { ...STATE.currentGame.publicState(), server_info: STATE.serverInfo() };
      responseStatus = 200;
      detail = "state";
      STATE.logger.event("state_read", summarizeState(payload));
      sendJson(res, 200, payload);
      return;
    }

    if (req.method === "POST" && parsed.pathname === "/act") {
      if (!STATE.currentGame) throw new HTTPErrorJSON(400, "No game active.");
      const body = await readJsonBody(req);
      const before = STATE.currentGame.publicState();
      STATE.logger.event("action_requested", { ...summarizeState(before), ...summarizeAction(body) });
      const payload = { ...STATE.currentGame.step(body || {}), server_info: STATE.serverInfo() };
      responseStatus = 200;
      detail = "act";
      STATE.logger.event("action_applied", summarizeState(payload));
      STATE.addTrace("act", "advanced Ice Lanes game", { payload: summarizeAction(body), summary: summarizeState(payload) });
      sendJson(res, 200, payload);
      return;
    }

    if (req.method === "GET" && parsed.pathname === "/trace") {
      const limit = Number.parseInt(parsed.searchParams.get("limit") || "80", 10);
      if (!Number.isInteger(limit) || limit <= 0) throw new HTTPErrorJSON(400, "Trace limit must be a positive integer");
      responseStatus = 200;
      detail = "trace";
      sendJson(res, 200, STATE.traceSnapshot(limit));
      return;
    }

    throw new HTTPErrorJSON(404, `No route for ${req.method} ${parsed.pathname}`);
  } catch (err) {
    responseStatus = err instanceof HTTPErrorJSON ? err.statusCode : 500;
    detail = err.message || String(err);
    const body = err instanceof HTTPErrorJSON ? { error: err.message, ...err.extra } : { error: "Internal server error" };
    STATE.logger.event("request_error", { method: req.method, path: parsed.pathname, status_code: responseStatus, detail });
    STATE.addTrace("request_error", "request failed", { status_code: responseStatus });
    sendJson(res, responseStatus, body);
  } finally {
    STATE.logger.access({ method: req.method || "GET", path: parsed.pathname, status_code: responseStatus, detail });
  }
}

const server = http.createServer((req, res) => {
  handleRequest(req, res).catch((error) => {
    STATE.logger.event("uncaught_request_error", { error: error?.stack || String(error) });
    sendJson(res, 500, { error: "Internal server error" });
  });
});

function stop(reason) {
  if (STATE.shuttingDown) return;
  STATE.shuttingDown = true;
  STATE.logger.event("server_stop", { reason, host: HOST, port: PORT, level: GAME_LEVEL });
  server.close(() => process.exit(0));
  setTimeout(() => process.exit(0), 5000).unref();
}

process.once("SIGINT", () => stop("SIGINT"));
process.once("SIGTERM", () => stop("SIGTERM"));

STATE.logger.event("server_start", { host: HOST, port: PORT, level: GAME_LEVEL, runtime_dir: RUNTIME_DIR });
server.listen(PORT, HOST, () => {
  STATE.logger.event("server_started", { host: HOST, port: PORT, level: GAME_LEVEL, server_version: SERVER_VERSION });
});
