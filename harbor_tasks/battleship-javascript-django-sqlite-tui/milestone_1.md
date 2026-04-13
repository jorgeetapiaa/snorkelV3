Build a terminal Battleship game under /app — Python backend with a game engine, SQLite persistence, and a Django HTTP API, plus a Node.js CLI client and a blessed-based TUI. Three milestones.

Milestone 1: Game Engine, Database, and API

Write a Python game engine at /app/game_engine.py (or /app/src/game_engine.py) that is importable and exports exactly three functions: create_game, place_ships, and fire_shot. create_game returns a dict with an "id" key. place_ships(game_id, player_id, placements) takes any string as player_id with no pre-registration needed. fire_shot(game_id, row, col) returns result (hit/miss/sink), game_over (bool), and winner (string or null — must be null when game_over is false). Duplicate shots must raise an error without advancing the turn.

The board is 10x10 with a standard fleet in order: 5, 4, 3, 3, 2. Reject placements that overlap or touch diagonally. Enforce turn alternation. The game ends when one side has no ships left.

Persist state to SQLite at /app/data/games.db using Python sqlite3. Create the data directory if needed and initialize all tables on server startup, idempotently. All column names snake_case. Tables: players (id TEXT PK, name TEXT), games (id TEXT PK, player1_id, player2_id, state — exactly "waiting"/"active"/"finished"), shots (game_id, shooter_id, row, col, result), scores (player_id TEXT PK, wins, total_games). When fire_shot returns game_over true, immediately update scores — winner's wins +1, both players' total_games +1.

Stand up a Django HTTP API with entry point /app/server.py that starts the dev server bound to 0.0.0.0, reading the PORT env var (default 5000). All responses must be JSON. The full endpoint contract — paths, methods, request/response fields, and status codes — is in /app/api-reference.md.

Pin all Python dependencies to exact versions in requirements.txt (no ^ or ~).
