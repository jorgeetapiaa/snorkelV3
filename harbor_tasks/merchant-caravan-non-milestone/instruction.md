The caravan trading game already lives under /app. Its markets, roads, replay checker, and manuals are read-only, and you are not building or changing them. Your job is to play every scenario the game deals you: guide the caravan from the origin to the destination, trade along the way, and finish with empty cargo and enough gold.

Write a player at /app/bin/caravan-plan. The game invokes it as /app/bin/caravan-plan SCENARIO_PATH ITINERARY_PATH. That process reads the dealt scenario from the first path and writes your move list to the second path. Across every hidden market the move list must stay legal when the game replays it, travel at most max_legs times, never revisit a town, liquidate cargo at the destination, and finish with at least minimum_final_coins.

How markets, roads, and travel work is described in /app/trading-manual/route-rules.md. Scenario and move shapes are in /app/trading-manual/scenario.schema.json and /app/trading-manual/itinerary.schema.json. Moves replay in array order, and each object may use only the keys in its matching schema. A finished run has this shape:

```json
{
  "schema_version": 1,
  "scenario_id": "example-id",
  "transactions": [
    {"action": "buy", "town": "Origin", "good": "linen", "quantity": 4},
    {"action": "travel", "from": "Origin", "to": "Market", "toll_paid": 3},
    {"action": "sell", "town": "Market", "good": "linen", "quantity": 4}
  ],
  "summary": {
    "final_town": "Market",
    "legs_used": 1,
    "final_coins": 37
  }
}
```

The summary fields must exactly match the final town, legs used, and coin balance when the game replays the transactions in order. Practice on the public market at /app/market-data/delta-crossing.json and the example run under /app/examples. The game checks a run with /app/bin/replay-caravan. Leave /app/caravan_rules, /app/trading-manual, /app/market-data, /app/examples, and /app/bin/replay-caravan unchanged.
