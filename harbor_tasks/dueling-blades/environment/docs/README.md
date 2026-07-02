# Dueling Blades Simulator

This repository contains a small HTTP simulator for a deterministic fencing gauntlet. A squad of fencers duels a sequence of opponents one bout at a time. Each exchange the active fencer either lunges with one of its blade actions, parries in a chosen stance to recover composure and read the incoming blade, or switches to another squad member, and the opponent responds with its own choice.

Combat couples a composure economy to initiative: heavier blade actions cost more composure, parrying restores it, and a fencer's current composure raises its effective tempo, so who strikes first can swing with the composure pool. A small line-versus-stance triangle decides damage multipliers, a fencer's signature line adds a style bonus, and a parry that correctly reads the opponent's line negates the touch and earns a riposte.

The simulator is deterministic for a given level, seed, and sequence of actions: every accuracy check, damage roll, and critical hit is keyed to its position in the bout rather than drawn from a consumed stream. A run is driven over the HTTP API. Runtime logs are diagnostic and the HTTP responses are the authoritative state.

The source under src/ is organised as follows: src/server.mjs is the HTTP layer, src/game/levels.mjs holds the per-level configuration, src/game/combat.mjs is the exchange-resolution engine, src/game/stats.mjs holds the stat, composure, and damage formulas, src/game/data holds the line-versus-stance chart, blade catalogue, and fencer roster, and src/game/index.mjs builds and runs a gauntlet.
