# Runtime

The server reads HOST, PORT, WAREHOUSE_PICKING_LEVEL, RUNTIME_DIR, ACCESS_LOG_PATH, EVENT_LOG_PATH, and TRACE_LOG_PATH.

Logs are JSONL files under /app/runtime by default. The verifier starts the server on a loopback port and initializes a seeded game before invoking the solver.
