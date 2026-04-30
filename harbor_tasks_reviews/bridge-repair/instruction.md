Create solver files in `/app` for the codebase in `/app/src`. One game is initialized before the solver runs with `node /app/<solver_file> <base_url>`. You can use `GET /state` and `POST /act`. Do not modify `/app/src` or `/app/package.json`.

Public state includes river `nodes`, `edges`, `regions`, `bridges`, `boats`, `cargo`, `recent_reports`, `ledger`, and `rules`; you can review `/app/src/game` for public state, mechanics, scoring, and the action API, e.g. `{ actions: [{ boat_id, type, to|cargo_id }] }`. Passing runs end with `status == "complete"` and `end_reason == "horizon"`.

Milestone 1: Implement `/app/solver.mjs` for level 1, which includes a small river, five bridges, one boat, and requires a score of at least 260000.

Milestone 2: Add `/app/solver2.mjs` for level 2, which includes a branching river, ten bridges, two boats, more cargo, stronger decay pressure, and requires a score of at least 500000.

Milestone 3: Add `/app/solver3.mjs` for level 3, which includes eighteen bridges, three boats, long travel choices, repeated repair opportunities, and requires a score of at least 1000000.
