# Battleship with Flask API and JavaScript Terminal UI

Build a terminal-based interactive Battleship game that integrates with a Flask API for game state management. Implement in three stages: (1) game engine, SQLite, and Flask API, (2) Node CLI, (3) Node TUI. All code and data live under /app.

## Milestone 1: Game Engine, Database, and API

### Game Engine

- Put the game engine under /app (e.g. game_engine.py or src/game_engine.py). It must export exactly create_game, place_ships, and fire_shot (those names). create_game creates a game and returns {"id": "..."}. place_ships(game_id, player_id, placements) places ships for a player—player_id can be any string (no pre-registration required). The engine stores boards internally by player_id. fire_shot(game_id, row, col) returns a dict with result (hit|miss|sink), game_over (boolean), and winner (string|null) on every successful shot; when game_over is false, winner must be null. Duplicate shots at a previously targeted cell must be rejected at the engine level (raise an error), and duplicate-shot rejection must not advance turn state. The engine must be importable as a Python module.
- Use a 10×10 board and the standard fleet (one ship each of length 5, 4, 3, 3, 2). Placements array must match fleet order: index 0 = length 5, index 1 = length 4, index 2 = length 3, index 3 = length 3, index 4 = length 2. Reject placements that overlap or touch another ship (including diagonally). Enforce turn order and return a clear outcome per shot. The game ends when one side has no ships left.

### Database

- Persist to SQLite at /app/data/games.db with Python sqlite3. Store players, games, shot history, and aggregate scores so the API can serve them. Create the data directory if it does not exist. Initialize /app/data/games.db and all required tables during server startup before handling any API request; initialization must be idempotent (safe on every start). Use snake_case for all database column names. Required schema:
  - players: id (TEXT PRIMARY KEY), name (TEXT)
  - games: id (TEXT PRIMARY KEY), player1_id (TEXT), player2_id (TEXT), state (TEXT: waiting|active|finished)
  - shots: game_id (TEXT), shooter_id (TEXT), row (INTEGER), col (INTEGER), result (TEXT)
  - scores: player_id (TEXT PRIMARY KEY), wins (INTEGER), total_games (INTEGER)
  When a shot ends the game (fire_shot returns game_over: true), immediately persist the winner's win and both players' total_games updates to the scores table.

### API

- Implement Flask API at /app/server.py. API binds to 0.0.0.0 and uses PORT (default 5000). Run the server via python server.py or flask run from /app. All API responses must be JSON.
- POST /register: body: name. Return 201 with playerId and name. Persist in players table.
- POST /games: body: playerId. Return 201 with gameId, playerId, status "waiting". Creator is player 1.
- POST /games/:gameId/join: body: playerId. Return 200 with gameId, status "active" when joined. Return 404 if game missing, 404 or 400 if game full.
- Allowed game state values are exactly: "waiting" (created, waiting for player 2), "active" (both players joined and game in progress), "finished" (game over). Use these exact strings in persistence and API responses.
- POST /games/:gameId/place: body: playerId, ships (array of row, col, length, orientation horizontal|vertical). Return 200 on success, 400 for invalid placement. Both players must place before shots are allowed.
- POST /games/:gameId/shots: body: playerId, row, col. Return 200 with result (hit|miss|sink), gameOver (boolean), and winner (string|null) on every successful shot response. Always include gameOver and winner keys; when gameOver is false, winner must be null. Duplicate shots at a previously targeted cell are invalid: return 400 and do not advance the turn. Return 400 for wrong turn or bad state, 404 for bad game or player.
- GET /games/:gameId: Return 200 with gameId, status, player1Id, player2Id (and anything else needed for clients). Return 404 if not found.
- GET /scores: Return 200 with a scores array (playerId, name, wins, totalGames). Back it with the scores table. When fire_shot returns game_over: true, immediately update the scores table: increment the winner's wins, increment both players' total_games.
- GET /games/:gameId/history: Return 200 with shot history entries containing at least shooterId, row, col, result. Return 404 if game not found.
- GET /health must return HTTP 200 so tests can wait for server readiness.

## Milestone 2: Node CLI

- Implement Node CLI at /app/game-cli.js. CLI uses API_BASE_URL (default http://127.0.0.1:5000).
- CLI commands: register --name <name>, create-game --playerId <id>, join-game --gameId <id> --playerId <id>, place --gameId <id> --playerId <id> --ships <json>, fire --gameId <id> --playerId <id> --row <r> --col <c>, status --gameId <id>, run-demo --name <name>.
- register creates player via API and writes /app/output/session.json with playerId.
- create-game creates game via API and appends gameId to session.json (or writes both playerId and gameId).
- run-demo performs an automated two-player game via API and writes /app/output/game_summary.json with gameId, winner, and shots (history). Ensure /app/output exists before writing.
- Pin any npm dependencies (exact versions).

## Milestone 3: Node TUI

- Implement a terminal TUI at /app/game-tui.js using a JavaScript TUI framework (e.g., blessed, ink) for a visually interactive experience. The TUI must display a 10×10 grid with visual feedback for hit/miss/sink (e.g., colors, symbols). It must support --demo mode: when run as node game-tui.js --demo, it performs an automated two-player game via the API and outputs a visual representation of the board(s) to stdout, then exits with code 0. The TUI uses API_BASE_URL (default http://127.0.0.1:5000) like the CLI. Pin any npm dependencies (exact versions).

## Files

- API: /app/server.py
- CLI: /app/game-cli.js
- TUI: /app/game-tui.js
- Game engine: /app/game_engine.py or /app/src/game_engine.py
- Database: /app/data/games.db
- Output: /app/output/session.json, /app/output/game_summary.json

## Dependencies

- Pin every Python dependency (exact version, no ^ or ~).
