# Mastermind with Flask API and vanilla browser UI

Build a Mastermind game under /app: Python game engine, SQLite persistence, Flask JSON API, a Node.js CLI, and a browser UI using plain HTML, CSS, and JavaScript (no React, no bundler). Three milestones.

Milestone 2: Node CLI

Implement /app/game-cli.js. Read API_BASE_URL from the environment defaulting to http://127.0.0.1:5000. Subcommands (use double-dash long options): create-game with optional --seed (integer), guess with --gameId and --guess (JSON array string), status with --gameId, run-demo with optional --seed (integer). Each subcommand prints one JSON object to stdout. create-game writes /app/output/session.json containing gameId (and seed if provided). run-demo creates a game, then submits guesses until win or loss using any deterministic strategy that eventually tries valid codes, and writes /app/output/game_summary.json with gameId, won (boolean), and guesses (array of objects matching the API guess history shape). Ensure /app/output exists before writing. Pin every npm dependency to an exact version in /app/package.json.
