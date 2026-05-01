# UI contract

Server entry point: /app/server.js
Serve / with /app/public/index.html
UI scripts in /app/public/ (at least one .js file)

# Required data-testid attributes

crossword-grid
cell-{row}-{col} (zero-indexed, e.g. cell-0-0 through cell-5-6)
solve-btn
solution-display
