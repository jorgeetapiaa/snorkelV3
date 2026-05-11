# HTTP API

GET /health returns server health and whether a factory run is active.

POST /new_game accepts a JSON object with an integer seed and initializes one run for the configured level.

GET /state returns the public catalog, current score, status, plan flag, and economics from the latest accepted plan.

POST /plan accepts one rates object. The first valid plan is scored immediately. Later plan submissions for the same run return a conflict response.

GET /trace returns recent in-memory trace entries for local debugging.
