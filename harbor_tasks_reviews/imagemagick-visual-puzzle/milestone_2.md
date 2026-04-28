Live puzzle restores the server so /app/generated/round is rebuilt when round.json or a tile asset is missing, /healthz stays healthy, /api/round serves the current manifest as the top-level response object with no wrapper key, and / renders the playable puzzle UI.

The browser contract for this milestone includes:

- data-testid="board"
- elements with ids moves, score, status, and timer
- one button per tile with class tile, data-tile-id, and data-slot="<row>-<col>"
- an img inside each tile button whose src is /generated/round/<tile-id>.png
- the required timer, scoring, and swap behavior from the main prompt
- a visible solved lock and move-limit lock that both use the disabled attribute on the tile buttons

The move-limit state must show Move limit reached after the twelfth unsolved swap.
