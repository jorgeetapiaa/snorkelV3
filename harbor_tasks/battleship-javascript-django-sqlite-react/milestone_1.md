# Battleship with Django API, SQLite, and React UI

Build a Battleship game under /app — Python backend with game engine, SQLite, and Django HTTP API, plus a Node.js CLI and a React browser UI. Three milestones.

Milestone 1: Game Engine, Database, and API

Write a Python game engine at /app/game_engine.py (or /app/src/game_engine.py) that's importable and exports exactly create_game, place_ships, and fire_shot. create_game returns {"id": "..."}. For place_ships(game_id, player_id, placements), player_id must already exist in the players table in /app/data/games.db and must be that game's player1_id or player2_id. fire_shot(game_id, row, col) returns result (hit/miss/sink), game_over (bool), and winner (string or null — must be null when game_over is false). Duplicate shots must raise an error without advancing the turn.

10x10 board, standard fleet in order: 5, 4, 3, 3, 2. Reject placements that overlap or touch diagonally. Enforce turn alternation. Game ends when one side has no ships left.

Persist to SQLite at /app/data/games.db using Python sqlite3. Create the data directory if needed and initialize all tables on server startup, idempotently. All column names snake_case. Tables: players (id TEXT PK, name TEXT), games (id TEXT PK, player1_id, player2_id, state — exactly "waiting"/"active"/"finished"), shots (id INTEGER PRIMARY KEY AUTOINCREMENT, game_id, shooter_id, row, col, result), scores (player_id TEXT PK, wins, total_games). When fire_shot returns game_over true, immediately update scores — winner's wins +1, both players' total_games +1.

Django HTTP API with entry point /app/server.py that starts the dev server bound to 0.0.0.0 (PORT env var defaulting to 5000). The file must set DJANGO_SETTINGS_MODULE (for example via os.environ.setdefault) to a real Django settings module under /app, import Django using at least one from django.<module> line (a bare import django line alone is not enough unless you use get_wsgi_application for WSGI bootstrap), and start HTTP using Django development server startup by calling django.core.management.execute_from_command_line with runserver or django.core.management.call_command with runserver. All responses JSON. Same paths and semantics as a typical REST layer: trailing slashes off is fine as long as the listed paths work. Endpoints:

- POST /register (name) → 201 with playerId, name
- POST /games (playerId) → 201 with gameId, playerId, status "waiting"
- POST /games/:gameId/join (playerId) → 200 with gameId, status "active". 404 if game missing, 400 or 404 if full
- POST /games/:gameId/place (playerId, ships array of {row, col, length, orientation "horizontal"/"vertical"}) → 200 on success, 400 on invalid placement. Both players must place before shots are allowed
- POST /games/:gameId/shots (playerId, row, col) → 200 with result, gameOver, winner. Always include gameOver and winner keys; winner null when gameOver false. Duplicate shot → 400 without advancing turn. Wrong turn/bad state → 400, bad game/player → 404
- GET /games/:gameId → 200 with gameId, status, player1Id, player2Id. 404 if not found
- GET /scores → 200 with scores array containing playerId, name, wins, totalGames
- GET /games/:gameId/history → 200 with shot entries (shooterId, row, col, result). 404 if not found
- GET /health → 200

So a browser UI on another port (for example http://127.0.0.1:3000) can call the API during development, GET /health, POST /register, and the OPTIONS preflight used for POST to /register must succeed with Access-Control-Allow-Origin (matching or *) and preflight must allow POST.

Pin all Python dependencies to exact versions (no ^ or ~).
