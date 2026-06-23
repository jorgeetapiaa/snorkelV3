# HTTP API

GET /health returns server health and whether a dispatch run is active.

POST /new_game accepts a JSON object with an integer seed and initializes one run for the configured level. A second /new_game while a run is active returns a 409 conflict.

GET /state returns the public state: level, seed, grid name, horizon hours, score, status, end reason, plan flag, minimum score, the energy price, the unserved and spill penalties, the hourly demand array, and the generator fleet. Each generator carries id, label, kind, capacity, marginal cost, ramp_up limit, and init_output; renewable generators also carry an hourly availability array.

POST /plan accepts one schedule object mapping every generator id to an array of integer hourly outputs of horizon length. The first valid schedule is scored immediately and the response includes the economics breakdown. A schedule that violates the capacity, ramp-up, or renewable availability constraints is rejected with a 400, and later plan submissions for the same run return a 409 conflict.

GET /trace returns recent in-memory trace entries for local debugging.

A run reaches status complete with end_reason submitted_plan once a schedule is scored.
