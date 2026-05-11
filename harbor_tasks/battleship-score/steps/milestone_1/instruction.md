Write solver files in /app for the Node.js 24 ESM codebase under /app/src. A seeded board is initialized before the solver is invoked with: node /app/solver.mjs <base_url>. Leave /app/src and /app/package.json unchanged. You can use GET /state to inspect the board, then submit ONE plan via POST /plan. The server simulates the full shot horizon and returns the final state, and later /plan calls return 409.

Public state includes level, seed, score, status, end_reason, plan_submitted, board, fleet, shot_plan, placements, ledger, events, rules, and server_info. The board has a revealed shot heatmap and an ordered base shot sequence. When a shot hits a ship cell that does not sink the ship, the next hunt_followup_count shots come from neighboring cells in hunt_priority order before falling back to the base sequence, so adjacent ships are risky. The plan payload is:

```json
{
  "placements": [
    { "ship_id": "battleship", "row": 0, "col": 0, "orientation": "horizontal" },
    { "ship_id": "cruiser_a", "row": 5, "col": 2, "orientation": "vertical" }
  ]
}
```

Each ship in the fleet must be placed exactly once, every ship cell must fit on the board, and ships must not overlap. Passing runs end with status complete and end_reason horizon.

For this milestone, implement /app/solver.mjs for level 1. It has an 8x8 board, a four-ship fleet, a two-peak heatmap, and needs a score of at least 3500.
