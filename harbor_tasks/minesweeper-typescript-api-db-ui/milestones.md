1. Create the TypeScript game engine and SQLite backend at /app/data/games.db to store, persist, and serve all game-related data. Build a runnable server entrypoint at /app/server.js.

2. Implement the full Minesweeper API: create game, reveal cell, flag cell, get game status, get board. All responses must be JSON with Content-Type application/json.

3. Edit the existing React UI at /app/ui/src/App.tsx to build the 16x16 minesweeper playing board using the API and data provided.

4. Implement an automated demo player at /app/demo.js that creates a game, plays random or simple heuristic moves via the API until win/loss, and writes /app/output/demo_result.json with gameId, outcome, and moves.
