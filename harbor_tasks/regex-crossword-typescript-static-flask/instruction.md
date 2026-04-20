Build a web app that presents a 6x7 regex crossword puzzle, fetches clues from a provided API, solves it, and shows the solution. Do not modify /app/clues_api.py.

A clues API at http://127.0.0.1:5000 provides regex patterns for the puzzle. The board schema is in /app/board_schema.json. The UI contract (file locations, required DOM attributes, and API endpoints) is in /app/ui-contract.md. The solver contract is in /app/solver-contract.md. Every required UI element listed in the UI contract, including solution-display, must be present and visible on initial page load.

The solver must rely only on the Python standard library; no third-party packages are available.

Milestone 1: The web app at /app/server.js should serve /app/public/index.html, with the client-side UI logic in at least one .js file under /app/public/, and render a 6x7 grid visible on page load, following the UI contract.

Milestone 2: The app loads board data from the clues API and displays the regex clues alongside the grid.

Milestone 3: A standalone solver at /app/solver.py produces a valid grid satisfying all regex patterns, as described in the solver contract.

Milestone 4: The Solve action in the UI fetches the solution and fills the grid with the solved letters, using hyphens for spaces.
