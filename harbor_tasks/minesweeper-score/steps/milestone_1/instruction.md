Write solver files in /app for the Node.js 24 ESM Minesweeper strategy simulator under /app/src. A seeded tournament is initialized before the solver is invoked with: node /app/solver.mjs <base_url>. Leave /app/src and /app/package.json unchanged. You can use GET /state to inspect the board dimensions, allowed cells, and scoring rules, then submit ONE strategy via POST /plan. The server scores the hidden boards immediately, and later /plan calls return 409.

Public state includes level, seed, width, height, mine_count, rounds, reveal_goal, score, status, end_reason, plan_submitted, allowed_cells, scoring, tournament, and server_info. The strategy payload is:

```json
{
  "strategy": {
    "opening_cells": ["0,0"],
    "weights": {
      "zero_bonus": 30,
      "number_bonus": 8,
      "edge_penalty": 2,
      "frontier_bonus": 12,
      "risk_penalty": 100
    },
    "flag_threshold": 0.75
  }
}
```

Opening cells must be in allowed_cells. Passing runs end with status complete and end_reason submitted_strategy.

For this milestone, implement /app/solver.mjs for level 1. It uses six-by-six boards with six mines and needs a score of at least 5100.
