# UI contract

Server entry point: /app/server.js
Serve / with /app/public/index.html
UI scripts in /app/public/ (at least one .js file)

# Required data-testid attributes

crossword-grid
cell-{row}-{col} (zero-indexed, e.g. cell-0-0 through cell-5-6)
solve-btn
solution-display

# Visibility on initial page load

On the first GET / (before any user interaction), every element listed above MUST satisfy Playwright's `toBeVisible()`. In particular:

- `solution-display` must be rendered visible from the start; it can be empty or contain placeholder text, but it must NOT be hidden via `display: none`, `visibility: hidden`, the `hidden` attribute, zero size, or being absent from the DOM.
- The Solve action only writes characters into existing cells and may update the contents of `solution-display`; it does not create elements or unhide previously hidden ones.

# API endpoints (same origin as UI)

GET /api/board: returns the board JSON from the clues API (proxied from the same origin)
GET /api/solve: returns the solver result as JSON with a top-level rows key containing exactly six strings of seven characters each

# Solution rendering

When the Solve action is triggered, fetch /api/solve and write the solved grid into the cell-{row}-{col} elements. Use a normal letter for letter positions and a single ASCII hyphen for every space from the solver output.
