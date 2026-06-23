Extend the zombie-survival solver by adding /app/solver2.mjs. Keep using the same HTTP API and augment payload shape from the previous milestone, and leave /app/src and /app/package.json unchanged.

This solver targets level 2, a sixteen-wave run in a larger arena where the hordes grow faster and the zombies hit harder. Make the player survive deep enough that the final score is at least 17000.

The level 2 run is already started for you before the solver runs, so read /state and drive that single run with the wave-and-augment loop rather than starting a new game. Do not call /new_game; the run is already seeded and a second attempt to start it is rejected.
