Write solver files in /app for the Node.js 24 ESM codebase in /app/src. A seeded run is ready before the solver is called with `node /app/<solver_file> <base_url>`. Leave /app/src and /app/package.json unchanged.

You can use GET /state to inspect the public state and POST /act to submit actions. Public state includes `level`, `turn`, `score`, `status`, `end_reason`, `catalog`, `owned_plants`, `zones`, `prices`, `display_summary`, `recent_sales`, `ledger`, `market`, `last_turn`, and `rules`. POST /act accepts { `actions`: [...] }. You can review /app/src for generation, care, growth, pricing, demand, public state, and the action API. Passing runs end with status == "complete" and end_reason == "horizon".

Milestone 1: Implement /app/solver.mjs for level 1, which has a small house, a shorter catalog, forgiving variety pressure, and requires a score of at least 14000.
