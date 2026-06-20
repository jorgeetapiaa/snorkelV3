# HTTP API

GET /health returns server health and whether a run is active.

POST /new_game accepts a JSON object with an integer seed and starts one gauntlet for the configured level. A second /new_game while a run is active returns a 409 conflict.

GET /state returns the public run state: level, seed, arena name, bout number and total bouts, status, end reason, score, minimum score, the active troupe index, the full troupe, and the current opponent. Each fighter view carries id, name, armor class, signature weapon, level, current and maximum hit points, current and maximum stamina, the five stats, and its techniques with weapon, power, accuracy, and stamina cost.

POST /action accepts a JSON object with a type of "attack", "brace", or "switch". An attack action uses the active gladiator's technique at the given integer index; a switch action makes the troupe member at the given index active; a brace action recovers stamina and guards and ignores any index. The response is the updated state plus a report of the turn's events. Resolving an attack runs both the player's and the opponent's choices in effective-speed order; a switch lets the opponent strike the incoming gladiator once.

When the active gladiator is knocked out and other troupe members remain, the run enters a pending state where the next action must be a switch; that replacement switch does not let the opponent attack. POST /action returns a 409 conflict for an illegal action, such as acting while a replacement is pending, switching to a knocked-out gladiator, or selecting a technique index that does not exist.

GET /trace returns recent in-memory trace entries for local debugging.

A run reaches status complete with end_reason troupe_defeated when the whole troupe is knocked out, or end_reason cleared_all_bouts when the final opponent is defeated. The score persists in both end states.
