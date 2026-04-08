# Battleship with Java API and Web UI

Build a Battleship game backed by a Java HTTP API and SQLite. Implement in three milestones: (1) game engine + DB + API, (2) Java CLI, (3) vanilla JS web UI. Everything must live under /app.

Create the required executables at these exact paths: /app/server and /app/game-cli. The game engine source must exist at /app/src/main/java/com/battleship/Engine.java and the SQLite access layer at /app/src/main/java/com/battleship/Db.java. Persist game data to /app/data/games.db. CLI outputs must be written to /app/output/session.json and /app/output/game_summary.json. The web UI entry point must be at /app/ui/index.html.

Milestone 1: Game engine, SQLite, and API. Use a 10x10 board and standard fleet lengths in this exact placement order: 5, 4, 3, 3, 2. Reject invalid placements (overlap, touching including diagonal, out of bounds, wrong fleet lengths, wrong fleet order). Reject shots before both players place ships. Reject shots with row/col outside 0..9. Reject duplicate shots at the same cell and do not advance turn state on duplicate-shot rejection. Enforce turn order. When the final ship is sunk, end the game and set winner.

Milestone 1 database requirements: create /app/data if needed, initialize /app/data/games.db and all required tables on server startup before handling any API request, and make startup initialization idempotent. Use snake_case column names. Required tables and columns are: players(id, name), games(id, player1_id, player2_id, state), shots(game_id, shooter_id, row, col, result), scores(player_id, wins, total_games). Game state values must be exactly waiting, active, finished. When a game finishes, immediately update scores so winner wins increments by 1 and both players total_games increment by 1.

Milestone 1 API requirements: bind to 0.0.0.0 and use PORT (default 5000). All API responses, including errors, must be JSON and include Content-Type application/json. Implement GET /health returning 200. Implement POST /register returning 201. Implement POST /games returning 201. Implement POST /games/:gameId/join returning 200 on success, 404 for missing game, and 400 or 404 for joining a full game. Implement POST /games/:gameId/place returning 200 on success and 400 for invalid placement/state. Implement POST /games/:gameId/shots returning 200 with result/gameOver/winner; return 400 for invalid input, wrong turn, duplicate shot, or invalid game state; return 404 for missing game. Implement GET /games/:gameId returning 200 with gameId/status/player1Id/player2Id and 404 if missing. Implement GET /games/:gameId/history returning 200 with history and 404 if missing. Implement GET /scores returning 200 with scores.

JSON request/response schema examples:

```json
{
  "register_request": {
    "name": "<string>"
  },
  "register_response": {
    "playerId": "<string>",
    "name": "<string>"
  }
}
```

```json
{
  "create_game_request": {
    "playerId": "<string>"
  },
  "create_game_response": {
    "gameId": "<string>",
    "playerId": "<string>",
    "status": "waiting"
  }
}
```

```json
{
  "place_request": {
    "playerId": "<string>",
    "ships": [
      {
        "row": 0,
        "col": 0,
        "length": 5,
        "orientation": "horizontal"
      }
    ]
  },
  "shot_request": {
    "playerId": "<string>",
    "row": 0,
    "col": 0
  },
  "shot_response": {
    "result": "hit|miss|sink",
    "gameOver": false,
    "winner": null
  }
}
```

```json
{
  "get_game_response": {
    "gameId": "<string>",
    "status": "waiting|active|finished",
    "player1Id": "<string|null>",
    "player2Id": "<string|null>"
  },
  "history_response": {
    "history": [
      {
        "shooterId": "<string>",
        "row": 0,
        "col": 0,
        "result": "hit|miss|sink"
      }
    ]
  },
  "scores_response": {
    "scores": [
      {
        "playerId": "<string>",
        "wins": 0,
        "totalGames": 0
      }
    ]
  }
}
```

Milestone 2: Java CLI. CLI must use API_BASE_URL when set, otherwise default to http://127.0.0.1:5000. Support these exact commands and flags: register --name <name>, create-game --playerId <id>, join-game --gameId <id> --playerId <id>, place --gameId <id> --playerId <id> --ships '<json-array>', fire --gameId <id> --playerId <id> --row <r> --col <c>, status --gameId <id>, run-demo --name <name>. register must create /app/output/session.json containing playerId. create-game must write/update session.json to include gameId. fire must print JSON to stdout with result, gameOver, winner. status must print JSON to stdout with gameId and status. run-demo must execute an automated two-player game and write /app/output/game_summary.json containing gameId, winner, and shots where shots is a list. Ensure /app/output exists before writing output files.

Milestone 3: Vanilla JS Web UI. Create /app/ui/index.html as a single-file web page that uses the API to play Battleship. The UI must use API_BASE_URL when set via a script variable or default to http://127.0.0.1:5000. Render a 10x10 board grid with visual feedback for hits, misses, and sinks. Required data-testid attributes: "new-game" on the new game button, "board" on the board container, and "cell-{row}-{col}" on each cell (e.g. cell-0-0 through cell-9-9). Hidden cells must render as ".", flagged hits as "X", and misses as "O".

Build the server and CLI using a Makefile at /app/Makefile that produces /app/server and /app/game-cli (for example by invoking Maven and installing the launcher scripts).
