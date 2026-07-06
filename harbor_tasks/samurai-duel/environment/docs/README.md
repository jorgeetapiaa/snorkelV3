# Samurai Duel Simulator

This repository contains a small HTTP simulator for a deterministic dueling gauntlet. A dojo of duelists faces a sequence of ranked challengers one duel at a time. Each turn the active duelist either strikes from a stance, guards in a stance, breathes to recover ki, or the dojo switches in another member, and the challenger answers with its own move. Stance matchups, a ki economy, initiative, clean parries with a riposte, and switching all follow fixed rules.

The simulator is deterministic for a given level, seed, and sequence of actions: every accuracy check, damage roll, critical hit, and parry is keyed to its position in the duel rather than drawn from a consumed stream, so a run is fully reproducible and a planner can replay any sequence of actions from the seed alone without drift. A run is driven over the HTTP API. Runtime logs are diagnostic and the HTTP responses are the authoritative state.

The source under src/ is organised as follows: src/server.mjs is the HTTP layer, src/game/levels.mjs holds the per-level configuration, src/game/combat.mjs is the turn-resolution engine, src/game/stats.mjs holds the stat, tempo, and damage formulas, src/game/data holds the stance triangle, the form catalogue, and the duelist roster, and src/game/index.mjs builds and runs a duel gauntlet.
