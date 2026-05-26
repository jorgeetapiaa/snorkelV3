Write solver files in /app for the Node.js 24 ESM restaurant kitchen simulator under /app/src. A seeded tournament is initialized before the solver is invoked with: node /app/solver.mjs <base_url>. Leave /app/src and /app/package.json unchanged. You can use GET /state to inspect the menu, cooks, prep stations, ovens, expedite window, and scoring rules, then submit ONE strategy via POST /plan. The server scores the hidden delivery rushes immediately, and later /plan calls return 409.

Public state includes level, seed, menu, menu_summary, cooks, prep_stations, ovens, expedite, rushes, ticket_count, score, status, end_reason, plan_submitted, minimum_score, allowed_lines, scoring, tournament, and server_info. The strategy payload is:

```json
{
  "strategy": {
    "line_priority": ["hot", "cold", "pastry"],
    "cook_assignments": {
      "line": "rush_first",
      "grill": "oven_first",
      "pastry": "freshness_first"
    },
    "weights": {
      "prep_congestion_penalty": 30,
      "oven_wait_penalty": 22,
      "spoilage_penalty": 40,
      "delivery_bonus": 18,
      "rush_order_bonus": 28,
      "prep_bonus": 12
    },
    "oven_batch_size": 2
  }
}
```

Line names must be in allowed_lines. Passing runs end with status complete and end_reason submitted_strategy.

For this milestone, implement /app/solver.mjs for level 1. It has a small lunch kitchen with 3 cooks, 10 menu items, short delivery rushes, and needs a score of at least 3100.
