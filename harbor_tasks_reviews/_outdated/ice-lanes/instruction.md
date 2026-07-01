Create `/app/solver.mjs` for the codebase in `/app/src`. One game is already initialized before `node /app/solver.mjs <base_url>` is called. You can use `GET /state` and send worker actions to `POST /act` to solve that run. The full schema and action space are available in the source files. Do not modify `/app/src` or `/app/package.json`.

State exposes workers, floats, the hub, loose ice, mined and depleted cells, and map cells discovered by Manhattan-radius-5 vision. Hidden cells, remaining glacier reserves, and the generation seed are never shown directly.

Actions use `{ "actions": [{ "worker_id": "w1", "action": "ROW", "dir": "E" }] }`. Valid actions are `WAIT`, `MOVE`, `BOARD`, `UNBOARD`, `DROPOFF`, `PICKUP`, `LOAD`, `UNLOAD`, `ROW`, and `MINE`.

Passing runs end with `status == "complete"` and `end_reason == "horizon"`.

Milestone 1 has a small lake, 3 workers and floats, nearby glacier, few rocks, 260 turns, and requires at least 18 delivered ice.

Milestone 2 has a medium lake, 10 workers and floats, irregular glacier regions, protected hub lanes, 1050 turns, and requires at least 20 delivered ice.

Milestone 3 has a large glacier-rich lake, 32 workers and floats, broad hub lanes, 3600 turns, and requires at least 20 delivered ice.
