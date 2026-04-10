# Battleship with NestJS API and Typescript Terminal UI

Build a terminal Battleship game under /app — TypeScript backend with game engine, SQLite, and NestJS API, plus Node.js CLI and TUI clients. A tsconfig.json is already provided in the starter. Three milestones.

Milestone 1: Game Engine, Database, and API

Write a game engine at /app/game_engine.ts (or /app/src/game_engine.ts) that exports exactly create_game, place_ships, and fire_shot. create_game returns {"id": "..."}. place_ships(game_id, player_id, placements) takes any string as player_id with no pre-registration needed. fire_shot(game_id, row, col) returns result (hit/miss/sink), game_over (bool), and winner (string or null — must be null when game_over is false). Duplicate shots must throw an error without advancing the turn. fire_shot must throw before both players have finished placing ships, and must throw when row or column is outside 0 through 9.

10x10 board, standard fleet: exactly five ships with lengths 5, 4, 3, 3, and 2. place_ships must reject any other length set. Reject placements that overlap or touch diagonally. Game ends when one side has no ships left.

Persist to SQLite at /app/data/games.db using better-sqlite3. Create the data directory if needed and initialize all tables on server startup, idempotently. All column names snake_case. Tables: players (id TEXT PK, name TEXT), games (id TEXT PK, player1_id, player2_id, state — exactly "waiting"/"active"/"finished"), shots (game_id, shooter_id, row, col, result), scores (player_id TEXT PK, wins, total_games). When fire_shot returns game_over true, immediately update scores — winner's wins +1, both players' total_games +1.

NestJS API at /app/server.ts using TypeScript decorators, bind 0.0.0.0, PORT env var defaulting to 5000. All responses JSON. Endpoints:

- POST /register (name) → 201 with playerId, name
- POST /games (playerId) → 201 with gameId, playerId, status "waiting"
- POST /games/:gameId/join (playerId) → 200 with gameId, status "active". 404 if game missing, 400 or 404 if full
- POST /games/:gameId/place (playerId, ships array of {row, col, length, orientation "horizontal"/"vertical"}) → 200 on success, 400 on invalid placement. Both players must place before shots are allowed
- POST /games/:gameId/shots (playerId, row, col) → 200 with result, gameOver, winner. Always include gameOver and winner keys; winner null when gameOver false. Duplicate shot → 400 without advancing turn. Bad state → 400, bad game/player → 404
- GET /games/:gameId → 200 with gameId, status, player1Id, player2Id. 404 if not found
- GET /scores → 200 with scores array containing playerId, name, wins, totalGames
- GET /games/:gameId/history → 200 with shot entries (shooterId, row, col, result). 404 if not found
- GET /health → 200
