# Naval Duel Simulator

This repository contains a small HTTP simulator for a deterministic age-of-sail combat gauntlet. A squadron of warships fights a sequence of enemy ships one duel at a time. Each turn the lead ship either fires one of its batteries, maneuvers to take the weather gage, braces to rally its crew, or rotates a fresh ship up the line, and the enemy responds with its own choice.

Gunnery couples a crew economy to initiative: heavier loadouts tie up more crew, bracing rallies the crew, and a ship's current crew raises its effective helm, so which ship fires first can swing with the crew on hand. A small shot-versus-rate triangle decides damage multipliers, a ship's specialty shot family adds a gun-deck bonus, and the weather gage gives the ship that holds it the first shot, a raking damage bonus, and a harder-to-hit leeward enemy.

The simulator is deterministic for a given level, seed, and sequence of actions: every accuracy check, damage roll, and critical hit is keyed to its position in the duel rather than drawn from a consumed stream. A run is driven over the HTTP API. Runtime logs are diagnostic and the HTTP responses are the authoritative state.

The source under src/ is organised as follows: src/server.mjs is the HTTP layer, src/game/levels.mjs holds the per-level configuration, src/game/combat.mjs is the turn-resolution engine, src/game/stats.mjs holds the stat, crew, and damage formulas, src/game/data holds the shot-rate chart, battery catalogue, and ship roster, and src/game/index.mjs builds and runs a gauntlet.
