import crypto from "node:crypto";
import http from "node:http";
import { CONFIG, SERVER_VERSION } from "./config.mjs";
import { conflict, errorBody, HttpError, methodNotAllowed, notFound } from "./http/errors.mjs";
import { appendJsonLine, ensureParent } from "./logger/jsonl.mjs";
import { RestaurantKitchenGame } from "./game/index.mjs";
import { validatePlanPayload, validateSeedPayload } from "./game/validate.mjs";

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
    plan_submitted: state?.plan_submitted ?? null,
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
    plan_submitted: game ? !!game.plan_submitted : false,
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

async function route(req, res) {
  const url = new URL(req.url, `http://${req.headers.host || "localhost"}`);
  if (req.method === "GET" && url.pathname === "/health") {
    sendJson(res, 200, { ok: true, server_info: serverInfo(), has_active_game: game !== null });
    return;
  }
  if (req.method === "POST" && url.pathname === "/new_game") {
    if (game) throw conflict("a Restaurant Kitchen run is already active");
    const seed = validateSeedPayload(await readBody(req));
    game = new RestaurantKitchenGame(seed, CONFIG.level, serverInfo);
    newGameCount += 1;
    addTrace("game", "created", { seed, level: CONFIG.level });
    sendJson(res, 200, game.publicState());
    return;
  }
  if (req.method === "GET" && url.pathname === "/state") {
    if (!game) throw notFound("no active Restaurant Kitchen run");
    sendJson(res, 200, game.publicState());
    return;
  }
  if (req.method === "POST" && url.pathname === "/plan") {
    if (!game) throw notFound("no active Restaurant Kitchen run");
    if (game.plan_submitted) throw conflict("strategy already submitted for this Restaurant Kitchen run");
    const plan = validatePlanPayload(await readBody(req), game.config);
    const state = game.submitPlan(plan);
    addTrace("plan", "submitted", summarizeState(state));
    sendJson(res, 200, state);
    return;
  }
  if (req.method === "GET" && url.pathname === "/trace") {
    sendJson(res, 200, traceSnapshot(Number.parseInt(url.searchParams.get("limit") || "50", 10)));
    return;
  }
  if (["GET", "POST"].includes(req.method)) throw notFound("unknown route");
  throw methodNotAllowed();
}

const server = http.createServer((req, res) => {
  const started = Date.now();
  requestCount += 1;
  route(req, res).catch((error) => {
    const status = error instanceof HttpError ? error.status : 500;
    addTrace("error", "request failed", { status, message: error instanceof Error ? error.message : String(error) });
    sendJson(res, status, errorBody(error));
  }).finally(() => {
    const url = new URL(req.url, `http://${req.headers.host || "localhost"}`);
    appendJsonLine(CONFIG.accessLogPath, { method: req.method, path: url.pathname, status: res.statusCode, ms: Date.now() - started });
  });
});

server.listen(CONFIG.port, CONFIG.host, () => {
  addTrace("server", "listening", { host: CONFIG.host, port: CONFIG.port, level: CONFIG.level });
  console.log(`Restaurant Kitchen ${SERVER_VERSION} listening on ${CONFIG.host}:${CONFIG.port}`);
});

for (const signal of ["SIGTERM", "SIGINT"]) {
  process.on(signal, () => {
    addTrace("server", "shutdown", { signal });
    server.close(() => process.exit(0));
    setTimeout(() => process.exit(0), 5000).unref();
  });
}
