Write solver files in /app for the Node.js 22 ESM tower-defense simulator under /app/src. A seeded run is initialized before the solver is invoked with: node /app/solver.mjs <base_url>. Leave /app/src and /app/package.json unchanged.

You defend a lane against waves of creeps one wave at a time. You drive the run over the HTTP API: GET /state returns your gold, lives, the build slots and any towers on them, the tower catalogue, and the composition of the next wave, and POST /action takes one build move. An action is a JSON object whose type is build, upgrade, sell, or start. A build places a tower of the given type on the empty slot at the given index, upgrade raises the tower on the given slot one level, sell removes the tower on the given slot for a partial refund, and start sends the next wave down the lane. The build action also reads a tower field naming the tower type; build, upgrade, and sell read the integer slot; start takes no other fields. When you start a wave it resolves with no further input: creeps march the lane while your towers fire, kills pay bounty gold, and any creep that reaches the end leaks and costs lives. The run ends when your lives reach zero or the final wave is cleared, and the score persists either way.

The depth is in matchups and economy: damage types and creep armor form a triangle where physical shreds light armor, explosive cracks heavy armor, and magic pierces shielded armor, towers differ in range, rate of fire, area splash, and slowing, a slot only covers the stretch of lane within a tower's range of it, and gold comes from bounties plus between-wave income with interest. The mechanics and scoring are documented in /app/docs, the damage chart, creep catalogue, and tower catalogue live under /app/src/game/data, and the action and state shapes are in /app/schemas. The action payload is:

```json
{
  "type": "build",
  "slot": 0,
  "tower": "arrow"
}
```

The seeded run is already started, so the solver should read /state rather than starting a new game. Passing runs end with status complete.

For this milestone, implement /app/solver.mjs for level 1, a twelve-wave defense on a six-slot lane. Build, upgrade, and match damage types well enough that the final score reported in /state is at least 1950.
