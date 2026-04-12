# Mastermind with Flask API and vanilla browser UI

Build a Mastermind game under /app: Python game engine, SQLite persistence, Flask JSON API, a Node.js CLI, and a browser UI using plain HTML, CSS, and JavaScript (no React, no bundler). Three milestones.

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
