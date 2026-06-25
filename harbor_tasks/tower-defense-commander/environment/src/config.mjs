export const SERVER_VERSION = "tower-defense-commander/1.0.0";

function envNumber(name, fallback) {
  const raw = process.env[name];
  if (raw === undefined || raw === "") return fallback;
  const parsed = Number.parseInt(raw, 10);
  return Number.isFinite(parsed) ? parsed : fallback;
}

export const CONFIG = {
  host: process.env.HOST || "0.0.0.0",
  port: envNumber("PORT", 8813),
  level: envNumber("TOWER_DEFENSE_LEVEL", 1),
  bodyLimitBytes: envNumber("BODY_LIMIT_BYTES", 262144),
  runtimeDir: process.env.RUNTIME_DIR || "/app/runtime",
  accessLogPath: process.env.ACCESS_LOG_PATH || "/app/runtime/access.jsonl",
  eventLogPath: process.env.EVENT_LOG_PATH || "/app/runtime/events.jsonl",
  traceLogPath: process.env.TRACE_LOG_PATH || "/app/runtime/trace.jsonl",
};
