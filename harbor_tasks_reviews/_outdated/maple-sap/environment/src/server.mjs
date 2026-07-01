import crypto from "node:crypto";
import http from "node:http";
import { URL } from "node:url";
import {
  ACCESS_LOG_PATH,
  BODY_LIMIT,
  EVENT_LOG_PATH,
  HOST,
  MAPLE_SAP_LEVEL,
  PORT,
  RUNTIME_DIR,
  SERVER_VERSION,
  TRACE_LIMIT,
  TRACE_LOG_PATH,
} from "./config.mjs";
import { MapleSapGame } from "./game/index.mjs";
import { validateSeed } from "./game/validate.mjs";
import { HTTPErrorJSON } from "./http/errors.mjs";
import { JSONLLogger, safeCopy } from "./logger/jsonl.mjs";

function sendJson(res, status, payload) {
  const body = Buffer.from(JSON.stringify(payload), "utf8");
  res.writeHead(status, {
    "content-type": "application/json; charset=utf-8",
    "content-length": String(body.length),
  });
  res.end(body);
}

async function readJson(req) {
  const chunks = [];
  let size = 0;
  for await (const chunk of req) {
    size += chunk.length;
    if (size > BODY_LIMIT) throw new HTTPErrorJSON(400, "request body too large");
    chunks.push(chunk);
  }
  if (!chunks.length) return {};
  const raw = Buffer.concat(chunks).toString("utf8");
  if (!raw.trim()) return {};
  try {
    return JSON.parse(raw);
  } catch {
    throw new HTTPErrorJSON(400, "invalid JSON body");
  }
}

function summarize(state) {
  return {
    level: state?.level,
    status: state?.status,
    end_reason: state?.end_reason,
    turn: state?.turn,
    score: state?.score,
    workers: Array.isArray(state?.workers) ? state.workers.length : null,
    trees: Array.isArray(state?.trees) ? state.trees.length : null,
  };
}

class ServerState {
  constructor() {
    this.logger = new JSONLLogger(RUNTIME_DIR, ACCESS_LOG_PATH, EVENT_LOG_PATH, TRACE_LOG_PATH);
    this.currentGame = null;
    this.newGameCount = 0;
    this.requestCount = 0;
    this.traceSeq = 0;
    this.traceEntries = [];
    this.stopping = false;
    const token = process.env.TASK_RUN_TOKEN || `${Date.now()}::${crypto.randomUUID()}`;
    this.runTokenHash = crypto.createHash("sha256").update(token).digest("hex");
    this.bootNonce = crypto.randomUUID();
  }

  serverInfo() {
    return {
      run_token_hash: this.runTokenHash,
      boot_nonce: this.bootNonce,
      request_count: this.requestCount,
      new_game_count: this.newGameCount,
      level: MAPLE_SAP_LEVEL,
      server_version: SERVER_VERSION,
    };
  }

  trace(category, message, fields = {}) {
    this.traceSeq += 1;
    const entry = { seq: this.traceSeq, category, message, fields: safeCopy(fields), ts_unix: Date.now() / 1000 };
    this.traceEntries.push(entry);
    if (this.traceEntries.length > TRACE_LIMIT) this.traceEntries.splice(0, this.traceEntries.length - TRACE_LIMIT);
    this.logger.trace(category, entry);
  }

  traceSnapshot(limit) {
    const bounded = Math.max(1, Math.min(TRACE_LIMIT, Number(limit) || 40));
    return {
      server_info: this.serverInfo(),
      has_active_game: this.currentGame !== null,
      trace_count: Math.min(bounded, this.traceEntries.length),
      entries: this.traceEntries.slice(-bounded),
      current_game_summary: this.currentGame ? summarize(this.currentGame.publicState()) : null,
    };
  }
}

const STATE = new ServerState();

async function route(req, res) {
  STATE.requestCount += 1;
  const parsed = new URL(req.url || "/", `http://${req.headers.host || "localhost"}`);
  let status = 500;
  let detail = "internal";
  try {
    if (req.method === "GET" && parsed.pathname === "/health") {
      status = 200;
      detail = "health";
      sendJson(res, status, { ok: true, status: "healthy", server_info: STATE.serverInfo(), has_active_game: STATE.currentGame !== null });
      return;
    }
    if (req.method === "POST" && parsed.pathname === "/new_game") {
      if (STATE.currentGame) throw new HTTPErrorJSON(409, "game already active");
      const body = await readJson(req);
      const checked = validateSeed(body?.seed);
      if (!checked.seed) throw new HTTPErrorJSON(400, checked.error);
      STATE.currentGame = new MapleSapGame(checked.seed, { level: MAPLE_SAP_LEVEL });
      STATE.newGameCount += 1;
      const payload = { ...STATE.currentGame.publicState(), server_info: STATE.serverInfo() };
      status = 200;
      detail = "new_game";
      STATE.trace("new_game", "initialized Maple Sap run", summarize(payload));
      sendJson(res, status, payload);
      return;
    }
    if (req.method === "GET" && parsed.pathname === "/state") {
      if (!STATE.currentGame) throw new HTTPErrorJSON(400, "no active game");
      status = 200;
      detail = "state";
      sendJson(res, status, { ...STATE.currentGame.publicState(), server_info: STATE.serverInfo() });
      return;
    }
    if (req.method === "POST" && parsed.pathname === "/act") {
      if (!STATE.currentGame) throw new HTTPErrorJSON(400, "no active game");
      const body = await readJson(req);
      const payload = { ...STATE.currentGame.step(body), server_info: STATE.serverInfo() };
      status = 200;
      detail = "act";
      STATE.trace("act", "advanced Maple Sap turn", summarize(payload));
      sendJson(res, status, payload);
      return;
    }
    if (req.method === "GET" && parsed.pathname === "/trace") {
      status = 200;
      detail = "trace";
      sendJson(res, status, STATE.traceSnapshot(parsed.searchParams.get("limit")));
      return;
    }
    throw new HTTPErrorJSON(404, `no route for ${req.method} ${parsed.pathname}`);
  } catch (error) {
    status = error instanceof HTTPErrorJSON ? error.statusCode : 500;
    detail = error?.message || String(error);
    STATE.logger.event("request_error", { method: req.method, path: parsed.pathname, status_code: status, detail });
    const payload = error instanceof HTTPErrorJSON ? { error: error.message, ...error.extra } : { error: "internal server error", detail };
    sendJson(res, status, payload);
  } finally {
    STATE.logger.access({ method: req.method || "GET", path: parsed.pathname, status_code: status, detail });
  }
}

const server = http.createServer((req, res) => {
  route(req, res).catch((error) => {
    STATE.logger.event("uncaught_request_error", { detail: error?.stack || String(error) });
    sendJson(res, 500, { error: "internal server error" });
  });
});

function stop(reason) {
  if (STATE.stopping) return;
  STATE.stopping = true;
  STATE.logger.event("server_stop", { reason, host: HOST, port: PORT, level: MAPLE_SAP_LEVEL });
  server.close(() => process.exit(0));
  setTimeout(() => process.exit(0), 5000).unref();
}

process.once("SIGINT", () => stop("SIGINT"));
process.once("SIGTERM", () => stop("SIGTERM"));

STATE.logger.event("server_start", { host: HOST, port: PORT, level: MAPLE_SAP_LEVEL, runtime_dir: RUNTIME_DIR });
server.listen(PORT, HOST, () => {
  STATE.trace("server", "listening", { host: HOST, port: PORT, level: MAPLE_SAP_LEVEL });
});
