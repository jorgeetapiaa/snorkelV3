I need a solver for a little trading-card gauntlet simulator. It's a Node 22 ESM HTTP server living under /app/src, and you write /app/solver.mjs to play it. Your solver is launched against its own fresh seeded run as node /app/solver.mjs <base_url>. Leave /app/src and /app/package.json exactly as they are.

A run has two phases and you drive both over the HTTP API. GET /state gives you the current state and POST /action takes one action. First comes deck construction: the state hands you a seeded card pool and a deck rule, and you add and remove cards until the deck is legal, then lock it. A legal deck has exactly the required size, at least the minimum number of creatures, and no more than the allowed copies of any single card, using only cards from the pool. Locking an illegal deck is rejected. Once locked you play the gauntlet with that fixed deck: a series of duels against AI opponents where each turn you gain mana, draw, play cards, attack, and end your turn, and the opponent answers on its own turn. Win a duel to move on to the next, tougher one.

Actions carry a type. During construction it's add or remove with an index, or lock. During a duel it's play with a hand index and an optional target, attack with a board index and a target, or end. A target is either the string "face" for the enemy hero or an integer board index for a creature. One action looks like:

```json
{
  "type": "play",
  "index": 0,
  "target": "face"
}
```

The full rules and the scoring are documented in /app/docs, the card catalogue is under /app/src/game/data, and the action and state shapes are in /app/schemas. The seeded run is already started when your solver launches, so read /state rather than starting a new game. Get through enough of the gauntlet to finish with a score of at least 650. A passing run ends with status complete.
