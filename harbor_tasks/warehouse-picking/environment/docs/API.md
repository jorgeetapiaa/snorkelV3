# API

GET /health returns server status.

POST /new_game accepts { "seed": 123 } and creates one seeded run for the configured level.

GET /state returns the public warehouse state, including layout, robots, shelves, stations, docks, scoring rules, status, and any submitted tournament summary.

POST /plan accepts a single strategy object and immediately scores all hidden order waves. Later /plan calls return 409.

GET /trace?limit=50 returns recent diagnostic trace entries.
