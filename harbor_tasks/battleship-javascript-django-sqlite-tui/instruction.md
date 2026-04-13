Build a terminal Battleship game under /app — Python backend with a game engine, SQLite persistence, and a Django HTTP API, plus a Node.js CLI client and a blessed-based TUI. Three milestones.

Milestone 1 covers the game engine, database, and API server. Write an importable Python game engine, persist game state to SQLite at /app/data/games.db using Python sqlite3, and expose a Django HTTP API with entry point /app/server.py. The full endpoint contract is in /app/api-reference.md. Milestone 2 adds a Node CLI at /app/game-cli.js with commands for player registration, game creation, ship placement, firing, status checks, and an automated run-demo mode that plays a complete two-player game. Milestone 3 completes the starter TUI at /app/game-tui.js to display a 10x10 grid with visual hit/miss/sink feedback and a --demo flag.

Pin all Python dependencies to exact versions in requirements.txt (no ^ or ~). Pin npm dependencies to exact versions as well.
