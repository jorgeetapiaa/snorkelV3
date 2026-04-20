Build a web app that presents a 6x7 regex crossword puzzle, fetches clues from a provided API, solves it, and shows the solution. Do not modify /app/clues_api.py.

A clues API at http://127.0.0.1:5000 provides regex patterns for the puzzle. The board schema is in /app/board_schema.json. The UI contract (file locations, required DOM attributes, and API endpoints) is in /app/ui-contract.md. The solver contract is in /app/solver-contract.md. Every required UI element listed in the UI contract, including solution-display, must be present and visible on initial page load (the solution-display element starts empty).

Milestone 1: The web app at /app/server.js should serve /app/public/index.html, with the client-side UI logic in at least one .js file under /app/public/, and render a 6x7 grid visible on page load, following the UI contract. All required data-testid elements from the UI contract must be visible on first paint, including solution-display (it can be empty).
