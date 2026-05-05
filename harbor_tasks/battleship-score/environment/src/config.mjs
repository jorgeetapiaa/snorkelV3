const DEFAULT_LEVEL = Number.parseInt(process.env.BATTLESHIP_SCORE_LEVEL ?? "1", 10);

export const SERVER_VERSION = "1.0.0";

export const CONFIG = {
  host: process.env.HOST ?? "127.0.0.1",
  port: Number.parseInt(process.env.PORT ?? "8780", 10),
  level: Number.isFinite(DEFAULT_LEVEL) ? DEFAULT_LEVEL : 1,
  bodyLimitBytes: 512 * 1024,
  accessLogPath: process.env.ACCESS_LOG_PATH ?? "/app/runtime/access.jsonl",
  eventLogPath: process.env.EVENT_LOG_PATH ?? "/app/runtime/events.jsonl",
  traceLogPath: process.env.TRACE_LOG_PATH ?? "/app/runtime/trace.jsonl",
};
