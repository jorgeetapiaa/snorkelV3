# Game engine

File: /app/engine/engine.go (or /app/internal/engine/engine.go) implementing the rules below. The chi handlers in /app/cmd/server delegate to this package.

# Game flow

- Place ships for both players, then alternate shots until one fleet is sunk.
- Each shot returns one of: hit, miss, or sink (the last meaning that shot finished off a ship).
- When the final ship of a player is sunk, the game ends and the other player is the winner.
- Duplicate shots on the same cell are rejected without advancing the turn.

# Board rules

- 10x10 grid, coordinates 0-9
- Fleet sizes: 5, 4, 3, 3, 2 (exactly these five ships)
- Ships must not overlap or touch diagonally
- Turns alternate between players
- Game ends when all of one player's ships are sunk

# Server

Entry point: /app/cmd/server/main.go (chi, github.com/go-chi/chi/v5). Compiled binary at /app/server.
Binds to 0.0.0.0, PORT env var defaulting to 5000
All responses JSON

# Persistence

SQLite at /app/data/games.db via github.com/mattn/go-sqlite3
Tables initialized on startup, idempotently
All column names snake_case (see /app/db-schema.sql)
games.state values: waiting, active, finished
On game over: winner gets wins +1, both players get total_games +1
Pin all Go module dependencies to exact versions (no latest, no wildcards) in /app/go.mod
