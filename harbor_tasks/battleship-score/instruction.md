Write solver files in /app for the Node.js 24 ESM codebase under /app/src. A seeded board is initialized before the solver is invoked with: node /app/<solver_file> <base_url>. Leave /app/src and /app/package.json unchanged. You can use GET /state to inspect the board, then submit ONE plan via POST /plan; the server simulates the full shot horizon and returns the final state. Subsequent /plan calls return 409.

Public state includes level, seed, score, status, end_reason, plan_submitted, board (width, height), fleet (ship_id, length), shot_plan (base_sequence, heatmap, horizon_shots, hunt_followup_count, hunt_priority), placements, ledger, events, rules, and server_info. The board has a fully revealed shot heatmap and an ordered base shot sequence; whenever a shot hits a ship cell that does not sink the ship, the next hunt_followup_count shots come from neighbors (in hunt_priority order) before falling back to the base sequence, so adjacent ships get punished. Score = sum over rounds of untouched_cell_bonus_per_round * (untouched ship cells) + alive_ship_bonus * (ships afloat at end) - hit_penalty * (hits taken) - sink_penalty * (ships sunk). The plan payload is:

```json
{
  "placements": [
    { "ship_id": "battleship", "row": 0, "col": 0, "orientation": "horizontal" },
    { "ship_id": "cruiser_a", "row": 5, "col": 2, "orientation": "vertical" }
  ]
}
```

Each ship in the fleet must be placed exactly once, every ship cell must fit on the board, and ships must not overlap. You can review /app/src for the world generator, mechanics, and scoring and import it from your solver. Passing runs end with status complete and end_reason horizon.

Milestone 1: Implement /app/solver.mjs for level 1, which has an 8x8 board, a four-ship fleet, a two-peak heatmap, and requires a score of at least 3500.

Milestone 2: Add /app/solver2.mjs for level 2, which has a 10x10 board, a five-ship fleet including a carrier, a three-peak heatmap, and requires a score of at least 6500.

Milestone 3: Add /app/solver3.mjs for level 3, which has a 12x12 board, a seven-ship fleet, a four-peak heatmap with a longer hunt followup, and requires a score of at least 12000.
