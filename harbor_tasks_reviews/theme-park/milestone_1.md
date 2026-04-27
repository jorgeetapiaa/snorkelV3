Create solver files in /app for the codebase in /app/src. A run is initialized before the solver is called with `node /app/<solver_file> <base_url>`. You can use GET /state and POST /act. Do not modify /app/src or /app/package.json.

Public state includes `rides`, `workers`, `workers_summary`, `park`, `last_turn`, `daily_history`, `ledger`, and `rules`; you can review /app/src/game/publicState.mjs, /app/src/workers/commands.mjs, and /app/src for public state, action formats, mechanics, and scoring. Actions are sent as `{ "moves": [{ "from": "gate", "to": "R01", "count": 3 }] }`, with move counts and per-turn limits defined by `rules`. Passing runs end with status == "complete" and end_reason == "horizon".

Milestone 1: Implement /app/solver.mjs for level 1, which includes one 150-turn day with 6 rides, 28 workers, and requires a score threshold of at least 8000.
