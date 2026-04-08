# Battleship with Javalin API and JavaScript Terminal UI

Build a terminal Battleship game under /app — Java backend with game engine, SQLite, and Javalin HTTP API, plus Node.js CLI and TUI clients. Three milestones.

Milestone 1: Game Engine, Database, and API

Write a Java game engine class at /app/src/main/java/com/battleship/GameEngine.java with static methods createGame, placeShips, and fireShot. createGame returns map data that includes a non-empty string id for the new game. placeShips(gameId, playerId, placements) takes any string as playerId with no pre-registration needed. fireShot(gameId, row, col) returns result (hit/miss/sink), gameOver (bool), and winner (string or null — must be null when gameOver is false). Duplicate shots must throw an exception without advancing the turn.

10x10 board, standard fleet in order: 5, 4, 3, 3, 2. Reject placements that overlap or touch diagonally. Enforce turn alternation. Game ends when one side has no ships left.

Persist to SQLite at /app/data/games.db using JDBC. Create the data directory if needed and initialize all tables on server startup, idempotently. All column names snake_case. Tables: players (id TEXT PK, name TEXT), games (id TEXT PK, player1_id, player2_id, state — exactly "waiting"/"active"/"finished"), shots (game_id, shooter_id, row, col, result), scores (player_id TEXT PK, wins, total_games). When fireShot returns gameOver true, immediately update scores — winner's wins +1, both players' total_games +1.

Javalin HTTP API with a starter entry point at /app/server (a shell script that runs the compiled JAR). The app must bind to 0.0.0.0 on the port from the PORT env var, defaulting to 5000. All responses JSON. Build via Maven — a starter pom.xml is provided. Endpoints:

- POST /register (name) → 201 with playerId, name
- POST /games (playerId) → 201 with gameId, playerId, status "waiting"
- POST /games/:gameId/join (playerId) → 200 with gameId, status "active". 404 if game missing, 400 or 404 if full
- POST /games/:gameId/place (playerId, ships array of {row, col, length, orientation "horizontal"/"vertical"}) → 200 on success, 400 on invalid placement when that game exists and the player belongs to it. Both players must place before shots are allowed
- POST /games/:gameId/shots (playerId, row, col) → 200 with result, gameOver, winner. Always include gameOver and winner keys; winner null when gameOver false. Duplicate shot → 400 without advancing turn. Wrong turn/bad state → 400, bad game/player → 404
- GET /games/:gameId → 200 with gameId, status, player1Id, player2Id. 404 if not found
- GET /scores → 200 with scores array containing playerId, name, wins, totalGames
- GET /games/:gameId/history → 200 with shot entries (shooterId, row, col, result). 404 if not found
- GET /health → 200

Milestone 2: Node CLI

Implement /app/game-cli.js, reads API_BASE_URL env var (default http://127.0.0.1:5000). Commands: register --name, create-game --playerId, join-game --gameId --playerId, place --gameId --playerId --ships (JSON array), fire --gameId --playerId --row --col, status --gameId, run-demo --name. Each command prints its result as JSON to stdout. register writes /app/output/session.json with playerId, create-game adds gameId to it. run-demo plays a full automated two-player game and writes /app/output/game_summary.json with gameId, winner, and shots array. Make sure /app/output exists before writing. Pin npm deps to exact versions.

Milestone 3: Node TUI

A starter /app/game-tui.js exists with blessed installed via /app/package.json and grid rendering scaffolding in place. Complete it to display a 10x10 grid with visual hit/miss/sink feedback via colors or symbols. Must support --demo mode: node game-tui.js --demo runs an automated game via the API, renders the board(s) to stdout, and exits 0. Uses API_BASE_URL (default http://127.0.0.1:5000). If adding npm deps, pin to exact versions.

Pin all Maven dependencies to exact versions in pom.xml (no version ranges).
