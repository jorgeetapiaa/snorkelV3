Build a web app that presents a 6x7 regex crossword, fetches clues from a provided API, solves the puzzle, and displays the solution in the UI. Do not modify /app/clues_api.py.

A clues API is available at http://127.0.0.1:5000 and returns row and column regex patterns for the puzzle. The board response schema is in /app/board_schema.json. The expected solver output schema is in /app/solver_output_schema.json.

Milestone 1: Create a web app served by Node at /app/server.js. Serve / with /app/public/index.html and keep UI logic in a public script. The UI must render a 6x7 grid with empty cells initially. Use data-testid attributes: crossword-grid, cell-{row}-{col}, solve-btn, solution-display. All elements must be visible in the DOM on initial page load.
