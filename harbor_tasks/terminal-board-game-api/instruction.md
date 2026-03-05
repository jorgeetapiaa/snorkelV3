# Battleship REST API Service

We need a terminal-first Battleship-style game service in Node.js under /app. The goal is to expose a clean REST API for player registration, game lifecycle (create/join/place/shoot), and interactive state retrieval (game state, history, scores), with persistence in SQLite.

Build it in milestone order: (1) board + API skeleton, (2) rules + persistence, (3) interactive features and full behavior. Keep the implementation practical and production-like: clear contracts, JSON-only API, and pinned dependencies.

Requirements:

- Create /app/package.json with pinned npm dependencies (no ^ or ~), including express and better-sqlite3.
- Run from /app with node server.js (or npm start) and bind to process.env.PORT || 3000.
- Implement engine at /app/game-engine.js or /app/src/game-engine.js, exporting exactly createGame, placeShips, fireShot.
- Engine function contracts must be: createGame() with no arguments, placeShips(gameId, playerId, ships), and fireShot(gameId, row, col).
- createGame() must return a game identifier (string id or object containing id/gameId), and placeShips must accept string player IDs (including values like "p1" and "p2").
- The engine module must work standalone in-memory: it must not require prior API /register or /join calls, DB rows, or pre-registration checks before placeShips/fireShot.
- For standalone engine usage, the first two distinct player IDs that place ships in a game should be treated as the two sides for turn/order logic.
- Enforce a 10x10 board and exact fleet lengths 5,4,3,3,2.
- In placement validation, reject overlap, edge overflow, and touching ships (including diagonals).
- fireShot(gameId, row, col) must return { result, gameOver, winner } where result is one of hit|miss|sink.
- Enforce turn order and reject shots before both players have placed ships.
- Repeated shots at the same cell must be rejected (invalid game state): engine should throw and API should return 400.
- Persist to SQLite at /app/data/games.db; create /app/data if needed.
- Use snake_case columns and create tables: players(id,name), games(id,player1_id,player2_id,state), shots(game_id,row,col,result), scores(player_id,wins,total_games).
- On game end, update scores immediately: winner wins += 1, both players total_games += 1.
- GET /health returns 200 with JSON indicating ok.
- POST /register accepts {name} and returns 201 with {playerId,name}.
- POST /games accepts {playerId} and returns 201 with {gameId,playerId,status:"waiting"}; creator is player 1.
- POST /games/:gameId/join accepts {playerId} and returns 200 with {gameId,status:"active"}; return 404 for missing game and 400 or 404 if full.
- POST /games/:gameId/place accepts {playerId,ships}; each ship orientation must be horizontal or vertical (reject values like "diag" with 400), and return 400 for any invalid placement.
- POST /games/:gameId/shots accepts {playerId,row,col}; return 200 with {result,gameOver,winner}, 400 for wrong turn/bad state, 404 for missing game or player not in game.
- GET /games/:gameId returns 200 with at least {gameId,status,player1Id,player2Id}; return 404 if not found.
- GET /scores returns 200 with {scores:[{playerId,name,wins,totalGames},...]}.
- GET /games/:gameId/history returns 200 with shot history entries containing at least shooterId,row,col,result; return 404 if game not found.
