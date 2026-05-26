Add /app/solver2.mjs for the same warehouse picking simulator. Keep /app/src and /app/package.json unchanged, inspect GET /state, and submit ONE strategy with POST /plan. Later /plan calls return 409.

Use the same strategy payload shape from the first milestone. Passing runs end with status complete and end_reason submitted_strategy.

For this milestone, level 2 has a larger cross-dock warehouse with 5 robots, 32 shelves, more order waves, tighter charging and packing tradeoffs, and needs a score of at least 12000.
