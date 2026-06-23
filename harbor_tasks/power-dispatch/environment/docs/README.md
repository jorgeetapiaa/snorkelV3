# Power Dispatch Simulator

This repository contains a small HTTP simulator for a single-day economic dispatch problem. A run exposes a seeded electricity grid: an hourly demand curve over a fixed horizon and a fleet of generators, each with a capacity, a marginal cost, a ramp-up limit, and a starting output. Renewable generators also publish an hourly availability ceiling.

The operator submits one dispatch schedule giving the hourly megawatt output of every generator for the whole horizon. The server scores the schedule against demand and returns the economics. The simulator is deterministic for a given level and seed. Runtime state is held in memory by the server process and logs are written under the configured runtime directory.

The source under src/ is organised as follows: src/server.mjs is the HTTP layer, src/game/levels.mjs builds the per-level grid, demand curve, and renewable availability from the seed, src/game/scoring.mjs evaluates a schedule, src/game/validate.mjs enforces the dispatch constraints, and src/game/index.mjs ties a run together.
