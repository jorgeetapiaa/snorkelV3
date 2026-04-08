# Regex Crossword TypeScript UI + API

Build a web app that presents a 6×7 regex crossword, fetches clues from a provided API, solves the puzzle, and displays the solution in the UI.

A clues API is available at http://127.0.0.1:5000 when the verifier runs. It returns row and column regex patterns for the puzzle.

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
On Solve (or equivalent action), run the solver and populate the grid in the UI with the solution. The solved grid must be visible in the DOM (in solution-display or in the grid cells). In each grid cell, show a normal letter for letter positions and use a single ASCII hyphen for every space from the solver output (so blanks are not empty or another placeholder symbol).

Constraints:
- Do not modify /app/clues_api.py or any environment-provided files
