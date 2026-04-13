# Regex Crossword TypeScript UI + API

Build a web app that presents a 6×7 regex crossword, fetches clues from a provided API, solves the puzzle, and displays the solution in the UI.

A clues API is available at http://127.0.0.1:5000 when the verifier runs (or you can start it yourself with python3 /app/clues_api.py). It returns row and column regex patterns for the puzzle.

Milestone 1: Crossword UI
Create a web app served by Node at /app/server.js. Serve / with /app/public/index.html, and keep UI logic in /app/public/crossword-ui.js (or an equivalent public script). The UI must render a 6×7 grid for the regex crossword with empty cells initially. Use data-testid attributes: crossword-grid, cell-{row}-{col} (e.g. cell-0-0), solve-btn, solution-display. All of these elements must be visible in the DOM on initial page load (empty or placeholder content is fine).

Milestone 2: API Integration
Connect to the clues API. GET http://127.0.0.1:5000/api/board returns:

```json
{
  "row_patterns": ["...", "..."],
  "col_patterns": ["...", "..."],
  "rows": 6,
  "cols": 7
}
```

The browser page must load this board JSON from the same origin as the UI—for example, implement GET /api/board on the Node server and forward that request to http://127.0.0.1:5000/api/board. Calling port 5000 directly from page scripts is unreliable because it is a different origin than the UI.

Fetch patterns when the page loads. Display row and column regex clues in the UI (e.g. margins or tooltips).

Milestone 3: Solver
Implement /app/solver.py as a constraint-satisfaction solver that finds a 6×7 grid satisfying all row and column regex patterns. Running python3 /app/solver.py must print JSON to stdout with this schema:

```json
{
  "rows": [
    ".......",
    ".......",
    ".......",
    ".......",
    ".......",
    "......."
  ]
}
```

The rows value must be a list of exactly 6 strings, and each string must be exactly 7 characters long.
Use full-string regex matching (equivalent to re.fullmatch()). The character set includes letters and space (regex \s).

Milestone 4: Solution in UI
Expose GET /api/solve on the Node server at the same origin as the UI. It must return JSON with a top-level rows key containing exactly six strings of seven characters each (same shape as the Milestone 3 solver output). The page Solve action should fetch /api/solve and write the solved grid into the cell-{row}-{col} elements: a normal letter for letter positions and a single ASCII hyphen for every space from the solver output (so blanks are not empty or another placeholder symbol).

Constraints:
- Do not modify /app/clues_api.py or any environment-provided files
