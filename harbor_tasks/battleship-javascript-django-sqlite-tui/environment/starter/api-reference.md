Battleship API Endpoint Reference

All responses are JSON with Content-Type application/json.

POST /register
  Request body: name (string)
  Response 201: playerId, name

POST /games
  Request body: playerId (string)
  Response 201: gameId, playerId, status "waiting"

POST /games/:gameId/join
  Request body: playerId (string)
  Response 200: gameId, status "active"
  404 if game not found, 400 or 404 if game is already full

POST /games/:gameId/place
  Request body: playerId (string), ships (array of objects with row, col, length, orientation where orientation is "horizontal" or "vertical")
  Response 200 on success, 400 on invalid placement
  Both players must place before shots are allowed

POST /games/:gameId/shots
  Request body: playerId (string), row (int), col (int)
  Response 200: result (hit/miss/sink), gameOver (bool), winner (string or null)
  Always include gameOver and winner keys. winner must be null when gameOver is false.
  Duplicate shot returns 400 without advancing the turn.
  Wrong turn or bad game state returns 400. Unknown game or player returns 404.

GET /games/:gameId
  Response 200: gameId, status, player1Id, player2Id
  404 if not found

GET /scores
  Response 200: scores array with entries containing playerId, name, wins, totalGames

GET /games/:gameId/history
  Response 200: shot entries with shooterId, row, col, result
  404 if not found

GET /health
  Response 200
