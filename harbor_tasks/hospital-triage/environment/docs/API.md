# API

GET /health returns server status.

POST /new_game accepts { "seed": 123 } and creates one seeded run for the configured level.

GET /state returns the public hospital state, including conditions, clinicians, treatment rooms, imaging bays, trauma bays, triage desk, scoring rules, status, and any submitted tournament summary.

POST /plan accepts a single strategy object and immediately scores all hidden patient surges. Later /plan calls return 409.

GET /trace?limit=50 returns recent diagnostic trace entries.
