# HTTP API

GET /health returns server health and whether a run is active.

POST /new_game accepts a JSON object with an integer seed and starts one gauntlet for the configured level. A second /new_game while a run is active returns a 409 conflict.

GET /state returns the public run state: level, seed, fleet name, duel number and total duels, status, end reason, score, minimum score, which side holds the weather gage, the active squadron index, the full squadron, and the current enemy ship. Each ship view carries id, name, hull rate, specialty shot family, level, current and maximum hull, current and maximum crew, the five stats, and its batteries with shot family, power, accuracy, and crew cost.

POST /action accepts a JSON object with a type of "fire", "maneuver", "brace", or "switch". A fire action discharges the lead ship's battery at the given integer index; a maneuver action comes about to seize the weather gage and ignores any index; a brace action rallies the crew and battens down for the round and ignores any index; a switch action brings the squadron ship at the given index up to lead the line. The response is the updated state plus a report of the turn's events. Resolving a fire runs both the player's and the enemy's choices in effective-helm order; a switch lets the enemy fire once on the incoming ship.

When the lead ship is sunk and other squadron ships remain, the run enters a pending state where the next action must be a switch; that replacement switch does not let the enemy fire. POST /action returns a 409 conflict for an illegal action, such as acting while a replacement is pending, switching to a sunk ship, or selecting a battery index that does not exist.

GET /trace returns recent in-memory trace entries for local debugging.

A run reaches status complete with end_reason squadron_sunk when the whole squadron is sunk, or end_reason cleared_all_duels when the final enemy is sunk. The score persists in both end states.
