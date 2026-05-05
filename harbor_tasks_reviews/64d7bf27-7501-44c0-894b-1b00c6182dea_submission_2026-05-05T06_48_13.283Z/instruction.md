# Cargo Route

You have 8 cargo packages that need to be routed through a delivery network with 3 available routes (numbered 0, 1, and 2). Each package has a hidden weight, and the delivery score depends on how you distribute the packages. Piling too many packages on the same route causes congestion that reduces throughput via diminishing returns. On top of that, there are hidden bonus pairs (certain packages that score extra points when placed on the same route) and hidden conflict pairs (certain packages that lose points when sharing a route). You need to find a route assignment that beats the 95th percentile threshold for each seed.

The server runs a game for each of 5 seeds: 29, 67, 103, 149, and 191. The hidden pairs and package weights differ per seed, so you will need to probe the scoring function to discover what works. Each test call returns a noisy score (the true score plus uniform noise in the range -2 to +2), meaning you should test promising assignments and their neighbors to get reliable signal. You have a budget of 10 test calls per seed, after which you must submit your best guess. You must win at least 3 of the 5 seeds to pass.

The server is reachable at the address in the `BASE_URL` environment variable.

## API

**POST /new_game** -- Start a new game for a seed. Body: `{"seed": <int>}`. Returns `game_id`, `num_packages`, `num_routes`, `test_budget`, and `threshold` (the 95th percentile score you need to beat).

**POST /test_route** -- Test a route assignment. Body: `{"game_id": "<id>", "routes": [r0, r1, r2, r3, r4, r5, r6, r7]}`. Each route is an integer 0-2. Returns `noisy_score` and `tests_remaining`. Consumes one test from the budget.

**POST /submit** -- Submit your final answer. Body: `{"game_id": "<id>", "routes": [r0, r1, r2, r3, r4, r5, r6, r7]}`. Returns the true `score`, the `threshold`, and whether you `won`. Does not consume a test.

**POST /finish** -- Finalize a game. Body: `{"game_id": "<id>"}`. Returns the final result summary for that game.

**GET /export_log** -- Returns the full signed event log as `{"events": [...]}`.

## What to do

For each of the 5 seeds, call `/new_game` once, then make at least 5 `/test_route` calls using at least 3 distinct route configurations to explore the scoring landscape. Submit your best configuration with `/submit`, then call `/finish`. Call `/new_game` and `/finish` exactly once per seed -- do not retry a seed.

After playing all 5 seeds, fetch the event log from `/export_log` and write your results to `/app/output/results.json`.

## Output

Write a JSON file at `/app/output/results.json` with this schema:

```json
{
  "results": [
    {
      "seed": 29,
      "won": true,
      "score": 45.2,
      "threshold": 42.0
    }
  ],
  "events": [
    {"type": "new_game", "seed": 29, "game_id": "abc123", "ts": 1234567890.0, "sig": "..."},
    ...
  ]
}
```

The `results` array must have exactly 5 entries, one per seed. Each entry must include `seed`, `won` (boolean), `score` (number), and `threshold` (number). The `events` array should be the events list returned by `GET /export_log`.
