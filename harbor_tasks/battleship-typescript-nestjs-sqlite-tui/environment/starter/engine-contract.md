# Game engine

File: /app/game_engine.ts (or /app/src/game_engine.ts)
Importable via require(). Exports: create_game, place_ships, fire_shot.

create_game() returns { id: string }

place_ships(game_id, player_id, placements)
- player_id is any string; calling place_ships assigns the player (no separate join/register step in the engine)
- placements is an array of { row, col, length, orientation } objects

fire_shot(game_id, row, col) returns { result, game_over, winner }
- result: "hit", "miss", or "sink"
- game_over: boolean
- winner: string or null (must be null when game_over is false)
- Duplicate shots raise an error without advancing the turn

# Board rules

- 10x10 grid, coordinates 0-9
- Fleet sizes: 5, 4, 3, 3, 2 (exactly these five ships)
- Ships must not overlap or touch diagonally
- Turns alternate between players
- Game ends when all of one player's ships are sunk

# Server

Entry point: /app/server.ts (NestJS, using TypeScript decorators)
Binds to 0.0.0.0, PORT env var defaulting to 5000
All responses JSON
A tsconfig.json is already provided in the starter

# Persistence

SQLite at /app/data/games.db via better-sqlite3
Tables initialized on startup, idempotently
All column names snake_case (see /app/db-schema.sql)
games.state values: waiting, active, finished
On game_over: winner gets wins +1, both players get total_games +1
Pin all npm dependencies to exact versions (no ^ or ~) in /app/package.json
