Write solver files in /app for the Node.js 22 ESM auto-battler simulator under /app/src. A seeded run is initialized before the solver is invoked with: node /app/solver.mjs <base_url>. Leave /app/src and /app/package.json unchanged.

You build a squad and fight a gauntlet of enemy squads one round at a time. You drive the run over the HTTP API: GET /state returns your gold, life, level, the current shop offers, your owned units, and the enemy squad for the current round, and POST /action takes one planning move. An action is a JSON object whose type is buy, sell, field, bench, roll, xp, or end. A buy purchases the shop unit at the given index onto your bench, sell removes the owned unit at the given index for a refund, field moves a benched unit at the given index onto the board, bench moves a fielded unit at the given index back off the board, roll rerolls the shop for gold, xp buys experience to raise your level, and end locks your board and fights the round. The buy, sell, field, and bench actions read the integer index; roll, xp, and end ignore it. When you end a round the board auto-fights with no further input, a defeat removes life, and then you get income and a fresh shop for the next round. The run ends when your life reaches zero or the final round is resolved, and the score persists either way.

The depth is in the draft and the economy: three copies of the same unit at the same star fuse into a stronger star, each unit carries an origin and a class trait whose synergies reward fielding enough of a kind, units have front or back roles that decide who gets hit first, your level caps how many units you may field and tilts the shop toward stronger units, and income carries interest and win or loss streak bonuses. The mechanics and scoring are documented in /app/docs, the unit roster and trait table live under /app/src/game/data, and the action and state shapes are in /app/schemas. The action payload is:

```json
{
  "type": "buy",
  "index": 0
}
```

The seeded run is already started: before your solver runs, the harness calls POST /new_game once with a hidden seed that you cannot see or choose, so the solver should read /state rather than starting a new game. Calling /new_game yourself returns a conflict against the active run and never reseeds it to a seed of your choosing, so your solver must play whatever hidden seed it is handed. Passing runs end with status complete.

For this milestone, implement /app/solver.mjs for level 1, a twelve-round gauntlet starting at board level 2. Draft, level, and field well enough that the final score reported in /state is at least 1500.
