# Regex Crossword TypeScript UI + API

Build a web app that presents a 6×7 regex crossword, fetches clues from a provided API, solves the puzzle, and displays the solution in the UI.

A clues API is available at http://127.0.0.1:5000 when the verifier runs (or you can start it yourself with python3 /app/clues_api.py). It returns row and column regex patterns for the puzzle.

Milestone 1: Crossword UI
Create a web app served by Node at /app/server.js. Serve / with /app/public/index.html, and keep UI logic in /app/public/crossword-ui.js (or an equivalent public script). The UI must render a 6×7 grid for the regex crossword with empty cells initially. Use data-testid attributes: crossword-grid, cell-{row}-{col} (e.g. cell-0-0), solve-btn, solution-display. All of these elements must be visible in the DOM on initial page load (empty or placeholder content is fine).

