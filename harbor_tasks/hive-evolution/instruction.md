Write solver files in /app for the Node.js 22 ESM hive-evolution survival simulator under /app/src. Each solver is invoked against its own fresh seeded run with: node /app/solver.mjs <base_url>. Leave /app/src and /app/package.json unchanged.

You command an insect swarm defending against a gauntlet of enemy waves, and you drive the run over the HTTP API: GET /state returns the swarm, its mutation points and larvae, the current wave, the full roster ahead, the trait menu, and the caste catalogue, and POST /action takes one action. An action is a JSON object whose type is mutate, assign, or advance. A mutate spends mutation points to raise a trait, an assign spends larvae to add units to a caste, and an advance fights the current wave, which resolves automatically. Clearing a wave earns score and hands you more mutation points and larvae to spend before the next wave; being overrun ends the run. The score persists either way.

The swarm is shaped by two intertwined systems. Mutations live in three branches, carapace, venom, and speed, each a path of three tiers, and once you take a deep tier in one branch the deep tiers of the others lock, so a hive commits to one specialization and only dips into the rest; raising the same trait repeatedly costs more each level, so spreading pays off. Castes divide the swarm into workers that fuel the mutation economy, soldiers that fight and shield the colony, and queens that sustain and grow it, and a swarm that lets any caste fall behind will falter. Enemy waves come as brutes, hordes, and armored masses that each punish a different weakness. The mechanics and scoring are documented in /app/docs, the trait tree, caste catalogue, and enemy model live in /app/src/game/data, and the action and state shapes are in /app/schemas. The action payload is:

```json
{
  "type": "mutate",
  "trait": "toxin",
  "levels": 2
}
```

The seeded run is already started when a solver is invoked, so read /state rather than starting a new game. Passing runs end with status complete.

Write two solvers, one per campaign, each reading /state to discover which level it is on. Implement /app/solver.mjs for level 1, a twelve-wave campaign, reaching a final score of at least 2780. Implement /app/solver2.mjs for level 2, a sixteen-wave campaign against a fiercer tide, reaching at least 5100. Each solver is run on its own as node /app/solverN.mjs <base_url> against a fresh seeded run of its level.
