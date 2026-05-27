# HTTP API

GET /health returns server health and whether a run is active.

POST /new_game accepts a JSON object with an integer seed and starts one Water Network Valves tournament for the configured level.

GET /state returns public demand and intake forecasts, pump and valve limits, tank limits, pressure bands, current score, and any completed tournament summary.

POST /plan accepts one strategy object. The first valid strategy is scored immediately. Later strategy submissions for the same run return a conflict response.

GET /trace returns recent in-memory trace entries for local debugging.
