# Minesweeper with C++ API, SQLite, and React UI

Build a Minesweeper game backed by a C++ HTTP API and SQLite, with a React UI and an automated demo run. Implement in four milestones. All code and data live under /app.

Create the required runtime entrypoints at these exact paths: /app/server (compiled binary), /app/ui/dist/index.html, and /app/demo (compiled binary). Persist game data to /app/data/games.db.

Milestone 1: Game engine and SQLite backend in C++. Use a 16x16 board with 40 mines. Implement first-reveal safety (if a mine would be hit on first reveal, regenerate the board). Cascade reveal when a cell shows 0 adjacent mines. Win when all non-mine cells are revealed; lose when a mine is revealed. Reject invalid moves (out of bounds, reveal already revealed or flagged cell, flag revealed cell). Create /app/data if needed, initialize /app/data/games.db and all required tables on server startup before handling any API request, and make startup initialization idempotent. Use snake_case column names. The database must include a games table with at least id and state columns. Bind the server to 0.0.0.0 and use PORT (default 5000). Implement GET /health returning 200 JSON. Implement POST /games returning 201 JSON with gameId. Implement GET /games/:gameId returning 200 JSON with gameId and state, where state is one of "active", "won", or "lost", and 404 JSON if missing. Implement GET /games/:gameId/board returning 200 JSON with the 2D board (each cell: -1 hidden, -2 flagged, 0-8 revealed count) and 404 JSON if missing.

Milestone 1 engine contract: compile the C++ sources with make. The compiled server binary must be at /app/server and the literal string 0.0.0.0 must appear in the C++ source files under /app/src/. The engine must be declared in /app/src/engine.hpp and implemented in /app/src/engine.cpp. The header must export createGame() and revealCell(game, row, col), and define BOARD_SIZE as a compile-time constant (16). The engine game object must include board (a 2D array of cells), gameOver, won, lost, and firstRevealDone. Each cell in board must include mine, adjacent, revealed, and flagged so the engine supports mine-count and win/loss behavior checks.

Milestone 2: Full API. Implement POST /games/:gameId/reveal with JSON body:
```json
{ "row": 0, "col": 0 }
```
Return 200 with updated board, gameOver, won, lost. Return 400 for invalid input, wrong cell state (including already revealed cells), or invalid game state; 404 for missing game. Implement POST /games/:gameId/flag with JSON body:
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
- While flag mode is active, clicking a cell must toggle its flag state instead of revealing it.
- Hidden cells must render as "."
- Flagged cells must render as "F"

Milestone 4: Automated demo player. Implement /app/demo (compiled C++ binary) to create a game via API, make random or simple heuristic reveal/flag moves until win or loss, and write /app/output/demo_result.json when complete. The demo must exit with code 0 on success. The JSON must include:
```json
{
  "gameId": "string",
  "outcome": "won or lost",
  "moves": 1
}
```
Ensure /app/output exists before writing.

