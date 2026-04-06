# Minesweeper with C++ Crow API, SQLite, and React UI

Build a Minesweeper game backed by a native C++ HTTP API using Crow and SQLite, with a React UI and an automated demo run. Implement in four milestones. All code and data live under /app.

Create the required runtime entrypoints at these exact paths: /app/server, /app/ui/dist/index.html, and /app/demo. Persist game data to /app/data/games.db.

Milestone 1: Game engine and SQLite backend in C++. Use a 16x16 board with 40 mines. Implement first-reveal safety (if a mine would be hit on first reveal, regenerate the board). Cascade reveal when a cell shows 0 adjacent mines. Win when all non-mine cells are revealed; lose when a mine is revealed. Reject invalid moves (out of bounds, reveal already revealed or flagged cell, flag revealed cell). Create /app/data if needed, initialize /app/data/games.db and all required tables on server startup before handling any API request, and make startup initialization idempotent. Use snake_case column names. The database must include a games table with at least id and state columns. Bind the server to 0.0.0.0 and use PORT (default 5000). Implement GET /health returning 200 JSON. Implement POST /games returning 201 JSON with gameId. Implement GET /games/:gameId returning 200 JSON with gameId (string), state (string, one of "active", "won", or "lost"), gameOver (bool), won (bool), and lost (bool); 404 JSON if missing. Implement GET /games/:gameId/board returning 200 JSON with the 2D board (each cell: -1 hidden, -2 flagged, 0-8 revealed count) and 404 JSON if missing.

Milestone 1 engine module contract: build the native server entrypoint at /app/server from /app/src/server.cpp. Implement the engine in /app/src/engine.hpp and /app/src/engine.cpp. Place the engine types and functions in a minesweeper namespace. The engine must expose create_game() and reveal_cell(Game& game, int row, int col). The Game struct must include board, game_over, won, lost, and first_reveal_done. Each Cell in board must include mine, adjacent, revealed, and flagged so the engine supports mine-count and win/loss behavior checks.

Milestone 2: Full API. Implement POST /games/:gameId/reveal with JSON body:
```json
{ "row": 0, "col": 0 }
```
Return 200 with updated board, gameOver, won, lost. For both reveal and flag requests, the row and col values must be integers. Return 400 for invalid input, including non-integer coordinates, wrong cell state (including already revealed cells), or invalid game state; 404 for missing game. Implement POST /games/:gameId/flag with JSON body:
```json
{ "row": 0, "col": 0 }
```
to toggle flag; return 200 with updated board; return 400 for revealed cells, invalid input, or invalid game state (including after game over); 404 for missing game. All API responses, including errors, must be JSON with Content-Type application/json.

Milestone 3: Edit the existing React UI at /app/ui/src/App.tsx. The starter UI is provided in the task. Use API_BASE_URL when set, otherwise default to http://127.0.0.1:5000. Render a playable 16x16 board with visual feedback for hidden, flagged, and revealed cells using these markers: hidden ".", flagged "F", and revealed "0" through "8". Support creating a new game, revealing cells, and toggling flags through the API. Build the frontend output to /app/ui/dist/.

UI test contract for milestone 3:
- New game button: data-testid="new-game"
- Board container: data-testid="board"
- Board cells: data-testid="cell-{row}-{col}" (example: cell-0-0)
- Flag mode toggle: data-testid="toggle-flag-mode"
- Without flag mode, clicking a cell must reveal it.
- While flag mode is active, clicking a cell must toggle its flag state instead of revealing it.
- Hidden cells must render as "."
- Flagged cells must render as "F"

Milestone 4: Automated demo player. Implement /app/demo to create a game via API, make random or simple heuristic reveal/flag moves until win or loss, and write /app/output/demo_result.json when complete. The JSON must include:
```json
{
  "gameId": "string",
  "outcome": "won or lost",
  "moves": 1
}
```
Ensure /app/output exists before writing.

