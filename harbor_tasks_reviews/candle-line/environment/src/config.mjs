import path from "node:path";

function envInt(name, fallback) {
  const raw = process.env[name];
  if (raw == null || raw === "") return fallback;
  const value = Number(raw);
  if (!Number.isInteger(value)) throw new Error(`${name} must be an integer`);
  return value;
}

function envText(name, fallback) {
  const raw = process.env[name];
  return raw == null || raw === "" ? fallback : raw;
}

export function loadConfig() {
  const runtimeDir = envText("RUNTIME_DIR", "/app/runtime");
  return {
    host: envText("HOST", "127.0.0.1"),
    port: envInt("PORT", 8780),
    level: envInt("CANDLE_LINE_LEVEL", 1),
    taskRunToken: envText("TASK_RUN_TOKEN", ""),
    runtimeDir,
    accessLogPath: envText("ACCESS_LOG_PATH", path.join(runtimeDir, "access.jsonl")),
    eventLogPath: envText("EVENT_LOG_PATH", path.join(runtimeDir, "events.jsonl")),
    traceLogPath: envText("TRACE_LOG_PATH", path.join(runtimeDir, "trace.jsonl")),
  };
}
