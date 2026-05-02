Build a Minesweeper game with a TypeScript HTTP API on top of NestJS, SQLite persistence, a React UI, and an automated demo player. The runtime entrypoints are /app/server.js, /app/ui/dist/index.html, and /app/demo.js. Game data persists to /app/data/games.db. The starter under /app already has a NestJS health controller, a games controller stub at /app/src/games.controller.ts whose route signatures and request/response interfaces fix the API surface, the engine data shapes at /app/src/types.ts, and a React UI scaffold at /app/ui/src/App.tsx with the required data-testid markers but no behavior. Replace the not-implemented stubs and fill in the missing logic.

The server should compile TypeScript to /app/dist/ (compiled server at /app/dist/server.js, engine at /app/dist/engine.js), initialize the database with a games table (at least id and state columns, snake_case names; state values are active, won, lost) on startup idempotently, and bind to 0.0.0.0 with PORT defaulting to 5000. All API responses, including errors, must be JSON with Content-Type application/json. POST /games returns 201; the other state-mutating endpoints (reveal, flag) are existing-resource actions and return 200, never 201.

POST /games optionally accepts a JSON body with a seed field (nonnegative integer). When seed is supplied, mine placement must be deterministic for that seed; when the body is empty or seed is omitted, mine placement may be random. Return 400 JSON when seed is provided but is not a nonnegative integer. The board is 16x16 with exactly 40 mines. First-reveal safety means if the first revealed cell is a mine the engine relocates that mine elsewhere before processing the reveal; relocation must be deterministic so a seeded board stays reproducible regardless of which cell the player reveals first. Revealing a cell with zero adjacent mines must cascade: every connected zero-adjacent cell and the bordering numbered cells become revealed in the same response. The game is won when every non-mine cell is revealed, and lost when the player reveals a mine.

The engine module at /app/dist/engine.js must export createGame (taking an optional seed argument) and revealCell. The game object it returns must include board (a 2D array of cells), gameOver, won, lost, and firstRevealDone. Each cell must include mine, adjacent, revealed, and flagged. The board returned by GET /games/:gameId/board encodes cells as -1 hidden, -2 flagged, and 0 through 8 for revealed cells with that adjacent mine count. GET /games/:gameId returns the current state (active, won, or lost) along with gameOver, won, and lost flags. POST /games/:gameId/reveal and POST /games/:gameId/flag both take a JSON body with row and col integers. They return 400 JSON for non-integer or out-of-bounds coordinates, for revealing an already-revealed or flagged cell, for flagging a revealed cell, and for any move once the game is over. They return 404 JSON when the game id is unknown.

The React UI at /app/ui/src/App.tsx must call the API at http://127.0.0.1:5000 by default, render a playable 16x16 board with hidden cells shown as ".", flagged cells as "F", and revealed cells as "0" through "8", and toggle between reveal mode and flag mode via the toggle-flag-mode button so that while flag mode is active a cell click toggles the flag instead of revealing. The data-testid attributes that the verifier looks for are new-game, toggle-flag-mode, board, and cell-{row}-{col} with zero-indexed coordinates. Build the frontend output to /app/ui/dist/.

Milestone 1: Game engine, SQLite backend, and the read-only API endpoints (health, create game, get game, get board).

Milestone 2: Add the reveal and flag endpoints with the status-code, validation, and error semantics described above.

Milestone 3: Replace the React UI stub at /app/ui/src/App.tsx with a working implementation that satisfies the rendering, flag-mode, and data-testid requirements above.

Milestone 4: Automated demo player at /app/demo.js. Create a game via the API, play moves until win or loss, and write /app/output/demo_result.json with the schema:

```json
{
  "gameId": "string",
  "outcome": "won",
  "moves": 1
}
```

outcome is either won or lost; moves is a positive integer.
