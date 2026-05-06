Build a web app that presents a 6x7 regex crossword puzzle, fetches clues from a provided API, solves it, and shows the solution. Do not modify /app/clues_api.py.

A clues API at http://127.0.0.1:5000 provides the puzzle board at /api/board. The board schema is in /app/board_schema.json, and the solver output schema is in /app/solver_output_schema.json. Your web app owns same-origin GET /api/board and GET /api/solve.

The web app must live at /app/server.js, serve /app/public/index.html, and keep client-side UI logic in at least one .js file under /app/public/. It must serve same-origin GET /api/board by proxying the clues API and same-origin GET /api/solve by returning the solver result as JSON with a top-level rows key containing exactly six strings of seven characters each. The required data-testid values are crossword-grid, solve-btn, solution-display, and cell-{row}-{col} for every zero-indexed grid cell from cell-0-0 through cell-5-6. Every required UI element, including solution-display, must be present and visible on initial page load; solution-display may be empty or hold placeholder text but must not be hidden via display none, visibility hidden, the hidden attribute, zero size, or absence from the DOM. The Solve action only writes characters into existing cells and may update solution-display, never creating elements or unhiding previously hidden ones. When Solve is triggered, fetch /api/solve and fill the cell-row-col elements, using a normal letter for letter positions and a single ASCII hyphen for every space.

The standalone solver lives at /app/solver.py and is invoked as python3 /app/solver.py using the python3 on PATH (Python 3.13 in the image). It fetches the board from http://127.0.0.1:5000/api/board, uses full-string regex matching equivalent to re.fullmatch over an alphabet of letters and the space character, prints its JSON result to stdout, and must terminate within the verifier's per-test timeout.

Milestone 1: The web app at /app/server.js should serve /app/public/index.html, with the client-side UI logic in at least one .js file under /app/public/, and render a 6x7 grid visible on page load. The required data-testid values are crossword-grid, solve-btn, solution-display, and cell-{row}-{col} for every zero-indexed grid cell from cell-0-0 through cell-5-6.

Milestone 2: The app loads board data from the clues API and displays the regex clues alongside the grid.

Milestone 3: A standalone solver at /app/solver.py produces a valid grid satisfying all regex patterns.

Milestone 4: The Solve action in the UI fetches the solution and fills the grid with the solved letters, using hyphens for spaces.
