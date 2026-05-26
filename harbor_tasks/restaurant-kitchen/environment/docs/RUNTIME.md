# Runtime

The server listens on port 8798 by default. Set RESTAURANT_KITCHEN_LEVEL to choose the milestone level. Logs are written under /app/runtime when RUNTIME_DIR is set.

The verifier starts its own server process per test case and initializes one seeded run before invoking the solver.
