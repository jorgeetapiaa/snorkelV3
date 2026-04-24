import path from "node:path";

export const HOST = process.env.HOST || "127.0.0.1";
export const PORT = Number.parseInt(process.env.PORT || "8780", 10);
export const GAME_LEVEL = Number.parseInt(process.env.THEME_PARK_LEVEL || "1", 10);
export const SERVER_VERSION = "1.0.0";
export const BODY_LIMIT = 256 * 1024;
export const TRACE_LIMIT = 120;
export const RUNTIME_DIR = process.env.RUNTIME_DIR || "/app/runtime";
export const ACCESS_LOG_PATH = process.env.ACCESS_LOG_PATH || path.join(RUNTIME_DIR, "access.jsonl");
export const EVENT_LOG_PATH = process.env.EVENT_LOG_PATH || path.join(RUNTIME_DIR, "events.jsonl");
export const TRACE_LOG_PATH = process.env.TRACE_LOG_PATH || path.join(RUNTIME_DIR, "trace.jsonl");
