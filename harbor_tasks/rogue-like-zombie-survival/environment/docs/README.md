# Rogue-like Zombie Survival Simulator

This repository contains a small HTTP simulator for a deterministic rogue-like zombie survival arena. A single player stands at the centre of a circular arena and cannot move, but rotates to face and auto-attack the nearest zombie. Waves of zombies spawn around the arena edge and stream inward. After each cleared wave the arena offers three random augments and the player keeps exactly one.

The simulator is deterministic for a given level, seed, and sequence of augment choices. A run is driven one wave at a time over the HTTP API. Runtime logs are diagnostic; the HTTP responses are the authoritative state.

The source under src/ is organised as follows: src/server.mjs is the HTTP layer, src/game/levels.mjs holds the per-level configuration, src/game/sim.mjs is the fixed-time-step combat engine, src/game/augments.mjs is the augment catalogue and offer draw, and src/game/index.mjs wires a run together.
