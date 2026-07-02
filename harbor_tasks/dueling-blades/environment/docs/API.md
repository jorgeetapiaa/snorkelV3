# HTTP API

GET /health returns server health and whether a run is active.

POST /new_game accepts a JSON object with an integer seed and starts one gauntlet for the configured level. A second /new_game while a run is active returns a 409 conflict.

GET /state returns the public run state: level, seed, arena name, bout number and total bouts, status, end reason, score, minimum score, the active squad index, the full squad, and the current opponent. Each fencer view carries id, name, defensive stance, signature line, level, current and maximum hit points, current and maximum composure, a guarding flag, a riposte flag, the five stats, and its blade actions with line, power, accuracy, and effort cost.

POST /action accepts a JSON object with a type of "lunge", "parry", or "switch" and an integer index. A lunge uses the active fencer's blade action at the given index; a parry guards in the stance at the given index (0 quarte, 1 sixte, 2 octave) and recovers composure; a switch makes the squad member at the given index active. The response is the updated state plus a report of the exchange's events. Resolving a lunge against an opponent lunge runs both choices in effective-tempo order; a lunge met by a parry, or a parry met by a lunge, is resolved as a single read; a switch lets the opponent strike the incoming fencer once.

When the active fencer falls and other squad members remain, the run enters a pending state where the next action must be a switch; that replacement switch does not let the opponent attack. POST /action returns a 409 conflict for an illegal action, such as acting while a replacement is pending, switching to a fallen fencer, or selecting a blade index that does not exist.

GET /trace returns recent in-memory trace entries for local debugging.

A run reaches status complete with end_reason squad_defeated when the whole squad falls, or end_reason cleared_all_bouts when the final opponent is defeated. The score persists in both end states.
