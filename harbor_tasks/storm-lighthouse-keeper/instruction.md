# Keep the harbor lights alive

The storm lighthouse game already lives under /app. Create /app/lighthouse-controller.mjs as a long-running Node.js ESM process with no command-line arguments. The replay field sends one observation JSON line on standard input, waits for exactly one action JSON line on standard output, applies it, and then reveals the next turn. Write diagnostics only to standard error.

Guide enough ships through every hidden voyage to finish with end_reason harbor_secure and meet the minimum_score shown in the observations. Future weather and arrivals are hidden until their turn, so actions must adapt to the current ships, fog, wind, lightning, currents, fuel, heat, horn, lens, and tower state. Every response must match /app/keeper-protocol/action.schema.json and copy the current turn_id unchanged.

The game rules are in /app/field-guide/storm-handbook.md, with stream shapes in /app/keeper-protocol and public material under /app/voyages and /app/examples. Leave /app/lighthouse, /app/tools, /app/keeper-protocol, /app/field-guide, /app/voyages, /app/examples, and /app/package.json unchanged. The public replay command is node /app/tools/replay-voyage.mjs /app/lighthouse-controller.mjs /app/voyages/practice.json.
