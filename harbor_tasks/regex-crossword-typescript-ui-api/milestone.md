1. Crossword UI: Create a Node server at /app/server.js that serves a 6×7 regex crossword grid UI with required data-testid attributes.

2. API Integration: Connect to the clues API at http://127.0.0.1:5000, fetch GET /api/board, and display row/column regex clues in the UI.

3. Solver: Implement a constraint-satisfaction solver that derives a valid 6×7 grid from the API patterns using full-string regex matching.

4. Solution in UI: Wire the Solve action to run the solver and display the solution in the grid/solution-display.
