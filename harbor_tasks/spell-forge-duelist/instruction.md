Write solver files in /app for the Node.js 22 ESM spell-forge duel simulator under /app/src. Each solver is invoked against its own fresh seeded run with: node /app/solver.mjs <base_url>. Leave /app/src and /app/package.json unchanged.

You play a mage fighting a gauntlet of challengers one bout at a time, and you drive the run over the HTTP API: GET /state returns the mage, the current challenger, the full roster ahead, the rune catalogue, and the reaction table, and POST /action takes one action. An action is a JSON object whose type is forge or duel. A forge sets the spellbook you carry into the next bout, an ordered list of at most book_size spells where each spell is one base rune plus at most max_mods distinct modifier runes. A duel resolves the current bout automatically using the spellbook you last forged: the mage and challenger trade turns until one falls or the round cap is reached. Defeating a challenger advances to the next, tougher one, and between bouts the mage recovers a fraction of its maximum health. The run ends when the mage is defeated or the final challenger falls, and the score persists either way.

Combat couples element matching to reactions and a mana economy. Each challenger is weak to one element and resistant to another; a non-neutral spell that lands leaves an aura, and landing a different element on an aura triggers a reaction that bursts damage and can inflict burn, chill, or shock. Heavier base runes hit harder but cost more mana and sit on longer cooldowns, and each round the mage casts the first ready spell in book order it can afford, so ordering and mana pacing matter. The mechanics and scoring are documented in /app/docs, the rune catalogue, elemental reactions, and challenger model live in /app/src/game/data, and the action and state shapes are in /app/schemas. The action payload is:

```json
{
  "type": "forge",
  "book": [
    { "base": "frost_shard", "mods": [] },
    { "base": "flare", "mods": ["amplify"] }
  ]
}
```

The seeded run is already started when a solver is invoked, so read /state rather than starting a new game. Passing runs end with status complete.

Write two solvers, one per gauntlet, each reading /state to discover which level it is on. Implement /app/solver.mjs for level 1, an eight-bout gauntlet against warded challengers starting with 268 health, reaching a final score of at least 1750. Implement /app/solver2.mjs for level 2, a ten-bout gauntlet against the strongest archons, reaching at least 2760. Each solver is run on its own as node /app/solverN.mjs <base_url> against a fresh seeded run of its level.
