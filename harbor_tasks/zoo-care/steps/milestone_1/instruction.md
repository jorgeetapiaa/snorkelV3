Write solver files in /app for the Node.js ESM zoo care simulator under /app/src. A seeded tournament is initialized before the solver is invoked with: node /app/solver.mjs <base_url>. Leave /app/src and /app/package.json unchanged. You can use GET /state to inspect the species catalog, keepers, feed and clean stations, vet clinics, guest plaza, and scoring rules, then submit ONE strategy via POST /plan. The server scores the hidden guest waves immediately, and later /plan calls return 409.

Public state includes level, seed, species, species_summary, keepers, feed_stations, clean_stations, vet_clinics, guest_plaza, guest_wave_count, visit_count, score, status, end_reason, plan_submitted, minimum_score, allowed_habitats, scoring, tournament, and server_info. The strategy payload is:

```json
{
  "strategy": {
    "habitat_priority": ["savanna", "jungle", "wetland", "arctic"],
    "keeper_assignments": {
      "keeper": "feed_first",
      "vet": "health_first",
      "guide": "guest_first"
    },
    "weights": {
      "health_penalty": 30,
      "cleanliness_penalty": 24,
      "guest_bonus": 20,
      "vip_guest_bonus": 30,
      "feed_bonus": 14
    },
    "rotation_batch_size": 2
  }
}
```

Habitat names must be in allowed_habitats. Passing runs end with status complete and end_reason submitted_strategy.

For this milestone, implement /app/solver.mjs for level 1. It has a small morning safari with 3 keepers, 10 species, short guest waves, and needs a score of at least 3200. The sample plan at /app/examples/minimal-plan.json is only a format illustration; submitting it unchanged is rejected, so tune and submit your own strategy.
