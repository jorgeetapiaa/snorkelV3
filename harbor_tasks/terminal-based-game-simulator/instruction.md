# Terminal-Based Game Simulator (Python + JavaScript)

Build a terminal game simulator with:

- a Python Flask API (/app/server.py)
- a JavaScript CLI client (/app/game-cli.js)

## General requirements

- API runs on 0.0.0.0 and uses PORT (default 5000).
- CLI uses API_BASE_URL (default http://127.0.0.1:5000).
- All API responses, including errors, must be JSON.
- Create /app/output when writing task outputs.

## Game and quest requirements

Implement a small deterministic grid-world quest.

- Grid coordinates range from (0,0) to (2,2).
- Player starts at (0,0) with hp = 10 and empty inventory.
- There is one monster at (1,1) with hp = 4.
- There is one herb at (2,0).
- Quest id is forest_trial.
- Quest is complete only when:
  1. monster hp is 0
  2. inventory contains "herb"
  3. player position is (2,2)

Movement uses north|south|east|west and must reject out-of-bounds moves.
Coordinate system: (0,0) is the top-left corner. East increases x by 1, west decreases x by 1. North decreases y by 1, south increases y by 1.

## API contract

Implement these endpoints:

- GET /health
- POST /players
- POST /sessions
- GET /sessions/<sessionId>/state
- POST /sessions/<sessionId>/actions
- GET /debug/stats

Expected behavior:

- GET /health returns 200 JSON indicating healthy status (must include "ok" in the response, e.g. { "status": "ok" }).
- POST /players creates player and returns 201 with playerId and name.
  - Request body must include non-empty string field name.
  - Missing/empty name must return 400 with a JSON error body.
- POST /sessions creates session from playerId and returns 201 with sessionId and playerId.
- GET /sessions/<sessionId>/state returns current session state and quest status; unknown session returns 404.
- POST /sessions/<sessionId>/actions supports:
  - move (with direction)
  - gather
  - attack
  - complete-quest
- Action endpoint request body must use:
  - action (string): one of move|gather|attack|complete-quest
  - direction (string): required only when action is move
- Note: the CLI flag --type is only for CLI UX; the CLI must map --type to API field action.
- Each attack deals 2 damage to the monster when the player is on the monster's tile.
- Attack when the player is not on the monster's tile must return 400 with a JSON error.
- Attack when the monster is already defeated (hp = 0) must return 400 with a JSON error.
- gather is idempotent for herb collection (collecting twice must not duplicate "herb" in inventory).
- Calling complete-quest before all quest completion conditions are met must return 400 with a JSON error.
- Invalid payloads/state transitions return 400; unknown session returns 404.

### Required API response schemas

GET /sessions/<sessionId>/state (200) must include at least:

- sessionId
- player object:
  - id
  - position object with x and y
  - hp
  - inventory (array of strings)
- world object:
  - monster object with x, y, hp
- quest object:
  - id (must be forest_trial)
  - status (active or completed)

POST /sessions/<sessionId>/actions success (200) must include at least:

- ok (boolean)
- questStatus
- player (current snapshot object)
- monsterHp

Error responses (400 and 404) must be JSON and include an error field.

GET /debug/stats (200) must return JSON containing at least:

- playerCount (integer)

## CLI contract

Implement commands:

- init --name <name>
- action --session <id> --type <action> [--direction <dir>]
- state --session <id>
- run-demo --name <name>

Expected behavior:

- init creates player + session through API, writes /app/output/session.json, and prints JSON containing ids.
- action calls action endpoint, prints JSON response, and exits non-zero on HTTP error.
- state fetches and prints current state JSON.
- CLI JSON printed to stdout may be compact or pretty-printed, but it must be valid JSON.
- run-demo executes a valid end-to-end quest run through API calls and writes /app/output/run_summary.json.

## Output files and success criteria

Required output artifacts:

- /app/output/session.json with playerId and sessionId
- /app/output/run_summary.json with:
  - sessionId
  - questStatus (must be "completed")
  - steps (integer > 0)

Your implementation is successful when:

- API + CLI contracts are satisfied
- quest flow works end-to-end
- outputs are generated with the required schema

## Example CLI usage (illustrative only)

```bash
node /app/game-cli.js init --name "ExamplePlayer"
node /app/game-cli.js action --session "<sessionId>" --type move --direction east
node /app/game-cli.js state --session "<sessionId>"
node /app/game-cli.js run-demo --name "ExamplePlayer"
```
