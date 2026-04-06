Milestone 2: Full API. Implement POST /games/:gameId/reveal with JSON body:
```json
{ "row": 0, "col": 0 }
```
Return 200 with updated board, gameOver, won, lost. For both reveal and flag requests, the row and col values must be integers. Return 400 for invalid input, including non-integer coordinates, wrong cell state (including already revealed cells), or invalid game state; 404 for missing game. Implement POST /games/:gameId/flag with JSON body:
```json
{ "row": 0, "col": 0 }
```
to toggle flag; return 200 with updated board; return 400 for revealed cells, invalid input, or invalid game state (including after game over); 404 for missing game. All API responses, including errors, must be JSON with Content-Type application/json.
