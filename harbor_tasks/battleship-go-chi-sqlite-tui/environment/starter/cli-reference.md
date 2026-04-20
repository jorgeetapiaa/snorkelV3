# CLI client

Binary: /app/game-cli (built from /app/cmd/cli/main.go)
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

Pin Go module dependencies to exact versions (no latest, no wildcards) in /app/go.mod.
