# Game engine (C++)

Files: /app/src/engine.hpp and /app/src/engine.cpp

Implement the rules below and link this engine into the Crow HTTP server so every endpoint in /app/api-reference.md is backed by the same logic and persisted state in /app/data/games.db.

# Board and fleet

- 10x10 grid, row and col in 0..9 inclusive; row or col 10 must be rejected for shots (and invalid for ship cells).
- Standard fleet: exactly five ships with lengths 5, 4, 3, 3, and 2. Reject any placement whose multiset of lengths is not exactly those five values. The order of ships in the request array must not matter when the placements are otherwise valid.
- Ships must not overlap. Ships must not touch diagonally (orthogonal adjacency is allowed).
- Turns alternate between the two players in the game. Shots before both players have placed must return HTTP 400 without changing state.

# Shots and game end

- Shot results exposed through the API use result values hit, miss, or sink as applicable.
- Duplicate shots at the same (row, col) for the same game must return HTTP 400 and must not advance the turn.
- JSON responses for shots must always include gameOver and winner keys; winner must be null when gameOver is false.
- Game ends when one side has no ships remaining.

# Server build

- Crow HTTP application compiled to the binary /app/server using /app/Makefile (starter layout includes /app/src/server.cpp to extend).
- Bind to 0.0.0.0, honor PORT with default 5000 when unset.
- All HTTP responses JSON with Content-Type application/json.

# Persistence

- SQLite at /app/data/games.db using the libsqlite3 C API (references to sqlite3 in /app/src or Makefile satisfy the harness).
- Create /app/data when needed. Initialize all tables on server startup idempotently.
- Column names snake_case as in /app/db-schema.sql. games.state values are exactly waiting, active, or finished.
- When a game finishes, update scores immediately: winner wins plus one, both players total_games plus one.

# Node clients

- Pin every npm dependency in /app/package.json to an exact version (no ^ or ~) for the CLI and TUI under /app.
