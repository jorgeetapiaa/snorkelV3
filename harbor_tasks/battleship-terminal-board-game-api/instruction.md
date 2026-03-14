# Battleship REST API Service

We need a terminal-first Battleship-style game service in Node.js under /app. It should manage player sessions, track scores, and expose a REST API for registration, creating/joining games, placing ships, and firing shots. Use Express for the API and SQLite (better-sqlite3) for persistence. All code and data live under /app. The server listens on process.env.PORT || 3000. Implement in order: (1) in-memory game engine, (2) SQLite persistence, (3) Express REST API.

## Requirements

- Put the game engine under /app (e.g. game-engine.js or src/game-engine.js). It must export exactly createGame, placeShips, and fireShot (those names). createGame creates a game and returns an id. placeShips(gameId, playerId, placements) places ships for a player—playerId can be any string (no pre-registration required). The engine stores boards internally by playerId. fireShot(gameId, row, col) returns an object with result (hit|miss|sink), gameOver (boolean), and winner (string|null) on every successful shot; when gameOver is false, winner must be null. Duplicate shots at a previously targeted cell must be rejected at the engine level (for example by throwing an error), and duplicate-shot rejection must not advance turn state. The engine must be loadable as a Node module.
- Use a 10×10 board and the standard fleet (one ship each of length 5, 4, 3, 3, 2). Placements array must match fleet order: index 0 = length 5, index 1 = length 4, index 2 = length 3, index 3 = length 3, index 4 = length 2. Reject placements that overlap or touch another ship (including diagonally). Enforce turn order and return a clear outcome per shot. The game ends when one side has no ships left.
- Persist to SQLite at /app/data/games.db with better-sqlite3 (pin the version). Store players, games, shot history, and aggregate scores so the API can serve them. Create the data directory if it does not exist. Initialize /app/data/games.db and all required tables during server startup before handling any API request; initialization must be idempotent (safe on every start). Use snake_case for all database column names. Required schema:
  - players: id (TEXT PRIMARY KEY), name (TEXT)
  - games: id (TEXT PRIMARY KEY), player1_id (TEXT), player2_id (TEXT), state (TEXT: waiting|active|finished)
  - shots: game_id (TEXT), shooter_id (TEXT), row (INTEGER), col (INTEGER), result (TEXT)
  - scores: player_id (TEXT PRIMARY KEY), wins (INTEGER), total_games (INTEGER)
  When a shot ends the game (fireShot returns gameOver: true), immediately persist the winner's win and both players' total_games updates to the scores table.
- Run the server via node server.js or npm start from /app, listening on the PORT env (default 3000). All API responses must be JSON.
- POST /register: body: name. Return 201 with playerId and name. Persist in players table.
- POST /games: body: playerId. Return 201 with gameId, playerId, status "waiting". Creator is player 1.
- POST /games/:gameId/join: body: playerId. Return 200 with gameId, status "active" when joined. Return 404 if game missing, 404 or 400 if game full.
- Allowed game state values are exactly: "waiting" (created, waiting for player 2), "active" (both players joined and game in progress), "finished" (game over). Use these exact strings in persistence and API responses.
- POST /games/:gameId/place: body: playerId, ships (array of row, col, length, orientation horizontal|vertical). Return 200 on success, 400 for invalid placement. Both players must place before shots are allowed.
- POST /games/:gameId/shots: body: playerId, row, col. Return 200 with result (hit|miss|sink), gameOver (boolean), and winner (string|null) on every successful shot response. Always include gameOver and winner keys; when gameOver is false, winner must be null. Duplicate shots at a previously targeted cell are invalid: return 400 and do not advance the turn. Return 400 for wrong turn or bad state, 404 for bad game or player.
- GET /games/:gameId: Return 200 with gameId, status, player1Id, player2Id (and anything else needed for clients). Return 404 if not found.
- GET /scores: Return 200 with a scores array (playerId, name, wins, totalGames). Back it with the scores table. When fireShot returns gameOver: true, immediately update the scores table: increment the winner's wins, increment both players' total_games.
- GET /games/:gameId/history: Return 200 with shot history entries containing at least shooterId, row, col, result. Return 404 if game not found.
- GET /health must return HTTP 200 so tests can wait for server readiness.
- Pin every npm dependency (no ^ or ~ in version ranges).
