# Battleship Multiplayer API — Terminal-Based Game Server

## Overview

Build a **terminal-based Battleship multiplayer game server** in **Node.js**. The server manages player sessions, tracks scores, and exposes a REST API for registration, joining games, and game actions. Use **Express** for the API and **SQLite** for persistence. All server code and data must live under `/app`. The server listens on the port given by the `PORT` environment variable (default **3000**); tests will start the server and call the API at `http://localhost:PORT`.

---

## Conventions

- **Working directory:** `/app`
- **Server entry:** Start the server with `node server.js` or `npm start` from `/app`. The server must listen on `process.env.PORT || 3000`.
- **Database path:** `/app/data/games.db` (SQLite file; create the `data` directory if needed).
- **Dependencies:** Pin all npm package versions. Use **better-sqlite3** (e.g. `better-sqlite3@11.6.0`) for SQLite and **express** (e.g. `express@4.21.0`) for the HTTP server.

---

## Battleship Rules (Game Engine)

- **Grid:** 10×10 board (rows and columns 0–9).
- **Fleet:** Five ships with lengths **5, 4, 3, 3, 2**. Each ship occupies one cell in width and is placed either horizontally or vertically. Ships cannot overlap and cannot be adjacent (including diagonally).
- **Turn-based:** Two players take turns firing at the opponent’s board. Each shot is one coordinate `(row, col)`.
- **Shot result:** For each shot the engine returns **hit**, **miss**, or **sink** (all cells of a ship hit). When all ships of a player are sunk, the game ends and the other player wins.
- **Placement:** Before the game starts, each player’s ships must be placed according to the rules above. Your engine must validate placement (no overlap, no adjacency).

---

## Milestone 1 — Set Up Basic Game Engine

Implement the **core Battleship logic** in Node.js. No database or HTTP server is required for this milestone; in-memory state is enough.

### Requirements

- Implement a 10×10 board, standard fleet (5, 4, 3, 3, 2), ship placement validation (no overlap, no adjacency), and turn-based firing with hit/miss/sink results.
- Expose the game engine as a **runnable Node module** that can create a game, place ships for both players, and process shots.

### Deliverables

- **Game engine module** at `/app/game-engine.js` (or `/app/src/game-engine.js`). It must export at least:
  - A way to **create a new game** (e.g. `createGame()`).
  - A way to **place ships** for a player (e.g. `placeShips(gameId, playerId, placements)` where each placement is `{ row, col, length, orientation: 'horizontal'|'vertical' }`).
  - A way to **fire a shot** (e.g. `fireShot(gameId, row, col)` returning `{ result: 'hit'|'miss'|'sink', gameOver?: boolean, winner?: string }` or equivalent).
- You may use a single file or split into multiple files under `/app` or `/app/src`; the tests will require that the engine can be loaded via `require()` (CommonJS) or `import` (ESM) and that the above operations are available.

### Out of scope for Milestone 1

- No SQLite, no Express, no HTTP endpoints. The next milestones will add persistence and the API on top of this engine.

---

## Milestone 2 — Implement Database Interaction

Add **SQLite persistence** for players, games, and scores. The game engine from Milestone 1 must be used; the persistence layer should read/write game state and scores to the database.

### Requirements

- Use **better-sqlite3** (version pinned, e.g. `11.6.0`) to create and query the database at `/app/data/games.db`.
- Store players, games, game state (or enough to reconstruct it), and scores. The schema below is required so that tests can assert on table and column existence.

### Database schema

Create the following tables (exact names and column types). You may add extra columns if needed; the tests will check for the presence of these.

| Table       | Columns (required)                                                                 |
|------------|-------------------------------------------------------------------------------------|
| `players`  | `id` (TEXT or INTEGER PRIMARY KEY), `name` (TEXT), `created_at` (TEXT or INTEGER) |
| `games`    | `id` (TEXT or INTEGER PRIMARY KEY), `player1_id`, `player2_id`, `state` (TEXT, e.g. JSON or 'active'/'finished'), `created_at` |
| `shots`    | `game_id`, `row` (INTEGER), `col` (INTEGER), `result` (TEXT: 'hit'|'miss'|'sink'), plus optional `id`/`created_at` |
| `scores`   | `player_id`, `wins` (INTEGER), `total_games` (INTEGER). Optionally `id` or PRIMARY KEY on `player_id`. |

Ensure the `data` directory exists and that the database file is created when the application first uses it.

### Deliverables

- Database file at `/app/data/games.db` with the tables above.
- Application code that uses the Milestone 1 game engine and reads/writes games and scores via SQLite. No REST API is required yet; that is Milestone 3.

---

## Milestone 3 — Integrate Game API Features

Expose a **REST API** with Express so that clients can register players, create/join games, submit shots, and read game state and scores. The API must use the Milestone 1 game engine and the Milestone 2 database.

### Requirements

- Server start: `node server.js` or `npm start` from `/app`, listening on `process.env.PORT || 3000`.
- All responses must be JSON. Use the exact routes and response shapes below so that tests are deterministic.

### API contract

Base URL: `http://localhost:<PORT>` (e.g. `http://localhost:3000`).

#### 1. Register a player

- **POST** `/register`
- Request body: `{ "name": "<string>" }`
- Response **201**: `{ "playerId": "<string>", "name": "<string>" }`
- The `playerId` must be a unique identifier (e.g. UUID) stored in the `players` table.

#### 2. Create a game

- **POST** `/games`
- Request body: `{ "playerId": "<string>" }`
- Response **201**: `{ "gameId": "<string>", "playerId": "<string>", "status": "waiting" }`
- Creates a new game; the creator is player 1. Status `waiting` until a second player joins.

#### 3. Join a game

- **POST** `/games/:gameId/join`
- Request body: `{ "playerId": "<string>" }`
- Response **200**: `{ "gameId": "<string>", "status": "active", "message": "Joined successfully" }` (or equivalent with `status: "active"`)
- Response **404**: if `gameId` does not exist or game is full/finished.

#### 4. Place ships (for a game)

- **POST** `/games/:gameId/place`
- Request body: `{ "playerId": "<string>", "ships": [ { "row": 0-9, "col": 0-9, "length": 2|3|4|5, "orientation": "horizontal"|"vertical" } ] }`
- Response **200**: `{ "ok": true }` or similar.
- Response **400**: invalid placement (overlap, adjacency, wrong lengths). Both players must place before the game accepts shots.

#### 5. Fire a shot

- **POST** `/games/:gameId/shots`
- Request body: `{ "playerId": "<string>", "row": 0-9, "col": 0-9 }`
- Response **200**: `{ "result": "hit"|"miss"|"sink", "gameOver": boolean, "winner": "<playerId>"|null }`
- Response **400**: not player’s turn, game not started, or invalid coordinates. Response **404**: invalid game or player.

#### 6. Get game state

- **GET** `/games/:gameId`
- Response **200**: `{ "gameId": "<string>", "status": "active"|"finished"|"waiting", "player1Id": "<string>", "player2Id": "<string>"|null, ... }` (enough for clients to know state and current turn).
- Response **404**: game not found.

#### 7. Get scores

- **GET** `/scores`
- Response **200**: `{ "scores": [ { "playerId": "<string>", "name": "<string>", "wins": <number>, "totalGames": <number> } ] }`
- Data must come from the `scores` table (and optionally `players`). Update scores when a game finishes (winner’s wins and both players’ total_games).

### Optional: health check

- **GET** `/health` → **200** `{ "status": "ok" }` (helps tests wait until the server is listening).

### Deliverables

- Express server in `/app/server.js` (or entry point set in `package.json` `main`/`scripts.start`).
- All routes implemented and using the game engine and database. Tests will start the server, then call these endpoints to verify behavior.

---

## Summary

| Milestone | Focus              | Deliverables                                              |
|-----------|--------------------|------------------------------------------------------------|
| 1         | Game engine        | `/app/game-engine.js` (or `/app/src/game-engine.js`), createGame, placeShips, fireShot |
| 2         | Database           | `/app/data/games.db`, tables `players`, `games`, `shots`, `scores`; code using engine + DB |
| 3         | API                | Express server, `POST /register`, `POST /games`, `POST /games/:id/join`, `POST /games/:id/place`, `POST /games/:id/shots`, `GET /games/:id`, `GET /scores` |

Implement the milestones in order; each builds on the previous one.
