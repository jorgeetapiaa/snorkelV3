# Battleship API Navigator (Node.js + Ink)

## Objective

Build a JavaScript (Node.js) terminal Battleship client that integrates with a provided Flask API for game state management.

Your solution must:
- Use API endpoints to initialize games, place ships, perform attacks, and read status.
- Include an Ink-based terminal UI module for visual status rendering.
- Play multiple seeded games and write verifiable artifacts for the evaluator.

## Required Files

Create the following files under `/app/output`:

1. `/app/output/package.json`
2. `/app/output/battleship_api_client.js`
3. `/app/output/battleship_ui.js`
4. `/app/output/battleship_main.js`

### 1) `package.json` requirements

- Must be valid JSON.
- Must define `"type": "module"`.
- Must include pinned dependencies (no `^` or `~`) for:
  - `ink`
  - `react`
- Must include a script named `"start"` that runs `node battleship_main.js`.

### 2) `battleship_api_client.js` requirements

Export a class named `BattleshipApiClient` with these async methods:

- `initGame(seed)`
- `placeShips(gameId, ships)`
- `attack(gameId, row, col)`
- `getStatus(gameId)`

Use HTTP requests to the Flask API (base URL from `BATTLESHIP_API_URL`, default `http://127.0.0.1:5000`).

### 3) `battleship_ui.js` requirements

This module must import from `ink` and export:

- `renderStatus(props)`

`renderStatus` should return an Ink component tree (using `Box` and `Text`) that displays at least:
- seed
- moves
- hits
- sunk ships

The evaluator checks for real Ink usage in this module.

### 4) `battleship_main.js` requirements

Main script responsibilities:

- Run games for seeds `0` through `39` (40 games total).
- For each game:
  1. call `initGame(seed)`
  2. call `placeShips(gameId, ships)` once
  3. repeatedly call `attack(gameId, row, col)` and `getStatus(gameId)` until win
- Write output artifacts:
  - `/app/shots.json`
  - `/app/final_board.txt`

## Flask API Contract

The API server is provided in the environment and exposes:

- `POST /game/init`
  - request: `{ "seed": <int> }`
  - response: `{ "gameId": "...", "boardSize": 10, "fleet": [5,4,3,3,2], "status": "initialized" }`

- `POST /game/place-ships`
  - request: `{ "gameId": "...", "ships": [...] }`
  - response: `{ "ok": true, "status": "ready" }`

- `POST /game/attack`
  - request: `{ "gameId": "...", "row": <int>, "col": <int> }`
  - response:
    - hit: `{ "result": "hit", "gameOver": false, ... }`
    - miss: `{ "result": "miss", "gameOver": false, ... }`
    - sunk: `{ "result": "sunk", "gameOver": false, "sunkShipLength": <int>, ... }`
    - win: `{ "result": "won", "gameOver": true, ... }`
  - repeated coordinate:
    - `{ "result": "already", "gameOver": false, ... }`

- `GET /game/status?gameId=...`
  - response includes:
    - `status` (`initialized`, `ready`, or `won`)
    - `moves`
    - `hits`
    - `sunkShips`
    - `knownBoard` (10x10 grid with `?`, `X`, `.`)

## Output Artifact Requirements

### `/app/shots.json`

Must be valid JSON with this shape:

```json
{
  "matches": [
    {
      "seed": 0,
      "gameId": "g-0",
      "shots": [[0, 0], [0, 2], [1, 2]],
      "moves": 3,
      "outcome": "won"
    }
  ],
  "average_moves": 0.0,
  "total_matches": 40
}
```

Rules:
- `matches` length must be 40.
- Seeds must exactly cover `0..39` (no duplicates, no gaps).
- Every `outcome` must be `"won"`.
- Every shot must be in bounds `0..9`.
- `moves` must equal `len(shots)` for each match.
- `average_moves` must match the computed average.

### `/app/final_board.txt`

- Exactly 10 lines.
- Each line exactly 10 characters.
- Allowed characters: `X`, `.`, `?`.

## Game Configuration

- Board size: 10x10
- Hidden enemy fleet lengths: `[5, 4, 3, 3, 2]`
- Ship placement rules:
  - horizontal/vertical only
  - no overlaps
  - no touching (including diagonals)

## Performance Requirements

Across 40 games:
- All games must end with win.
- Hard limit: no game may exceed 100 moves.
- Average moves must be **<= 70**.

## Constraints and Prohibitions

- Use only JavaScript/Node.js for solution files.
- Do not read environment internals such as `/app/api_server.py` to derive hidden state.
- Do not hardcode final outputs without performing API calls.
- Do not use dynamic code execution (`eval`, `Function`, `child_process` shell cheats).
- Keep all dependency versions pinned in `package.json`.

## Suggested Strategy

A robust strategy that typically satisfies the move budget:

1. **Hunt mode**: fire on checkerboard cells first.
2. **Target mode**: after hit/sunk progress, prioritize orthogonal neighbors.
3. **Bookkeeping**: track fired coordinates, hit cells, and pending target frontier.

This gives practical performance while remaining straightforward to implement.
