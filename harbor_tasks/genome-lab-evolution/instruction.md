Write solver files in /app for the Node.js 22 ESM genome-lab evolution simulator under /app/src. Each solver is invoked against its own fresh seeded run with: node /app/solver.mjs <base_url>. Leave /app/src and /app/package.json unchanged.

You steer a lab culture through a fixed sequence of environmental trials across generations, and you drive the run over the HTTP API: GET /state returns the culture, its research points and nutrients, culture viability, the current trial, the full roster ahead, the gene menu, and the role catalogue, and POST /action takes one action. An action is a JSON object whose type is splice, culture, or advance. A splice spends research points to raise a gene, a culture spends nutrients to add organisms to a role, and an advance runs the current trial, which resolves automatically. Surviving a trial earns score and hands you more research points and nutrients to spend before the next generation; losing culture viability or being overrun ends the run. The score persists either way.

The culture is shaped by two intertwined systems. Genes live in three lineages, thermophile, predator, and pathogen, each a path of three tiers, and once you splice a deep gene in one lineage the deep genes of the others lock, so the culture commits to one specialization and only dips into the rest at half strength; raising the same gene repeatedly costs more each level, so spreading pays off, and tier-three genes carry trade-offs that weaken other combat stats. Roles divide the culture into collectors that fuel the research economy, defenders that fight and form the front line, and curators that spawn defenders mid-trial, buff offense, and hold diversity that staves off inbreeding depression once a lineage is committed. Culture viability is a single protected pool the run cannot survive without, and it recovers some health between trials. Stored nutrients decay each generation and a storage cap discards surplus, so hoarding them is wasteful. Trials come as heat, predator, and pathogen events that each punish a different weakness. The mechanics and scoring are documented in /app/docs, the gene tree, role catalogue, and trial model live in /app/src/game/data, and the action and state shapes are in /app/schemas. The action payload is:

```json
{
  "type": "splice",
  "gene": "antigens",
  "levels": 2
}
```

The seeded run is already started when a solver is invoked, so read /state rather than starting a new game. Passing runs end with status complete.

Write two solvers, one per level, each reading /state to discover which level it is on. Implement /app/solver.mjs for level 1, a twelve-generation run, reaching a final score of at least 2780. Implement /app/solver2.mjs for level 2, a sixteen-generation gauntlet against harsher trials, reaching at least 5100. Each solver is run on its own as node /app/solverN.mjs <base_url> against a fresh seeded run of its level.
