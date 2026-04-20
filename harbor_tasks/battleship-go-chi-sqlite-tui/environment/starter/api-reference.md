# HTTP API reference

Normative routes and JSON shapes for the chi server built from /app/cmd/server (binary at /app/server). Trailing slashes optional if every path below works without one. Every response (success or error) must set Content-Type application/json and return a JSON body — including /health.

- POST /register with body name → 201 JSON with playerId, name
- POST /games with body playerId → 201 JSON with gameId, playerId, status waiting
- POST /games/:gameId/join with body playerId → 200 JSON with gameId, status active. 404 if game missing, 400 or 404 if full
- POST /games/:gameId/place with body playerId and ships array of objects row, col, length, orientation horizontal or vertical → 200 on success, 400 on invalid placement. Both players must place before shots are allowed
- POST /games/:gameId/shots with body playerId, row, col → 200 JSON with result, gameOver, winner. Always include gameOver and winner keys; winner null when gameOver is false. Duplicate shot → 400 without advancing turn. Wrong turn or bad state → 400, bad game or player → 404
- GET /games/:gameId → 200 JSON with gameId, status, player1Id, player2Id. 404 if not found
- GET /scores → 200 JSON object with a scores key whose value is an array of objects with playerId, name, wins, totalGames
- GET /games/:gameId/history → 200 JSON object with gameId and a history key whose value is an array of objects with shooterId, row, col, result. 404 if not found
- GET /health → 200 JSON with a status key (e.g., status ok). Content-Type must be application/json (not text/plain).
