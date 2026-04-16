# Game engine

File: /app/src/main/java/com/battleship/GameEngine.java
Static methods: createGame, placeShips, fireShot.

createGame() returns a Map with a non-empty string id

placeShips(gameId, playerId, placements)
- playerId is any string; calling placeShips assigns the player (no separate join/register step in the engine)
- placements is a List of Maps with row, col, length, orientation keys

fireShot(gameId, row, col) returns a result object with result, gameOver, winner
- result: "hit", "miss", or "sink"
- gameOver: boolean
- winner: string or null (must be null when gameOver is false)
- Duplicate shots throw an exception without advancing the turn

# Board rules

- 10x10 grid, coordinates 0-9
- Fleet sizes: 5, 4, 3, 3, 2 (exactly these five ships)
- Ships must not overlap or touch diagonally
- Turns alternate between players
- Game ends when all of one player's ships are sunk

# Server

Entry point: /app/server (shell script that runs the compiled JAR via Javalin)
Binds to 0.0.0.0, PORT env var defaulting to 5000
All responses JSON
Build via Maven — a starter pom.xml is provided

# Persistence

SQLite at /app/data/games.db via JDBC
Tables initialized on startup, idempotently
All column names snake_case (see /app/db-schema.sql)
games.state values: waiting, active, finished
On gameOver: winner gets wins +1, both players get total_games +1
Pin all npm dependencies to exact versions (no ^ or ~) in /app/package.json
