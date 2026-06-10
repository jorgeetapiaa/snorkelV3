import crypto from "node:crypto";
import http from "node:http";
import { CONFIG, SERVER_VERSION } from "./config.mjs";
import { conflict, errorBody, HttpError, methodNotAllowed, notFound } from "./http/errors.mjs";
import { appendJsonLine, ensureParent } from "./logger/jsonl.mjs";
import { ZombieSurvivalGame } from "./game/index.mjs";
import { validateAugmentPayload, validateSeedPayload } from "./game/validate.mjs";

ensureParent(CONFIG.accessLogPath);
ensureParent(CONFIG.eventLogPath);
ensureParent(CONFIG.traceLogPath);

let game = null;
let newGameCount = 0;
let requestCount = 0;
let traceSeq = 0;
const traceEntries = [];
const TRACE_LIMIT = 200;
const runToken = process.env.TASK_RUN_TOKEN || `${Date.now()}::${crypto.randomUUID()}`;
const runTokenHash = crypto.createHash("sha256").update(runToken).digest("hex");
const bootNonce = crypto.randomUUID();

function serverInfo() {
  return {
    server_version: SERVER_VERSION,
    level: CONFIG.level,
    new_game_count: newGameCount,
    request_count: requestCount,
    run_token_hash: runTokenHash,
    boot_nonce: bootNonce,
  };
}

function summarizeState(state) {
  return {
    level: state?.level ?? null,
    status: state?.status ?? null,
    end_reason: state?.end_reason ?? null,
    score: state?.score ?? null,
    wave: state?.wave ?? null,
  };
}

function addTrace(category, message, fields = {}) {
  traceSeq += 1;
  const entry = { seq: traceSeq, ts_unix: Date.now() / 1000, category, message, fields };
  traceEntries.push(entry);
  if (traceEntries.length > TRACE_LIMIT) {
    traceEntries.splice(0, traceEntries.length - TRACE_LIMIT);
  }
  appendJsonLine(CONFIG.traceLogPath, entry);
}

function traceSnapshot(limit) {
  const bounded = Math.max(1, Math.min(TRACE_LIMIT, limit));
  return {
    server_info: serverInfo(),
    has_active_game: game !== null,
    status: game ? game.status : null,
    trace_count: Math.min(bounded, traceEntries.length),
    entries: traceEntries.slice(-bounded),
    current_game_summary: game ? summarizeState(game.publicState()) : null,
  };
}

function sendJson(res, status, body) {
  const text = JSON.stringify(body);
  res.writeHead(status, {
    "content-type": "application/json; charset=utf-8",
    "content-length": Buffer.byteLength(text),
  });
  res.end(text);
}

function readBody(req) {
  return new Promise((resolve, reject) => {
    const chunks = [];
    let total = 0;
    req.on("data", (chunk) => {
      total += chunk.length;
      if (total > CONFIG.bodyLimitBytes) {
        reject(new HttpError(413, "request body too large"));
        req.destroy();
        return;
      }
      chunks.push(chunk);
    });
    req.on("end", () => {
      if (!chunks.length) {
        resolve({});
        return;
      }
      try {
        resolve(JSON.parse(Buffer.concat(chunks).toString("utf8")));
      } catch {
        reject(new HttpError(400, "request body must be valid JSON"));
      }
    });
    req.on("error", reject);
  });
}

async function handle(req, res) {
  const started = Date.now();
  const url = new URL(req.url || "/", `http://${req.headers.host || "localhost"}`);
  requestCount += 1;
  try {
    if (url.pathname === "/health" && req.method === "GET") {
      sendJson(res, 200, { ok: true, has_active_game: game !== null, server_info: serverInfo() });
      return;
    }
    if (url.pathname === "/trace") {
      if (req.method !== "GET") throw methodNotAllowed();
      const limit = Number.parseInt(url.searchParams.get("limit") || "80", 10);
      if (!Number.isInteger(limit) || limit <= 0) throw new HttpError(400, "trace limit must be a positive integer");
      sendJson(res, 200, traceSnapshot(limit));
      return;
    }
    if (url.pathname === "/new_game") {
      if (req.method !== "POST") throw methodNotAllowed();
      if (game !== null) throw conflict("a zombie survival run is already active");
      const payload = await readBody(req);
      const seed = validateSeedPayload(payload);
      newGameCount += 1;
      game = new ZombieSurvivalGame(seed, CONFIG.level, serverInfo);
      appendJsonLine(CONFIG.eventLogPath, { event: "new_game", level: CONFIG.level, seed });
      const state = game.publicState();
      addTrace("new_game", "initialized zombie survival run", summarizeState(state));
      sendJson(res, 200, state);
      return;
    }
    if (url.pathname === "/state") {
      if (req.method !== "GET") throw methodNotAllowed();
      if (!game) throw conflict("no active zombie survival run; call /new_game first");
      sendJson(res, 200, game.publicState());
      return;
    }
    if (url.pathname === "/wave") {
      if (req.method !== "POST") throw methodNotAllowed();
      if (!game) throw conflict("no active zombie survival run; call /new_game first");
      const state = game.playNextWave();
      appendJsonLine(CONFIG.eventLogPath, {
        event: "wave_played",
        level: CONFIG.level,
        wave: state.wave,
        score: state.score,
        status: state.status,
      });
      addTrace("wave", "simulated survival wave", summarizeState(state));
      sendJson(res, 200, state);
      return;
    }
    if (url.pathname === "/augment") {
      if (req.method !== "POST") throw methodNotAllowed();
      if (!game) throw conflict("no active zombie survival run; call /new_game first");
      const payload = await readBody(req);
      const choice = validateAugmentPayload(payload);
      const state = game.chooseAugment(choice);
      appendJsonLine(CONFIG.eventLogPath, {
        event: "augment_chosen",
        level: CONFIG.level,
        wave: state.wave,
        choice,
      });
      addTrace("augment", "applied augment choice", { ...summarizeState(state), choice });
      sendJson(res, 200, state);
      return;
    }
    throw notFound();
  } catch (error) {
    const status = error instanceof HttpError ? error.status : (error && error.status) || 500;
    appendJsonLine(CONFIG.eventLogPath, {
      event: "request_error",
      level: CONFIG.level,
      path: url.pathname,
      status,
      detail: error instanceof Error ? error.message : String(error),
    });
    if (!res.headersSent) {
      sendJson(res, status, errorBody(error));
    }
  } finally {
    appendJsonLine(CONFIG.accessLogPath, { method: req.method, path: url.pathname, status: res.statusCode, ms: Date.now() - started });
  }
}

const server = http.createServer((req, res) => {
  handle(req, res).catch((error) => {
    if (!res.headersSent) sendJson(res, 500, errorBody(error));
  });
});

function stop(reason) {
  appendJsonLine(CONFIG.eventLogPath, { event: "server_stop", reason, level: CONFIG.level });
  server.close(() => process.exit(0));
  setTimeout(() => process.exit(0), 5000).unref();
}

process.once("SIGINT", () => stop("SIGINT"));
process.once("SIGTERM", () => stop("SIGTERM"));

appendJsonLine(CONFIG.eventLogPath, { event: "server_start", level: CONFIG.level, host: CONFIG.host, port: CONFIG.port });
server.listen(CONFIG.port, CONFIG.host, () => {
  console.log(`zombie-survival server listening on ${CONFIG.host}:${CONFIG.port}`);
});
