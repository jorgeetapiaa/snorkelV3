Build a terminal-based Battleship board game server in Node.js. Players interact with the game through a REST API. Implement the task in milestone order: (1) game engine and board mechanics, (2) SQLite persistence, (3) full interactive API integration.

Requirements

- Use Node.js with Express for the API and better-sqlite3 for persistence.
- The server runs from `/app` via `node server.js` (or `npm start`) and listens on `process.env.PORT || 3000`.
- All API responses (success and errors) must be JSON.

Milestone 1: Design Game Board and Core Engine

- Create a game engine module at `/app/game-engine.js` or `/app/src/game-engine.js`.
- The engine must export `createGame`, `placeShips`, and `fireShot` as functions.
- Use a 10x10 board.
- Fleet is exactly one ship each of lengths: 5, 4, 3, 3, 2.
- `createGame()` creates a game and returns a game id.
- `placeShips(gameId, playerId, placements)` places ships for that player.
  - A placement entry contains: `row`, `col`, `length`, `orientation` (`horizontal` or `vertical`).
  - Reject invalid placements: out of bounds, overlap, touching another ship (including diagonal), wrong fleet composition.
- `fireShot(gameId, row, col)` processes a shot for the current turn and returns:
  - `result`: one of `hit`, `miss`, `sink`
  - `gameOver`: boolean
  - `winner`: string or `null`
- Enforce alternating turn order between the two players.
- The game ends when one player has no remaining ship cells.
- When `gameOver` is false, `winner` must be `null`.

Milestone 2: Implement Database Interaction

- Use SQLite at `/app/data/games.db` with better-sqlite3.
- Create `/app/data` if it does not exist.
- Initialize schema on startup in an idempotent way (safe to run every startup).
- Database tables and required columns (snake_case):
  - `players`: `id` (TEXT PRIMARY KEY), `name` (TEXT)
  - `games`: `id` (TEXT PRIMARY KEY), `player1_id` (TEXT), `player2_id` (TEXT), `status` (TEXT)
  - `shots`: `game_id` (TEXT), `row` (INTEGER), `col` (INTEGER), `result` (TEXT optional), `player_id` (TEXT optional)
  - `scores`: `player_id` (TEXT PRIMARY KEY), `wins` (INTEGER), `total_games` (INTEGER)
- Use status values exactly: `waiting`, `active`, `finished`.
- Pin dependency versions in `package.json` (no `^` or `~`).

Milestone 3: Add Interactive User Features (REST API)

- `GET /health`
  - Returns 200 with JSON indicating the server is ready (for example `{ "status": "ok" }`).

- `POST /register`
  - Request body: `{ "name": "Player Name" }`
  - Returns 201 with `{ "playerId": "...", "name": "Player Name" }`
  - Persist player in `players`.

- `POST /games`
  - Request body: `{ "playerId": "..." }`
  - Returns 201 with `{ "gameId": "...", "playerId": "...", "status": "waiting" }`
  - Creator is player 1.
  - Persist game row.

- `POST /games/:gameId/join`
  - Request body: `{ "playerId": "..." }`
  - Returns 200 with `{ "gameId": "...", "status": "active" }` when joined.
  - Return 404 if game does not exist.
  - Return 400 or 404 if game is already full.

- `POST /games/:gameId/place`
  - Request body: `{ "playerId": "...", "ships": [ ...placements... ] }`
  - Returns 200 on success.
  - Returns 400 for invalid placement.
  - Returns 404 if game or player is invalid for that game.

- `POST /games/:gameId/shots`
  - Request body: `{ "playerId": "...", "row": 0, "col": 0 }`
  - Returns 200 with `{ "result": "hit|miss|sink", "gameOver": boolean, "winner": string|null }` on successful shots.
  - Always include `gameOver` and `winner`; `winner` must be `null` when `gameOver` is false.
  - Returns 400 for bad state (for example wrong turn, ships not placed, invalid coordinates).
  - Returns 404 for invalid game or player.
  - Persist shot history in `shots`.

- `GET /games/:gameId`
  - Returns 200 with at least:
    - `gameId`
    - `status`
    - `player1Id`
    - `player2Id`
  - Return 404 if game is missing.

- `GET /scores`
  - Returns 200 with:
    - `{ "scores": [ { "playerId": "...", "name": "...", "wins": 0, "totalGames": 0 } ] }`
  - Backed by `scores` table.

- Score update rule:
  - When a shot ends the game (`gameOver: true`), immediately:
    - increment winner `wins` by 1
    - increment both players `total_games` by 1
  - `/scores` should reflect these updates.
