Add /app/solver3.mjs for the same warehouse picking simulator. Keep /app/src and /app/package.json unchanged, inspect GET /state, and submit ONE strategy with POST /plan. Later /plan calls return 409.

Use the same strategy payload shape from the earlier milestones. Passing runs end with status complete and end_reason submitted_strategy.

For this milestone, level 3 has a dense fulfillment warehouse with 8 robots, 58 shelves, long hidden order waves, stronger congestion pressure, and needs a score of at least 20500.
