# HTTP API

GET /health returns server health and whether a run is active.

POST /new_game accepts a JSON object with an integer seed and starts one gauntlet for the configured level. A second /new_game while a run is active returns a 409 conflict.

GET /state returns the public run state: level, seed, circuit name, duel number and total duels, status, end reason, score, minimum score, the active dojo index, the full dojo, and the current challenger. Each duelist view carries id, name, school, current stance, level, current and maximum hit points, current and maximum ki, the five stats, and its forms with stance, power, accuracy, and ki cost.

POST /action accepts a JSON object with a type of "strike", "guard", "breathe", or "switch". A strike action uses the active duelist's form at the given integer index; a guard action guards in the stance at the given index, where 0 is high, 1 is mid, and 2 is low; a breathe action recovers ki and ignores any index; a switch action makes the dojo member at the given index active. The response is the updated state plus a report of the turn's events. Resolving a strike runs both the player's and the challenger's choices in effective-tempo order; a switch lets the challenger strike the incoming duelist once.

When the active duelist is defeated and other dojo members remain, the run enters a pending state where the next action must be a switch; that replacement switch does not let the challenger strike. POST /action returns a 409 conflict for an illegal action, such as acting while a replacement is pending, switching to a defeated duelist, or selecting a form index that does not exist.

GET /trace returns recent in-memory trace entries for local debugging.

A run reaches status complete with end_reason dojo_defeated when the whole dojo is defeated, or end_reason cleared_all_duels when the final challenger is defeated. The score persists in both end states.
