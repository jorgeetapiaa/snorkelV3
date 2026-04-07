Milestone 3: React UI

A starter lives at /app/ui with Vite and React. It includes /app/ui/src/components/GridCell.tsx for a single board cell and a scaffold in /app/ui/src/App.tsx. Use GridCell to render the full 10x10 target grid: each cell shows board state with "." for not yet fired, "O" for miss, and "X" for hit or sink. Implement Run demo: a control with data-testid="run-demo" that drives the same automated two-player flow against the API as the CLI/TUI demo (register, create game, join, place fixed fleets, alternate shots until game over), then updates the grid from player 1's shots on the opponent.

Use a constant named API_BASE_URL in the UI source, defaulting to http://127.0.0.1:5000 when no Vite env override is present. Build the production bundle to /app/ui/dist/. Pin npm dependency versions in /app/ui/package.json (no ^ or ~).
