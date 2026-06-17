Add /app/solver3.mjs for the same zoo care simulator. Keep /app/src and /app/package.json unchanged, inspect GET /state, and submit ONE strategy with POST /plan. Later /plan calls return 409.

The strategy payload shape is defined at /app/schemas/plan.schema.json. Habitat names must be in allowed_habitats. Passing runs end with status complete and end_reason submitted_strategy.

For this milestone, level 3 has a holiday weekend with 8 keepers, dual feed and clean stations per habitat, long hidden guest waves, and needs a score of at least 14200. The sample plan at /app/examples/minimal-plan.json is only a format illustration; submitting it unchanged is rejected, so tune and submit your own strategy.
