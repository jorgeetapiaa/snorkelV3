Write solver files in /app for the Node.js 22 ESM deckbuilding card gauntlet simulator under /app/src. Each solver is invoked against its own fresh seeded run with: node /app/solver.mjs <base_url>. Leave /app/src and /app/package.json unchanged.

You control a single hero with a deck of cards fighting a sequence of enemies one fight at a time, and you drive the run over the HTTP API: GET /state returns the current phase, the hero, the deck and hand, and the enemy, and POST /action takes one action. Each fight is a turn-based duel. On your turn you draw a hand, spend energy to play cards, and then end the turn, after which the enemy acts on the intent that was already shown to you. An action is a JSON object whose type is play, end, pick, or skip. In the combat phase a play uses the hand card at the given integer index and an end finishes your turn and lets the enemy act; in the reward phase after a cleared fight a pick adds the offered card at the given index to your deck and a skip declines all three offers to keep your deck lean. The run ends when the hero dies or the final enemy is defeated, and the score persists either way.

Cards deal damage, gain block, apply poison, apply weak or vulnerable, grant strength or dexterity, gain energy, or draw more cards, and each costs energy that refills every turn. Block absorbs damage before life and clears at the start of your turn, attack damage scales with strength and is cut by weak and amplified by vulnerable, poison ticks down each turn, and powers stay in play for the rest of a fight. Between fights the hero recovers some life and the deck only grows through the cards you draft, so the run is shaped by which offers you keep and which you skip. The mechanics and scoring are documented in /app/docs, the card catalogue and the enemy and offer generation live in /app/src/game/data, and the action and state shapes are in /app/schemas. The action payload is:

```json
{
  "type": "play",
  "index": 0
}
```

The seeded run is already started when a solver is invoked, so read /state rather than starting a new game. Passing runs end with status complete.

Write two solvers, one per level, each reading /state to discover which level it is on. Implement /app/solver.mjs for level 1, a twelve-fight gauntlet, reaching a final score of at least 2340. Implement /app/solver2.mjs for level 2, a sixteen-fight gauntlet against stronger enemies, reaching at least 3920. Each solver is run on its own as node /app/solverN.mjs <base_url> against a fresh seeded run of its level.
