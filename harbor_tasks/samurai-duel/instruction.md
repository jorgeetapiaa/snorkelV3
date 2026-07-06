Write solver files in /app for the Node.js 22 ESM samurai duel combat simulator under /app/src. Each solver is invoked against its own fresh seeded run with: node /app/solver.mjs <base_url>. Leave /app/src and /app/package.json unchanged.

You lead a dojo of duelists through a gauntlet of ranked challengers, one duel at a time, and drive the run over the HTTP API: GET /state returns your dojo and the current challenger with their schools, current stances, levels, stats, ki, and forms, and POST /action takes one turn. An action is a JSON object whose type is strike, guard, breathe, or switch. A strike uses the active duelist's form at the given integer index, a guard holds a guard in the stance at the given index, a breathe recovers ki and ignores the index, and a switch makes the dojo member at the given index active. Each turn the challenger also acts, the higher effective tempo going first, and defeating a challenger advances to the next, tougher one. Between duels the surviving dojo recovers vitality, refills ki, and resets stance. When your active duelist is defeated you must send a switch action to bring in a replacement before doing anything else. The run ends when your whole dojo is defeated or the final challenger is beaten, and the score persists either way.

Combat turns on stance reads coupled to a ki economy and initiative: the three stances form a triangle where a strike from the stance that beats the defender's committed stance lands hardest, guarding in the stance that beats an incoming strike parries it and grants an immediate riposte, a strike thrown without enough ki lands rushed for half damage, and current ki raises effective tempo. Damage also carries a school style bonus when a form's stance matches the duelist's school. The mechanics and scoring are documented in /app/docs, the stance triangle, form catalogue, and duelist roster live under /app/src/game/data, and the action and state shapes are in /app/schemas. The action payload is:

```json
{
  "type": "strike",
  "index": 0
}
```

The seeded run is already started when a solver is invoked, so read /state rather than starting a new game. Passing runs end with status complete.

Write two solvers, one per level, each reading /state to discover which level it is on. Implement /app/solver.mjs for level 1, an eight-challenger gauntlet fought with a dojo of three, reaching a final score of at least 4650. Implement /app/solver2.mjs for level 2, a twelve-challenger gauntlet fought with a dojo of four against tougher challengers, reaching at least 9750. Each solver is run on its own as node /app/solverN.mjs <base_url> against a fresh seeded run of its level.
