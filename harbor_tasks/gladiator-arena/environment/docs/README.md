# Gladiator Arena Simulator

This repository contains a small HTTP simulator for a deterministic gladiator combat gauntlet. A troupe of gladiators fights a sequence of opponents one bout at a time. Each turn the active gladiator either throws one of its techniques, braces to recover stamina and guard, or switches to another troupe member, and the opponent responds with its own choice.

Combat couples a stamina economy to initiative: heavier techniques cost more stamina, bracing restores it, and a fighter's current stamina raises its effective speed, so who strikes first can swing with the stamina pool. A small weapon-versus-armor triangle decides damage multipliers, and a gladiator's signature weapon adds a style bonus.

The simulator is deterministic for a given level, seed, and sequence of actions: every accuracy check, damage roll, and critical hit is keyed to its position in the bout rather than drawn from a consumed stream. A run is driven over the HTTP API. Runtime logs are diagnostic and the HTTP responses are the authoritative state.

The source under src/ is organised as follows: src/server.mjs is the HTTP layer, src/game/levels.mjs holds the per-level configuration, src/game/combat.mjs is the turn-resolution engine, src/game/stats.mjs holds the stat, stamina, and damage formulas, src/game/data holds the weapon-armor chart, technique catalogue, and gladiator roster, and src/game/index.mjs builds and runs a gauntlet.
