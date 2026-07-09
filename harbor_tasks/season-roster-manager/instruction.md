Write solver files in /app for the Node.js 22 ESM season roster manager simulator under /app/src. Each solver is invoked against its own fresh seeded run with: node /app/solver.mjs <base_url>. Leave /app/src and /app/package.json unchanged.

You manage a franchise through a fixed season of weekly opponents. You drive the run over the HTTP API: GET /state returns your roster, salary cap room, franchise budget, lineup cap, the waiver wire, and the upcoming opponent with its dominant play style, and POST /action takes one management move. An action is a JSON object whose type is sign, release, start, rest, scout, develop, or play. A sign adds the waiver player at the given index to your roster, a release cuts the roster player at the given index and refunds budget, a start puts a rested roster player into the starting lineup, a rest benches a starter and recovers fatigue, a scout rerolls the waiver wire for budget, a develop spends budget to raise your lineup cap, and a play resolves the current week. The sign, release, start, and rest actions read the integer index; scout, develop, and play ignore it. When you play a week the possession simulation runs with no further input, a loss drains fan support and can injure a starter, and then you get budget income and a fresh waiver wire for the next week. The season ends when fan support reaches zero or the final week is won, and the score persists either way.

Depth comes from salary-cap roster building, chemistry across conferences and position groups, a style triangle where offense beats tempo, tempo beats defense, and defense beats offense against each opponent dominant style, fatigue that weakens starters unless you rest them, injuries that sideline players after bad losses, and morale streaks that swing week-to-week income. The mechanics and scoring are documented in /app/docs, the player pool and chemistry tables live under /app/src/game/data, and the action and state shapes are in /app/schemas. The action payload is:

```json
{
  "type": "sign",
  "index": 0
}
```

The seeded run is already started when a solver is invoked, so read /state rather than starting a new game. Passing runs end with status complete.

Write two solvers, one per league, each reading /state to discover which level it is on. Implement /app/solver.mjs for level 1, a twelve-week Development League season, reaching a final score of at least 1460. Implement /app/solver2.mjs for level 2, a sixteen-week Premier Circuit season against tougher opponents, reaching at least 1750. Each solver is run on its own as node /app/solverN.mjs <base_url> against a fresh seeded run of its level.
