Write solver files in /app for the Node.js 24 ESM factory simulator under /app/src. A seeded factory run is initialized before the solver is invoked with: node /app/solver.mjs <base_url>. Leave /app/src and /app/package.json unchanged. You can use GET /state to inspect the catalog, then submit ONE plan via POST /plan. The server scores 24 hours of revenue and later /plan calls return 409.

Public state includes level, seed, score, status, end_reason, plan_submitted, horizon_hours, catalog, economics, and server_info. The catalog lists resources, machines, and final products. Resources and machines charge their planned hourly rates even when inventory is left over or a machine produces more than the final products can use. The plan payload is:

```json
{
  "rates": {
    "peanut": 20,
    "peanut_butter": 10,
    "pbj_sandwich": 8
  }
}
```

Include every resource, machine, and product id exactly once in rates. A rate may be 0, or an integer between that node's min_rate and max_rate. Passing runs end with status complete and end_reason submitted_plan.

For this milestone, implement /app/solver.mjs for level 1. It has a small sandwich line with two final products and needs a 24 hour net score of at least 9000.
