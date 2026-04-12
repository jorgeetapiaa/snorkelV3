# Mastermind with Flask API and vanilla browser UI

Build a Mastermind game under /app: Python game engine, SQLite persistence, Flask JSON API, a Node.js CLI, and a browser UI using plain HTML, CSS, and JavaScript (no React, no bundler). Three milestones.

Milestone 1: Game engine, database, and API

Implement /app/game_engine.py (or /app/src/game_engine.py) importable from the server. Export exactly create_game and submit_guess. create_game(seed=None) returns a dict with key id whose value is a non-empty string game id. submit_guess(game_id, guess) accepts guess as a list of four integers and returns a dict including exact (int), partial (int), guess_count (int, number of recorded guesses after this one), game_over (bool), won (bool). When game_over is false, won must be false. On win, game_over and won are true. On loss after max guesses, game_over is true and won is false. Submitting a guess for an unknown game or for a game already finished must raise an error.

Persist games and guesses in SQLite at /app/data/games.db using the Python sqlite3 module. Create /app/data if needed. Initialize tables on application startup idempotently. Column names must be snake_case. Tables: games (id TEXT primary key, secret_json TEXT storing a JSON array of four integers, state TEXT exactly active, won, or lost, max_guesses INTEGER, guess_count INTEGER), guesses (id INTEGER primary key autoincrement, game_id TEXT, guess_index INTEGER, guess_json TEXT, exact INTEGER, partial INTEGER). guess_index starts at 1 and increases by one per recorded guess.

Flask app in /app/server.py, bind 0.0.0.0, PORT environment variable defaulting to 5000. All JSON responses use camelCase keys for API fields. Routes:

POST /games — optional JSON body with integer seed. Response 201 with gameId, maxGuesses, codeLength (always 4). Never include the secret.

POST /games/<game_id>/guesses — JSON body guess array of four integers. Response 200 with exact, partial, guessCount, gameOver, won. Invalid guess body returns 400 and does not record a guess.

GET /games/<game_id> — 200 with gameId, state, guessCount, maxGuesses, won (boolean), guesses (array of objects with guess, exact, partial in that order). When state is won or lost, also include secret (array of four integers). 404 if missing.

GET /health — 200.

Serve static files from /app/static and templates from /app/templates using Flask so the starter page at /app/templates/index.html is reachable at GET / in milestone 3.
