Build a terminal Battleship game under /app with three components: a game engine with a Django HTTP API backed by SQLite, a CLI client, and a TUI client.

The engine contract (file locations, exports, game rules, server and persistence requirements) is in /app/engine-contract.md. The HTTP API spec is in /app/api-reference.md. The database schema is in /app/db-schema.sql.

Across milestones, persistence must use Python sqlite3 at /app/data/games.db; create /app/data when needed, initialize tables idempotently on server startup, and use snake_case column names as in /app/db-schema.sql. The Django server in /app/server.py must bind to 0.0.0.0, honor the PORT environment variable, and use port 5000 when PORT is not set. Pin every Python dependency in /app/requirements.txt to an exact version (no >=, no ranges) and pin every npm dependency in /app/package.json to an exact version (no ^ or ~).

Milestone 1: Get the game engine, database, and HTTP API working together. The server at /app/server.py should let players register, create and join games, place ships, and play through a full match via the API, with scores tracked in /app/data/games.db.

Milestone 2: Build a CLI client at /app/game-cli.js as described in /app/cli-reference.md. It should drive the API from the command line, writing session state to /app/output/session.json and game results to /app/output/game_summary.json.

Milestone 3: A starter TUI exists at /app/game-tui.js with blessed and grid scaffolding already in place. Complete it so --demo plays an automated game via the API, renders the board with visual hit/miss/sink feedback to stdout, and exits 0. Uses API_BASE_URL (default http://127.0.0.1:5000).
