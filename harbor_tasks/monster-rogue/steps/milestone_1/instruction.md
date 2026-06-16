Write solver files in /app for the Node.js 24 ESM rogue-like monster battle simulator under /app/src. A seeded run is initialized before the solver is invoked with: node /app/solver.mjs <base_url>. Leave /app/src and /app/package.json unchanged.

You control a party of monsters fighting a gauntlet of enemy monsters one wave at a time. You drive the run over the HTTP API: GET /state returns the full party and the current enemy with their types, levels, stats, and moves, and POST /action takes one turn. An action is a JSON object with a type of either move or switch and an integer index, for example use the active party member's move at that index, or switch the party member at that index into battle. Each turn the enemy also acts, the faster battler going first, and defeating an enemy advances to the next, tougher one. Between waves the surviving party recovers some health. When your active party member faints you must send a switch action to bring in a replacement before doing anything else. The run ends when your whole party faints or the final enemy is defeated, and the score persists either way.

The battle follows standard turn-based rules: the eighteen-type effectiveness chart, same-type attack bonus, the physical and special split, accuracy, power points, and burn, poison, and paralysis. The mechanics and scoring are documented in /app/docs, and the type chart, move table, and species roster live under /app/src/game/data. The action payload is:

```json
{
  "type": "move",
  "index": 0
}
```

where index is between 0 and 5. The seeded run is already started, so read /state rather than starting a new game.

For this milestone, implement /app/solver.mjs for level 1, an eight-enemy gauntlet. Play well enough using type matchups and switching that the final score reported in /state is at least 3500.
