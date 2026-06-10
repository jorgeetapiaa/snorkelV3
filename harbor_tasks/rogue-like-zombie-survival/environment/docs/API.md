# HTTP API

GET /health returns server health and whether a run is active.

POST /new_game accepts a JSON object with an integer seed and starts one survival run for the configured level. A second /new_game while a run is active returns a 409 conflict.

GET /state returns the public run state: level, seed, arena, wave number, player stats and augment levels, the score, the minimum score, the pending augment offers (or null), the last wave report, and the augment history.

POST /wave simulates the next wave and returns the updated state. After a cleared wave the response includes three pending augment offers. POST /wave returns a 409 conflict when an augment choice is still pending or when the run is already complete.

POST /augment accepts a JSON object with an integer choice of 0, 1, or 2 and applies the matching pending offer to the player. It returns a 409 conflict when no offer is pending.

GET /trace returns recent in-memory trace entries for local debugging.

A run reaches status complete with end_reason player_died when the player's hit points reach zero, or end_reason cleared_all_waves when the final wave of the level is cleared. The score persists in both cases.
