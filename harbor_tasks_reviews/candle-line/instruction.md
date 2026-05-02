Create `/app/solver.mjs` for the JavaScript codebase in `/app/src`. One run is already initialized before `node /app/solver.mjs <base_url>` is called. You can use `GET /state` and `POST /act`; `/app/src` and `/app/package.json` are hash-checked and must remain unchanged.

Public state includes `catalog`, `market_offers`, `inventory`, `incoming_shipments`, `curing_batches`, `finished_inventory`, `line_state`, `recent_history`, `ledger`, `rules`, and `action_schema`. You can review `/app/src/game`, `/app/src/production`, `/app/src/market`, and `/app/src/demand` for public state, scent matching, batch timing, scoring, and the action format. `POST /act` accepts `{ samplers, purchases, productions }`, where each production uses one inventory wax lot plus 1-3 inventory scent lots whose units total the candle’s `fragrance_need`.

Passing runs finish with `status == "complete"` and `end_reason == "horizon"`. Achieve a score of at least `52000`.
