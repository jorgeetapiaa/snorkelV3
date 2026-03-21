1. Create the Go game engine and SQLite backend at /app/data/games.db to store, persist, and serve all game-related data. Build the server binary at /app/server.

2. Implement the full Minesweeper API: create game, reveal cell, flag cell, get game status, get board. All responses JSON with Content-Type application/json.

3. Edit the existing UI at /app/cmd/tui/main.go to build the 16×16 minesweeper playing board using the API and data provided. TUI must support --demo mode.

4. Implement an automated demo player that creates a game, plays random or simple heuristic moves via the API until win/loss, and writes /app/output/demo_result.json with gameId, outcome, and moves.
