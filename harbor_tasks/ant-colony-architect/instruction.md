Write solver files in /app for the Node.js 22 ESM ant-colony survival simulator under /app/src. Each solver is invoked against its own fresh seeded run with: node /app/solver.mjs <base_url>. Leave /app/src and /app/package.json unchanged.

You architect an ant colony that defends its queen against a gauntlet of enemy raids, and you drive the run over the HTTP API: GET /state returns the colony, its forage and food, the queen's health, the current raid, the full roster ahead, the chamber menu, and the caste catalogue, and POST /action takes one action. An action is a JSON object whose type is dig, brood, or advance. A dig spends forage to deepen a chamber, a brood spends food to add units to a caste, and an advance fights the current raid, which resolves automatically. Repelling a raid earns score and hands you more forage and food to spend before the next raid; losing the queen or being overrun ends the run. The score persists either way.

The colony is shaped by two intertwined systems. Chambers live in three galleries, fortress, chemical, and network, each a path of three depths, and once you dig a deep chamber in one gallery the deep chambers of the others seal, so a colony commits to one specialization and only dips into the rest; digging the same chamber repeatedly costs more each level, so spreading pays off. Castes divide the colony into foragers that fuel the forage and food economy, soldiers that fight and form the front line, and majors that spawn soldiers mid-battle, buff the colony, and shield the queen. The queen is a single protected unit with her own health that the run cannot survive without, and she recovers some health between raids. Food does not keep well: stored food spoils each raid and a granary cap discards any surplus, so hoarding it is wasteful. Enemy raids come as beetles, swarms, and termites that each punish a different weakness. The mechanics and scoring are documented in /app/docs, the chamber tree, caste catalogue, and raid model live in /app/src/game/data, and the action and state shapes are in /app/schemas. The action payload is:

```json
{
  "type": "dig",
  "chamber": "formic",
  "levels": 2
}
```

The seeded run is already started when a solver is invoked, so read /state rather than starting a new game. Passing runs end with status complete.

Write two solvers, one per level, each reading /state to discover which level it is on. Implement /app/solver.mjs for level 1, a twelve-raid run, reaching a final score of at least 2780. Implement /app/solver2.mjs for level 2, a sixteen-raid run against fiercer raids, reaching at least 5100. Each solver is run on its own as node /app/solverN.mjs <base_url> against a fresh seeded run of its level.
