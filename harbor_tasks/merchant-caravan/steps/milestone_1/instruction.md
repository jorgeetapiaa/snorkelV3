Write solver files in /app for the Node.js 22 ESM merchant caravan trading simulator under /app/src. A seeded run is initialized before the solver is invoked with: node /app/solver.mjs <base_url>. Leave /app/src and /app/package.json unchanged.

You run a trading caravan along a fixed circuit of towns, one stop at a time, and drive the run over the HTTP API: GET /state returns the caravan, the current town's market, a preview of the next town, and the goods and town references, and POST /action takes one action. An action is a JSON object whose type is buy, sell, upgrade, or travel. A buy or sell trades an integer quantity of a good at the current town's quoted price, an upgrade of kind guard or wagon spends gold to improve raid protection or add cargo capacity, and a travel journeys to the next stop. Traveling away from the final stop ends the run, and the score is the gold you finish with, so cargo left unsold at the end is worth nothing.

Prices come from supply and demand: a town's own produce is cheap there and the goods it demands are dear there, and each town's quotes also swing within a per-good volatility band, so profit comes from carrying goods from where they are cheap to where they are dear. Buying and immediately reselling in one town always loses money because the buy quote sits above the sell quote. Cargo is limited by weight, perishable goods lose a fraction on every journey, and each journey can bring a raid that steals cargo unless guards are hired or a toll charged on the cargo weight carried. The mechanics and scoring are documented in /app/docs, the goods, town map, and hazard model live in /app/src/game/data, and the action and state shapes are in /app/schemas. The action payload is:

```json
{
  "type": "buy",
  "good": "silk",
  "qty": 4
}
```

The seeded run is already started, so the solver should read /state rather than starting a new game. Passing runs end with status complete.

For this milestone, implement /app/solver.mjs for level 1, an eight-stop circuit that starts with 500 gold. Trade well enough using town matchups, cargo capacity, and timing that the final score reported in /state is at least 1300.
