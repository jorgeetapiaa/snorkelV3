Battleship with Flask API and JavaScript Terminal UI

Build a terminal Battleship game under /app — Python backend with game engine, SQLite, and Flask HTTP API, plus Node.js CLI and TUI clients. Three milestones.

Milestone 1: Game Engine, Database, and API

Write a Python game engine at /app/game_engine.py (or /app/src/game_engine.py) that is importable and exports exactly the names create_game, place_ships, and fire_shot. The create_game callable returns a mapping that includes an id string key. place_ships(game_id, player_id, placements) accepts any string player_id without pre-registration; calling place_ships is what assigns a player to the game (the engine has no separate join step). fire_shot(game_id, row, col) returns result (hit, miss, or sink), game_over (boolean), and winner (string or null — winner must be null whenever game_over is false). Duplicate shots must raise an error without advancing the turn.

10x10 board, standard fleet in order: 5, 4, 3, 3, 2. Reject placements that overlap or touch diagonally. Enforce turn alternation. Game ends when one side has no ships left.

Persist to SQLite at /app/data/games.db using Python sqlite3. Create the data directory if needed and initialize all tables on server startup, idempotently. All column names snake_case. Tables: players (id TEXT PK, name TEXT), games (id TEXT PK, player1_id, player2_id, state — exactly "waiting"/"active"/"finished"), shots (game_id, shooter_id, row, col, result), scores (player_id TEXT PK, wins, total_games). When fire_shot reports game_over true, immediately update scores — winner wins +1, both players total_games +1.

Flask HTTP API with entry point /app/server.py that starts the dev server bound to 0.0.0.0 (PORT env var defaulting to 5000). All responses JSON. Routes, status codes, request and response field names, and error behavior are defined in /app/api-reference.md (read that file when implementing the HTTP layer).

List every Python package the backend uses in /app/requirements.txt using exact PEP 440 pins (package==version lines only, no ^, ~, or range operators).

Milestone 2: Node CLI

Implement /app/game-cli.js, reads API_BASE_URL env var (default http://127.0.0.1:5000). Commands: register --name, create-game --playerId, join-game --gameId --playerId, place --gameId --playerId --ships (JSON array), fire --gameId --playerId --row --col, status --gameId, run-demo --name. Each command prints its result as JSON to stdout. register writes /app/output/session.json with playerId, create-game adds gameId to it. run-demo plays a full automated two-player game and writes /app/output/game_summary.json with gameId, winner, and shots array. Make sure /app/output exists before writing. Pin npm deps to exact versions.

Milestone 3: Node TUI

A starter /app/game-tui.js exists with blessed installed via /app/package.json and grid rendering scaffolding in place. Complete it to display a 10x10 grid with visual hit/miss/sink feedback via colors or symbols. Must support --demo mode: node game-tui.js --demo runs an automated game via the API, renders the board(s) to stdout, and exits 0. Uses API_BASE_URL (default http://127.0.0.1:5000). If adding npm deps, pin to exact versions.
