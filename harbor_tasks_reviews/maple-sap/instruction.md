Implement solvers for the codebase in `/app/src`. One game is already initialized before the solver is called with `node /app/<solver_file> <base_url>`. You can use `GET /state` and `POST /act`. Do not modify `/app/src` or `/app/package.json`.

Important public state fields include `camp`, `map_rows`, `workers`, `trees`, `score_summary`, `last_turn`, `rules`, and `action_schema`; you can review `/app/src/game/public`, `/app/src/game/actions`, and `/app/src/game` for the full public state, action formats, mechanics, and scoring. Passing runs end with `status == "complete"` and `end_reason == "horizon"`.

Milestone 1: Implement `/app/solver.mjs` for level 1, which includes 72 turns, an 11x11 forest, 2 workers, 30 trees, and requires a score of at least 22000.

Milestone 2: Add `/app/solver2.mjs` for level 2, which includes 125 turns, a 15x15 forest, 4 workers, 70 trees, and requires a score of at least 90000.

Milestone 3: Add `/app/solver3.mjs` for level 3, which includes 190 turns, a 21x21 forest, 8 workers, 150 trees, and requires a score of at least 340000.
