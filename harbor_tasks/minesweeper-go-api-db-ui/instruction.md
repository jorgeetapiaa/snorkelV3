# Minesweeper with Go API, SQLite, and UI

Build a Minesweeper game backed by a Go HTTP API and SQLite, with a terminal UI and an automated demo player. Implement in four milestones. All code and data live under /app.

Create the required binaries at these exact paths: /app/server and /app/game-tui. The game engine source must exist at either /app/engine/game.go or /app/game_engine.go. Persist game data to /app/data/games.db.

Milestone 1: Game engine and SQLite backend. Use a 16×16 board with 40 mines. Implement first-reveal safety (if a mine would be hit on first reveal, regenerate the board). Cascade reveal when a cell shows 0 adjacent mines. Win when all non-mine cells are revealed; lose when a mine is revealed. Reject invalid moves (out of bounds, reveal already revealed or flagged cell, flag revealed cell). Create /app/data if needed, initialize /app/data/games.db and all required tables on server startup before handling any API request, and make startup initialization idempotent. Use snake_case column names. Bind the server to 0.0.0.0 and use PORT (default 5000). Implement GET /health returning 200. Implement POST /games returning 201 with gameId. Implement GET /games/:gameId returning 200 with game status and 404 if missing. Implement GET /games/:gameId/board returning 200 with the 2D board (each cell: -1 hidden, -2 flagged, 0-8 revealed count) and 404 if missing.

Milestone 2: Full API. Implement POST /games/:gameId/reveal with JSON body { "row": r, "col": c } returning 200 with updated board, gameOver, won, lost. Return 400 for invalid input, wrong cell state, or invalid game state; 404 for missing game. Implement POST /games/:gameId/flag with JSON body { "row": r, "col": c } to toggle flag; return 400 for revealed cells or invalid input, 404 for missing game. All API responses, including errors, must be JSON with Content-Type application/json.

Milestone 3: Edit the existing UI at /app/cmd/tui/main.go. The starter UI is provided in the task. Edit it to build the 16×16 minesweeper playing board using the API and data provided. The TUI must use API_BASE_URL when set, otherwise default to http://127.0.0.1:5000. Support /app/game-tui --demo to run an automated game via the API, print a 16×16 board representation to stdout, include visual feedback for hidden, flagged, and revealed cells (e.g., ., F, 0-8), and exit with code 0.

Milestone 4: Automated demo player. Extend game-tui --demo (or provide a demo binary) to write /app/output/demo_result.json when the automated game completes. The JSON must include: gameId (string), outcome ("won" or "lost"), and moves (integer, number of reveal/flag actions taken). Create game via API, make random or simple heuristic moves until win or loss, then write the summary. Ensure /app/output exists before writing.

Pin all Go module dependencies to exact versions in /app/go.mod.
