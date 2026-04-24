Create solvers for the codebase in `/app/src`. A run is initialized before the solver is called with `node /app/<solver_file> <base_url>`. You can use `GET /state` and `POST /act`. Do not modify `/app/src` or `/app/package.json`.

Useful public state fields include `rides`, `workers`, `workers_summary`, `park`, `last_turn`, `daily_history`, `ledger`, and `rules`; you can review `src/game/publicState.mjs` for the public state, `src/workers/commands.mjs` for action payloads, and `src/game/index.mjs`, `src/game/rides.mjs`, `src/guests/queue.mjs`, and `src/game/scoring.mjs` for mechanics and scoring. Passing runs end with `status == "complete"` and `end_reason == "horizon"`.

Milestone 1: Implement `/app/solver.mjs` for level 1, which includes one 150-turn day with 6 rides, 28 workers, and requires a score threshold of at least 8000.

Milestone 2: Add `/app/solver2.mjs` for level 2, which includes one 300-turn day with 12 rides, 64 workers, and requires a score threshold of at least 8100.

Milestone 3: Add `/app/solver3.mjs` for level 3, which includes three 400-turn days on the same park with 20 rides, 88 workers, visible prior-day history, and requires a score threshold of at least 8050.
