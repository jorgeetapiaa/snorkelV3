Compile TypeScript sources to /app/dist/. The compiled server must be at /app/dist/server.js and bind to 0.0.0.0.

The engine module at /app/dist/engine.js must export:
- createGame(): creates a new game with 40 mines already placed on the 16x16 board. First-reveal safety means if the first revealed cell is a mine, relocate that mine elsewhere before processing the reveal.
- revealCell(game, row, col): reveals a cell

The game object must include: board (2D array of cells), gameOver, won, lost, firstRevealDone.

Each cell in board must include: mine, adjacent, revealed, flagged.
