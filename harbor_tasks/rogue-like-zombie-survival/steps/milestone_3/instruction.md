Add /app/solver3.mjs for the final zombie-survival arena. Keep using the same HTTP API and augment payload shape from the earlier milestones, and leave /app/src and /app/package.json unchanged.

This solver targets level 3, a twenty-wave siege in the largest arena with the deepest hordes. Make the player survive deep enough that the final score is at least 33000.

The level 3 run is already started for you before the solver runs, so read /state and drive that single run with the wave-and-augment loop rather than starting a new game. Do not call /new_game; the run is already seeded and a second attempt to start it is rejected.
