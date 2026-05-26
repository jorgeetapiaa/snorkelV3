Write solver files in /app for the Node.js 24 ESM warehouse picking simulator under /app/src. A seeded tournament is initialized before the solver is invoked with: node /app/solver.mjs <base_url>. Leave /app/src and /app/package.json unchanged. You can use GET /state to inspect robots, shelves, packing stations, charging docks, zones, and scoring rules, then submit ONE strategy via POST /plan. The server scores the hidden order waves immediately, and later /plan calls return 409.

Public state includes level, seed, width, height, robots, shelves, shelf_summary, packing_stations, charging_docks, rounds, order_count, score, status, end_reason, plan_submitted, minimum_score, allowed_zones, scoring, tournament, and server_info. The strategy payload is:

```json
{
  "strategy": {
    "zone_priority": ["north", "center", "south"],
    "robot_assignments": {
      "fast": "urgent_first",
      "heavy": "bulk_first",
      "balanced": "nearest_first"
    },
    "weights": {
      "distance_penalty": 8,
      "congestion_penalty": 35,
      "battery_reserve_bonus": 12,
      "packing_bonus": 20,
      "urgent_order_bonus": 25
    },
    "batch_size": 3
  }
}
```

Zone names must be in allowed_zones. Passing runs end with status complete and end_reason submitted_strategy.

For this milestone, implement /app/solver.mjs for level 1. It has a small warehouse with 3 robots, 18 shelves, short order waves, and needs a score of at least 6000.
