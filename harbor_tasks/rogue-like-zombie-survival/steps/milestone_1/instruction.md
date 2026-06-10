Write solver files in /app for the Node.js 24 ESM rogue-like zombie-survival arena simulator under /app/src. A seeded run is initialized before the solver is invoked with: node /app/solver.mjs <base_url>. Leave /app/src and /app/package.json unchanged.

The player stands at the centre of a circular arena and cannot move; it automatically rotates to face the closest zombie and attacks it. Zombies spawn around the arena edge and stream inward to kill the player. You drive the run one wave at a time over the HTTP API: GET /state inspects the current run, POST /wave fights the next wave, and after each cleared wave the state carries three augment offers from which POST /augment keeps exactly one. The run ends when the player dies or the final wave is cleared, and the score persists either way. The mechanics, augment catalogue, and scoring are described in /app/docs, and the per-level configuration lives in /app/src/game/levels.mjs.

The augment choice payload is:

```json
{
  "choice": 0
}
```

where choice is 0, 1, or 2 and indexes the pending_offers array from the most recent state. The seeded run is already started, so the solver should read /state rather than starting a new game.

For this milestone, implement /app/solver.mjs for level 1, a fourteen-wave run. Choose augments well enough that the player survives deep into the run and the final score reported in /state is at least 10000.
