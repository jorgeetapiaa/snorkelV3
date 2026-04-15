Build a web app that presents a 6x7 regex crossword puzzle, fetches clues from a provided API, solves it, and shows the solution. Do not modify /app/clues_api.py.

A clues API at http://127.0.0.1:5000 provides regex patterns for the puzzle. The board schema is in /app/board_schema.json. The UI contract (file locations, required DOM attributes, and API endpoints) is in /app/ui-contract.md. The solver contract is in /app/solver-contract.md.

Milestone 1: The web app at /app/server.js should serve /app/public/index.html and render a 6x7 grid visible on page load, following the UI contract.
