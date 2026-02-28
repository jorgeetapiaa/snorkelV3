# Terminal-Based Game Simulator (Python + JavaScript)

Build a small terminal game simulator made of:

- a Flask API backend in Python
- a JavaScript CLI client that calls that API

## Required files

Create these files:

- /app/server.py
- /app/game-cli.js

The verifier will execute your CLI with Node and your API with Python.

## Runtime behavior

- The API server must listen on 0.0.0.0 and use:
  - PORT environment variable when set
  - otherwise default to 5000
- The CLI must use:
  - API_BASE_URL environment variable when set
  - otherwise default to http://127.0.0.1:5000
- All API responses (success and error) must be JSON.
- Ensure /app/output exists when writing output files.

## Game model

Use an in-memory game state. Persistence to disk is not required.

Game world:

- Grid size: 3x3 with coordinates from (0,0) to (2,2)
- Coordinate system and movement axes are fixed:
  - x increases to the east, decreases to the west
  - y increases to the south, decreases to the north
  - moving north from y=0 is out of bounds
  - moving west from x=0 is out of bounds
  - moving south from y=2 is out of bounds
  - moving east from x=2 is out of bounds
- Player starts at (0,0) with:
  - hp = 10
  - empty inventory
- One monster starts at (1,1) with hp = 4
- One herb item exists at (2,0)
- Quest objective: complete "forest_trial"

Quest completion rules:

- Quest is completed only when all are true:
  1. monster hp is 0
  2. player inventory contains "herb"
  3. player position is (2,2)

## Required API endpoints

### GET /health

- Return 200 with a JSON body indicating API is healthy (for example { "status": "ok" }).

### POST /players

Request JSON:

```json
{ "name": "Ranger" }
```

Response:

- 201 with JSON containing at least:
  - playerId
  - name

### POST /sessions

Request JSON:

```json
{ "playerId": "<playerId>" }
```

Response:

- 201 with JSON containing at least:
  - sessionId
  - playerId

### GET /sessions/<sessionId>/state

Response 200 JSON must include at least:

- sessionId
- player object with:
  - id
  - position as { "x": <int>, "y": <int> }
  - hp
  - inventory (array of strings)
- world object with:
  - monster object containing x, y, hp
- quest object with:
  - id (must be "forest_trial")
  - status ("active" or "completed")

Return 404 JSON if session does not exist.

### POST /sessions/<sessionId>/actions

Request JSON:

```json
{
  "action": "move|gather|attack|complete-quest",
  "direction": "north|south|east|west" // only required for move
}
```

Action behavior:

- move: move one tile in the given direction; reject moves outside grid with 400.
- gather: if player is at herb tile (2,0), add "herb" once to inventory.
- attack: only works when player is at monster tile (1,1) and monster hp > 0; each attack reduces monster hp by 2, min 0.
  - if player is not on monster tile, return 400 JSON
  - if monster hp is already 0, return 400 JSON (not a no-op 200)
- complete-quest: evaluate quest completion rules and set status to "completed" only when satisfied; otherwise return 400.

Response on success:

- 200 JSON including at least:
  - ok (boolean)
  - questStatus
  - player (current snapshot)
  - monsterHp

Error handling:

- 400 JSON for invalid action payload or invalid transitions
- 404 JSON for unknown session

### GET /debug/stats

Return 200 JSON with request counters so verifier can validate real API usage.
Include at least:

- totalRequests (integer)
- actionRequests (integer)
- playerCount (integer)

## Required CLI behavior (/app/game-cli.js)

Implement the following commands:

### init

Usage:

```bash
node /app/game-cli.js init --name "Ranger"
```

Behavior:

1. Calls POST /players
2. Calls POST /sessions
3. Writes /app/output/session.json with:
   - playerId
   - sessionId
4. Prints a JSON object to stdout that includes those ids.

### action

Usage examples:

```bash
node /app/game-cli.js action --session "<id>" --type move --direction east
node /app/game-cli.js action --session "<id>" --type attack
```

Behavior:

- Calls POST /sessions/<sessionId>/actions
- Prints the JSON response from the API
- Exits non-zero on HTTP error

### state

Usage:

```bash
node /app/game-cli.js state --session "<id>"
```

Behavior:

- Calls GET /sessions/<sessionId>/state
- Prints the JSON response from the API

### run-demo

Usage:

```bash
node /app/game-cli.js run-demo --name "Ranger"
```

Behavior:

1. Performs an end-to-end successful quest run by calling API actions.
2. Writes /app/output/run_summary.json containing:
   - sessionId
   - questStatus (must be "completed")
   - steps (integer > 0)

The demo must complete the quest by actually using API calls (not hardcoding output).
