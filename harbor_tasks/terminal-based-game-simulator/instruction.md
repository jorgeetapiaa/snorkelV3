# Terminal-Based Game Simulator

We need a terminal game simulator: a Flask API backend and a Node CLI that talk to it. The game is a deterministic 3×3 grid-world quest—defeat the monster, collect the herb, reach the goal. Outputs go to /app/output.

**Requirements:**

- Implement Flask API at /app/server.py and Node CLI at /app/game-cli.js. API binds to 0.0.0.0 and uses PORT (default 5000); CLI uses API_BASE_URL (default http://127.0.0.1:5000).
- All API responses must be JSON; errors must include an error field.
- Endpoints: GET /health, POST /players, POST /sessions, GET /sessions/<sessionId>/state, GET /sessions/<sessionId>/history, POST /sessions/<sessionId>/actions, GET /debug/stats.
- GET /health: returns 200 JSON with status ok (e.g. { "status": "ok" }).
- POST /players: body requires name (non-empty string); return 201 with playerId and name, or 400 if missing/empty.
- POST /sessions: body requires playerId; return 201 with sessionId and playerId.
- POST /sessions/<id>/actions: body uses action (one of move, gather, attack, complete-quest) and direction when action is move. CLI --type maps to action.
- Grid (0,0)–(2,2); (0,0) top-left; east +x, north −y. Player starts at (0,0) with hp 10; monster at (1,1) with hp 4; herb at (2,0).
- Quest id forest_trial completes when: monster hp 0, herb in inventory, player at (2,2).
- Move: directions north|south|east|west; return 400 for out-of-bounds.
- Attack: 2 damage when on monster tile; return 400 when not on tile or monster already defeated.
- Gather: idempotent (collecting twice must not duplicate herb).
- complete-quest: return 400 if requirements not met.
- GET /sessions/<id>/history: returns { "actions": [...] }; each action has action and optionally direction. Only successful actions recorded. Unknown session returns 404.
- State response schema: sessionId, player (id, position, hp, inventory), world.monster (x, y, hp), quest (id, status).
- Action success response: ok, questStatus, player, monsterHp. GET /debug/stats: playerCount (integer).
- CLI commands: init --name <name>, action --session <id> --type <action> [--direction <dir>], state --session <id>, run-demo --name <name>.
- init creates player + session, writes /app/output/session.json with playerId and sessionId.
- run-demo completes the quest via API and writes /app/output/run_summary.json with sessionId, questStatus (must be "completed"), steps, and actions (same format as GET /history).
- Unknown session returns 404 for state, history, and actions.
