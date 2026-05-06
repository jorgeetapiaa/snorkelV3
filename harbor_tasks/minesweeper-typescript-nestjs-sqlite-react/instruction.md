Build a NestJS Minesweeper game — HTTP API, SQLite persistence, React UI, and automated demo player — with runtime entrypoints at /app/server.js, /app/ui/dist/index.html, and /app/demo.js, and games persisted to /app/data/games.db. The starter under /app scaffolds the surface: a NestJS server, a not-implemented GamesController whose decorators and DTOs in /app/src/games.controller.ts lock the routes, the engine and DTO data shapes in /app/src/types.ts, and a React UI in /app/ui/src/App.tsx that already exposes the data-testid markers (new-game, toggle-flag-mode, board, cell-{row}-{col} with zero-indexed coordinates) but renders nothing. Replace the not-implemented stubs across the milestones below.

The server compiles TypeScript to /app/dist/ (compiled server at /app/dist/server.js, engine at /app/dist/engine.js), idempotently initializes a games table with at least id and state columns in snake_case (state values: active, won, lost), binds to 0.0.0.0 with PORT defaulting to 5000, and returns JSON for every response including errors. POST /games returns 201; reveal and flag are existing-resource actions and return 200, never 201; bad input returns 400 JSON and unknown game ids return 404 JSON. The visible board encodes -1 for hidden cells, -2 for flagged, and 0 through 8 for revealed cells.

Boards are 16x16 with exactly 40 mines. POST /games optionally accepts a seed parameter (the createGame engine function takes a corresponding optional seed argument; see /app/src/games.controller.ts and /app/src/types.ts for the surface). The first reveal is always safe: if it lands on a mine the engine relocates that mine elsewhere before processing the reveal. Revealing a zero-adjacent cell cascades through every connected zero-adjacent cell and its bordering numbered cells in the same response. The game is won when all non-mine cells are revealed and lost the moment a mine is revealed.

The compiled engine module at /app/dist/engine.js must export both createGame and revealCell as named ESM exports so direct engine consumers (not just the HTTP API) can import them as a pair. createGame returns a Game whose board is a 16x16 grid of cells where every cell exposes mine, adjacent, revealed, and flagged, and the Game itself exposes firstRevealDone, gameOver, won, and lost so external callers can introspect state without going through the API. revealCell takes the Game, a row, and a column and mutates the Game in place to apply first-reveal safety, cascade expansion, and win/loss bookkeeping.

Milestone 1: Implement the engine module at /app/dist/engine.js, the SQLite backend, and the read-only endpoints (health, create game, get game, get board).

Milestone 2: Implement the reveal and flag endpoints, honoring the 200/400/404 JSON contracts for valid moves, invalid input, wrong-cell-state moves, post-game-over moves, and unknown game ids. The flag action toggles hidden cells: the first call marks a hidden cell as flagged, and a second call on that flagged cell returns it to hidden.

Milestone 3: Replace the React UI stub with a working implementation that renders the 16x16 board (hidden as ".", flagged as "F", revealed as "0" through "8"), reveals or flags on cell click depending on flag mode, calls the API at http://127.0.0.1:5000 by default, and builds to /app/ui/dist/.

Milestone 4: Implement an automated demo player at /app/demo.js that uses API_BASE_URL when set, otherwise http://127.0.0.1:5000, creates a game via the API, plays moves until win or loss, and writes /app/output/demo_result.json with this schema:

```json
{
  "gameId": "string",
  "outcome": "won",
  "moves": 1
}
```

outcome is either won or lost; moves is a positive integer.
