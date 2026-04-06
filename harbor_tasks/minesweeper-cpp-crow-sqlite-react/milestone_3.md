Milestone 3: Edit the existing React UI at /app/ui/src/App.tsx. The starter UI is provided in the task. Use API_BASE_URL when set, otherwise default to http://127.0.0.1:5000. Render a playable 16x16 board with visual feedback for hidden, flagged, and revealed cells using these markers: hidden ".", flagged "F", and revealed "0" through "8". Support creating a new game, revealing cells, and toggling flags through the API. Build the frontend output to /app/ui/dist/.

UI test contract for milestone 3:
- New game button: data-testid="new-game"
- Board container: data-testid="board"
- Board cells: data-testid="cell-{row}-{col}" (example: cell-0-0)
- Flag mode toggle: data-testid="toggle-flag-mode"
- Without flag mode, clicking a cell must reveal it.
- While flag mode is active, clicking a cell must toggle its flag state instead of revealing it.
- Hidden cells must render as "."
- Flagged cells must render as "F"
