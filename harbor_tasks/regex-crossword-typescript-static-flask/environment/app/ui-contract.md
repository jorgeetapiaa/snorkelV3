# UI contract

Server entry point: /app/server.js
Serve / with /app/public/index.html
UI scripts in /app/public/ (at least one .js file)

# Required data-testid attributes

crossword-grid
cell-{row}-{col} (zero-indexed, e.g. cell-0-0 through cell-5-6)
solve-btn
solution-display

All of these elements must be present and visible in the DOM on initial page load.

# API endpoints (same origin as UI)

GET /api/board: returns the board JSON from the clues API (proxied from the same origin)
GET /api/solve: returns the solver result as JSON with a top-level rows key containing exactly six strings of seven characters each

# Solution rendering

When the Solve action is triggered, fetch /api/solve and write the solved grid into the cell-{row}-{col} elements. Use a normal letter for letter positions and a single ASCII hyphen for every space from the solver output.
