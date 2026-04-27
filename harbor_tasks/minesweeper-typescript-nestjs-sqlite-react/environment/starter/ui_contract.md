# UI contract

Edit the existing React UI at /app/ui/src/App.tsx.
The UI must call the API at http://127.0.0.1:5000 by default.
Build the frontend output to /app/ui/dist/.

# Board rendering

Render a playable 16x16 board.
Hidden cells render as "."
Flagged cells render as "F"
Revealed cells render as "0" through "8"

# Required data-testid attributes

new-game
board
cell-{row}-{col} (zero-indexed)
toggle-flag-mode

While flag mode is active, clicking a cell toggles its flag state instead of revealing it.
