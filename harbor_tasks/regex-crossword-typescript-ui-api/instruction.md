# Regex Crossword TypeScript UI + API

Build a web app that presents a 6×7 regex crossword, fetches clues from a provided API, solves the puzzle, and displays the solution in the UI.

A clues API is available at http://127.0.0.1:5000 when the verifier runs (or use API_BASE_URL if set). It returns row and column regex patterns for the puzzle.

## Milestone 1: Crossword UI

Create a web app served by Node at `/app/server.js`. The server listens on 0.0.0.0 and uses PORT (default 3000). Serve `/` with index.html; UI logic from `/app/public/crossword-ui.js` or equivalent.

The UI must render a 6×7 grid for the regex crossword with empty cells initially. Use data-testid attributes: `crossword-grid`, `cell-{row}-{col}` (e.g. `cell-0-0`), `solve-btn`, `solution-display`.

## Milestone 2: API Integration

Connect to the clues API. GET `{API_BASE_URL}/api/board` returns:

```json
{
  "row_patterns": ["...", "..."],
  "col_patterns": ["...", "..."],
  "rows": 6,
  "cols": 7
}
```

Fetch and cache patterns when the page loads. Display row and column regex clues in the UI (e.g. margins or tooltips). Do not hardcode the patterns.

## Milestone 3: Solver

Implement a constraint-satisfaction solver that finds a 6×7 grid satisfying all row and column regex patterns. Use full-string regex matching (equivalent to `re.fullmatch()`). Do not hardcode the solution; derive it from the API patterns. The character set includes letters and space (regex `\s`).

## Milestone 4: Solution in UI

On Solve (or equivalent action), run the solver and populate the grid in the UI with the solution. The solved grid must be visible in the DOM (in `solution-display` or in the grid cells).

## Constraints

- Do not modify `/app/clues_api.py` or any environment-provided files
- Use absolute paths (e.g. `/app/server.js`, `/app/public/`)
