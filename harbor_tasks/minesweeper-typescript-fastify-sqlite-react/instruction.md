Build a Minesweeper game with a TypeScript Fastify API, SQLite persistence, a React UI, and an automated demo player. The runtime entrypoints are /app/server.js, /app/ui/dist/index.html, and /app/demo.js. Game data persists to /app/data/games.db.

The engine module contract is in /app/engine_contract.md. The API endpoints are defined in /app/api_contract.md. The UI contract (data-testid attributes, rendering markers, flag mode) is in /app/ui_contract.md.

The server should use Fastify, compile TypeScript to /app/dist/ (compiled server at /app/dist/server.js, engine at /app/dist/engine.js), initialize the database with a games table (at least id and state columns, snake_case names, state values: active, won, lost) on startup idempotently, and bind to 0.0.0.0 with PORT defaulting to 5000. All API responses, including errors, must be JSON. POST /games returns 201.

Milestone 1: Game engine, SQLite backend, and the read-only API endpoints (health, create game, get game, get board). Use a 16x16 board with 40 mines, first-reveal safety, cascade reveal on zero-adjacent cells, and standard win/loss rules.

Milestone 2: Add the reveal and flag endpoints as described in /app/api_contract.md. Both return 400 for invalid input, wrong cell state, or moves after game over, and 404 for missing games.

Milestone 3: Complete the React UI following /app/ui_contract.md. The starter code is at /app/ui/src/App.tsx. Use API_BASE_URL when set, otherwise default to http://127.0.0.1:5000.

Milestone 4: Automated demo player at /app/demo.js. Create a game via API, play moves until win or loss, and write /app/output/demo_result.json with gameId (string), outcome (won or lost), and moves (positive integer).
