# Monster Rogue Battle Simulator

This repository contains a small HTTP simulator for a deterministic rogue-like monster battle gauntlet. A player party fights a sequence of enemy monsters one wave at a time. Each turn the player either uses one of the active party member's moves or switches to another party member, and the enemy responds with its own move. Type effectiveness, same-type attack bonus, the physical and special split, accuracy, power points, and status conditions all follow standard turn-based battle rules.

The simulator is deterministic for a given level, seed, and sequence of actions: every accuracy check, damage roll, critical hit, and status proc is keyed to its position in the battle rather than drawn from a consumed stream. A run is driven over the HTTP API. Runtime logs are diagnostic and the HTTP responses are the authoritative state.

The source under src/ is organised as follows: src/server.mjs is the HTTP layer, src/game/levels.mjs holds the per-level configuration, src/game/battle.mjs is the turn-resolution engine, src/game/stats.mjs holds the stat and damage formulas, src/game/data holds the type chart, move table, and species roster, and src/game/index.mjs builds and runs a battle.
