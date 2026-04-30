Write solver files in /app for the Node.js 24 ESM codebase under /app/src. A seeded city is initialized before the solver is invoked with: node /app/<solver_file> <base_url>. Leave /app/src and /app/package.json unchanged. You can use GET /state to inspect the city, then submit ONE plan via POST /plan; the server then simulates 15 turns and returns the final state. Subsequent /plan calls return 409.

Public state includes level, seed, turn, score, status, end_reason, city (width, height, tiles, buildings, beds, obstacles), cats (id, color, position, direction, power, state), budget (starting, spent, remaining), command_costs, plan_submitted, arrivals, arrival_bonuses, events, ledger, and rules. The city has three cats (catzilla, meowza, kingclaw) that each need to reach a matching colored bed across the grid; high-value building floors give 500 power, low-value floors give 250, power plants double current power. Mud skips a turn, spike halves power, boulders are impassable and reverse direction. Commands are attached to building floors and execute when that floor is destroyed; turn_north/south/east/west cost 10, stomp doubles the floor's power gain (cost 30), powerup doubles the cat's current power on destruction (cost 30). The plan payload is:

```json
{
  "initial_directions": { "catzilla": "east", "meowza": "east", "kingclaw": "east" },
  "commands": [
    { "building_id": "h1", "floor": 1, "command": "turn_south" },
    { "building_id": "p10", "floor": 0, "command": "turn_east" }
  ]
}
```

Arrival order matters: the first cat to reach its bed gets +2000 power, the second has its power tripled, the third has its power multiplied by five. Dead cats from collisions score zero. You can review /app/src for the full simulator (world generation, mechanics, scoring) and import it from your solver. Passing runs end with status complete and end_reason horizon.

Milestone 1: Implement /app/solver.mjs for level 1, which has a 10x10 grid, a small budget, and requires a score of at least 15000.

Milestone 2: Add /app/solver2.mjs for level 2, which has a 14x14 grid, more buildings and obstacles, a larger budget, and requires a score of at least 18000.

Milestone 3: Add /app/solver3.mjs for level 3, which has an 18x18 grid, the longest paths, the densest building layout, and requires a score of at least 25000.
