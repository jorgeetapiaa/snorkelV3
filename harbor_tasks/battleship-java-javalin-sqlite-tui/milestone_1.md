Build a terminal Battleship game under /app with three components: a Java game engine with a Javalin HTTP API backed by SQLite, a CLI client, and a TUI client.

The engine contract (file locations, exports, game rules, server and persistence requirements) is in /app/engine-contract.md. The HTTP API spec is in /app/api-reference.md. The database schema is in /app/db-schema.sql.

Across milestones, persistence must use JDBC SQLite at /app/data/games.db; create /app/data when needed, initialize tables idempotently on server startup, and use snake_case column names as in /app/db-schema.sql. The Javalin server launched by /app/server must bind to 0.0.0.0, honor the PORT environment variable, and use port 5000 when PORT is not set. Build via Maven — a starter pom.xml is provided. Pin every npm dependency in /app/package.json to an exact version (no ^ or ~).

Milestone 1: Get the game engine, database, and HTTP API working together. The server at /app/server should let players register, create and join games, place ships, and play through a full match via the API, with scores tracked in /app/data/games.db.
