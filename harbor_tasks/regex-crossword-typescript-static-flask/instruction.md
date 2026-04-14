Build a web app that presents a 6x7 regex crossword, fetches clues from a provided API, solves the puzzle, and displays the solution in the UI. Do not modify /app/clues_api.py.

A clues API is available at http://127.0.0.1:5000 and returns row and column regex patterns for the puzzle. The board response schema is in /app/board_schema.json. The expected solver output schema is in /app/solver_output_schema.json.

Milestone 1: Create a web app served by Node at /app/server.js. Serve / with /app/public/index.html and keep UI logic in a public script. The UI must render a 6x7 grid with empty cells initially. Use data-testid attributes: crossword-grid, cell-{row}-{col}, solve-btn, solution-display. All elements must be visible in the DOM on initial page load.

Milestone 2: Integrate with the clues API. The browser page must load the board JSON from the same origin as the UI via GET /api/board. Fetch patterns on page load and display row and column regex clues in the UI.

Milestone 3: Implement /app/solver.py as a constraint-satisfaction solver. Running python3 /app/solver.py must print JSON to stdout matching the schema in /app/solver_output_schema.json. Use full-string regex matching. The character set includes letters and space.

Milestone 4: Expose GET /api/solve on the Node server at the same origin as the UI, returning JSON with a top-level rows key containing exactly six strings of seven characters each. The Solve action should fetch /api/solve and write the solved grid into the cell elements, using a normal letter for letter positions and a single ASCII hyphen for every space.
