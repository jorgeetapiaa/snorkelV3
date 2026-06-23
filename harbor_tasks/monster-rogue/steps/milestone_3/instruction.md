Add /app/solver3.mjs for the final Monster Rogue gauntlet. Keep using the same HTTP API and action payload shape from the earlier milestones, and leave /app/src and /app/package.json unchanged.

This solver targets level 3, a sixteen-enemy siege with a full six-monster party and the strongest opponents. Survive deep into the gauntlet through careful matchups, switching, and health management so the final score is at least 12500.

The seeded run is already started, so read /state and drive that single game to its end instead of calling /new_game. The run must finish with status complete, either by clearing the final enemy or by losing your whole party, and it has to stay on the same pre-seeded game the whole time.
