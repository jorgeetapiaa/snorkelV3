The power dispatch simulator is an HTTP service for a single-day economic dispatch problem. A seeded run is initialized before your solver is invoked with: node /app/solver.mjs <base_url>. Read the base URL from that argument, inspect the grid with GET /state, then submit one dispatch schedule with POST /plan. The server scores the whole horizon immediately, so only the first plan counts and later /plan calls return 409.

The dispatch mechanics and scoring are documented in /app/docs, the plan and state shapes are in /app/schemas, and /app/examples holds a sample state fragment plus a shape-only plan that is not itself a valid schedule.

Implement /app/solver.mjs for level 1, a small island microgrid with solar, a slow cheap coal baseload, and a fast costly gas peaker over a 24 hour horizon. Dispatch cost-effectively while covering demand so the net score reported in /state is at least 92000.
