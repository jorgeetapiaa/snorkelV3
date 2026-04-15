# CLI client

File: /app/game-cli.js
Uses API_BASE_URL env var (default http://127.0.0.1:5000)

# Commands

register --name NAME
create-game --playerId ID
join-game --gameId GID --playerId ID
place --gameId GID --playerId ID --ships JSON_ARRAY
fire --gameId GID --playerId ID --row R --col C
status --gameId GID
run-demo --name NAME

Each command prints its result as JSON to stdout.

# Output files

register writes /app/output/session.json containing playerId
create-game adds gameId to /app/output/session.json
run-demo plays a full automated two-player game and writes /app/output/game_summary.json with gameId, winner, and shots array

Pin npm dependencies to exact versions (no ^ or ~).
