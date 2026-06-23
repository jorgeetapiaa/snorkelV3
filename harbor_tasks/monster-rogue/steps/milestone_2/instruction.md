Extend the Monster Rogue solver by adding /app/solver2.mjs. Keep using the same HTTP API and action payload shape from the previous milestone, and leave /app/src and /app/package.json unchanged.

This solver targets level 2, a twelve-enemy gauntlet with a five-monster party and tougher, higher-level opponents. Manage type matchups, switching, and your party's health across the longer run so the final score is at least 7000.

The seeded run is already started, so read /state and drive that single game to its end instead of calling /new_game. The run must finish with status complete, either by clearing the final enemy or by losing your whole party, and it has to stay on the same pre-seeded game the whole time.
