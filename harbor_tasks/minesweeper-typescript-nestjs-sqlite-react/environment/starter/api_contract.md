GET /health
Returns 200 JSON.

POST /games
Returns 201 JSON with gameId.

GET /games/:gameId
Returns 200 JSON with gameId and state (one of "active", "won", "lost").
Returns 404 JSON if missing.

GET /games/:gameId/board
Returns 200 JSON with a 2D board array. Cell values: -1 hidden, -2 flagged, 0-8 revealed adjacent mine count.
Returns 404 JSON if missing.

POST /games/:gameId/reveal
Body: JSON with row and col integers.
Returns 200 (not 201) JSON with board, gameOver, won, lost on success. This is a state-mutating action on an existing game, not resource creation.
Returns 400 JSON for invalid input, wrong cell state (already revealed, flagged), or invalid game state (game over).
Returns 404 JSON if missing.

POST /games/:gameId/flag
Body: JSON with row and col integers. Toggles flag on a hidden cell.
Returns 200 (not 201) JSON with updated board on success. This is a state-mutating action on an existing game, not resource creation.
Returns 400 JSON for revealed cells, invalid input, or invalid game state (game over).
Returns 404 JSON if missing.

All responses including errors must be JSON with Content-Type application/json.
