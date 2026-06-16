# HTTP API

GET /health returns server health and whether a run is active.

POST /new_game accepts a JSON object with an integer seed and starts one battle gauntlet for the configured level. A second /new_game while a run is active returns a 409 conflict.

GET /state returns the public run state: level, seed, wave number and total waves, status, end reason, score, minimum score, the active party index, the full party, and the current enemy. Each monster view carries species, types, level, current and maximum hit points, status, the six stats, and its four moves with type, category, power, accuracy, and remaining power points.

POST /action accepts a JSON object with a type of "move" or "switch" and an integer index. A move action uses the active party member's move at that index; a switch action makes the party member at that index active. The response is the updated state plus a report of the turn's events. Resolving a turn runs both the player's and the enemy's chosen actions in speed order, applies end-of-turn status damage, and advances to the next enemy when one faints.

When the active party member faints and other party members remain, the run enters a pending state where the next action must be a switch; that replacement switch does not let the enemy attack. POST /action returns a 409 conflict for an illegal action, such as moving while a replacement is pending, switching to a fainted party member, or using a move with no power points.

GET /trace returns recent in-memory trace entries for local debugging.

A run reaches status complete with end_reason team_defeated when the whole party has fainted, or end_reason cleared_all_waves when the final enemy is defeated. Between waves the surviving party recovers a fraction of maximum hit points and sheds status. The score persists in both end states.
