Write solver files in /app for the Node.js 22 ESM power dispatch simulator under /app/src. A seeded run is initialized before the solver is invoked with: node /app/solver.mjs <base_url>. Leave /app/src and /app/package.json unchanged. You can use GET /state to inspect the grid, then submit ONE dispatch schedule via POST /plan. The server scores the whole horizon immediately and later /plan calls return 409.

Public state includes level, seed, grid_name, horizon_hours, score, status, end_reason, plan_submitted, minimum_score, energy_price, voll, spill_cost, demand, generators, economics, and server_info. The demand array gives the megawatts needed each hour. Each generator has a capacity, a marginal cost per megawatt-hour, a ramp_up limit, and an init_output; renewable generators also publish an hourly availability array. The mechanics and scoring are documented in /app/docs and the plan and state shapes are in /app/schemas. The plan payload maps every generator id to an array of integer hourly outputs covering the full horizon:

```json
{
  "schedule": {
    "solar": [0, 0, 0],
    "coal": [45, 50, 55],
    "gas_peaker": [0, 10, 20]
  }
}
```

Every generator id must appear exactly once. Each hourly output must be between 0 and that generator's capacity, must not rise by more than its ramp_up from the previous hour (the hour before hour 0 is its init_output), and for renewables must not exceed that hour's availability; ramping down is unrestricted. Each megawatt-hour served earns the energy price, generation is charged each generator's marginal cost, unserved demand is charged voll, and supply above demand is charged spill_cost. Passing runs end with status complete and end_reason submitted_plan. The sample at /app/examples/minimal-plan.json only illustrates the shape and is not a valid schedule.

For this milestone, implement /app/solver.mjs for level 1, a small island microgrid with solar, a slow cheap coal baseload, and a fast costly gas peaker over a 24 hour horizon. Dispatch cost-effectively while covering demand so the net score reported in /state is at least 92000.
