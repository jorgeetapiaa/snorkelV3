# Hold the burn line

The wildfire breakline game already lives under /app. Create /app/breakline-controller.mjs as a long-running Node.js ESM process with no command-line arguments. The replay field sends one observation JSON line on standard input, waits for exactly one action JSON line on standard output, applies it, and then reveals the next turn. Write diagnostics only to standard error.

Keep enough structures standing through every hidden burn-day to finish with end_reason fire_held and meet the minimum_score shown in the observations. Future wind, dryness, and ignitions stay hidden until their turn, so actions must adapt to the current cells, weather, water, heat, and line charges. Every response must match /app/incident-protocol/action.schema.json and copy the current turn_id unchanged. Example shape:

```json
{
  "type": "desk_action",
  "turn_id": "ridge-practice:0",
  "drop": {"cell": "canyon", "intensity": 2},
  "cut": {"cell": "meadow"},
  "crew": "cool_tank"
}
```

The game rules are in /app/field-guide/breakline-handbook.md, with stream shapes in /app/incident-protocol and public material under /app/burn-days and /app/examples. Leave /app/emberline, /app/tools, /app/incident-protocol, /app/field-guide, /app/burn-days, /app/examples, and /app/package.json unchanged. The public replay command is node /app/tools/replay-incident.mjs /app/breakline-controller.mjs /app/burn-days/practice.json
