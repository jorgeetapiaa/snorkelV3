# Mastermind with Flask API and vanilla browser UI

Build a Mastermind game under /app: Python game engine, SQLite persistence, Flask JSON API, a Node.js CLI, and a browser UI using plain HTML, CSS, and JavaScript (no React, no bundler). Three milestones.

The secret code is chosen once when a game is created and never changes. Each turn is a single guess. Feedback uses two integers: exact counts pegs that match in both color and position; partial counts pegs that match in color only after removing exact matches, without double-counting duplicate colors (standard Mastermind multiset rule). Code length is always 4. Colors are integers 0 through 5. A player has at most 10 guesses. If guess 10 is not a full exact match, the game is lost.

If a guess has the wrong length or any value outside 0 to 5, reject it without recording a guess and without changing the guess count.

When creating a game, the client may send an optional integer seed in the JSON body. If seed is present, build the secret with Python: take random.Random(seed).choices(range(6), k=4). If seed is absent, use a non-deterministic secret with the same length and color range.

Milestone 1: Game engine, database, and API

Implement /app/game_engine.py (or /app/src/game_engine.py) importable from the server. Export exactly create_game and submit_guess. create_game(seed=None) returns a dict with key id whose value is a non-empty string game id. submit_guess(game_id, guess) accepts guess as a list of four integers and returns a dict including exact (int), partial (int), guess_count (int, number of recorded guesses after this one), game_over (bool), won (bool). When game_over is false, won must be false. On win, game_over and won are true. On loss after max guesses, game_over is true and won is false. Submitting a guess for an unknown game or for a game already finished must raise an error.

Persist games and guesses in SQLite at /app/data/games.db using the Python sqlite3 module. Create /app/data if needed. Initialize tables on application startup idempotently. Column names must be snake_case. Tables: games (id TEXT primary key, secret_json TEXT storing a JSON array of four integers, state TEXT exactly active, won, or lost, max_guesses INTEGER, guess_count INTEGER), guesses (id INTEGER primary key autoincrement, game_id TEXT, guess_index INTEGER, guess_json TEXT, exact INTEGER, partial INTEGER). guess_index starts at 1 and increases by one per recorded guess.

Flask app in /app/server.py, bind 0.0.0.0, PORT environment variable defaulting to 5000. All JSON responses use camelCase keys for API fields. Routes:

POST /games — optional JSON body with integer seed. Response 201 with gameId, maxGuesses, codeLength (always 4). Never include the secret.

POST /games/<game_id>/guesses — JSON body guess array of four integers. Response 200 with exact, partial, guessCount, gameOver, won. Invalid guess body returns 400 and does not record a guess.

GET /games/<game_id> — 200 with gameId, state, guessCount, maxGuesses, won (boolean), guesses (array of objects with guess, exact, partial in that order). When state is won or lost, also include secret (array of four integers). 404 if missing.

GET /health — 200.

Serve static files from /app/static and templates from /app/templates using Flask so the starter page at /app/templates/index.html is reachable at GET / in milestone 3.

Milestone 2: Node CLI

Implement /app/game-cli.js. Read API_BASE_URL from the environment defaulting to http://127.0.0.1:5000. Subcommands (use double-dash long options): create-game with optional --seed (integer), guess with --gameId and --guess (JSON array string), status with --gameId, run-demo with optional --seed (integer). Each subcommand prints one JSON object to stdout. create-game writes /app/output/session.json containing gameId (and seed if provided). run-demo creates a game, then submits guesses until win or loss using any deterministic strategy that eventually tries valid codes, and writes /app/output/game_summary.json with gameId, won (boolean), and guesses (array of objects matching the API guess history shape). Ensure /app/output exists before writing. Pin every npm dependency to an exact version in /app/package.json.

Milestone 3: Vanilla web UI

Complete the starter files under /app/templates and /app/static so a user can open GET / in a browser, start a game (optional seed field), enter four color choices, submit a guess, and see exact and partial feedback from the API without a full page reload (use fetch). The page must include elements with these ids for automated testing: mastermind-app, mastermind-seed, mastermind-new-game, mastermind-guess-input, mastermind-submit-guess, mastermind-feedback.

Example shape for a successful guess response (fields only; values are illustrative):

```json
{
  "exact": 1,
  "partial": 2,
  "guessCount": 3,
  "gameOver": false,
  "won": false
}
```

Pin all Python packages to exact versions in Dockerfile or requirements if you add a requirements file.
