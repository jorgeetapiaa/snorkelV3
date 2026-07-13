# Keep the queen alive

Create /app/colony-policy.mjs as a Node.js ESM policy module for the deterministic colony replay field. It must export a function named selectTurn. The replay driver calls that function with a frozen observation before every decision and expects one turn object. The chamber, caste, raid, economy, and scoring details are recorded in /app/field-guide/burrow-almanac.md, with data shapes in /app/schemas and public campaigns in /app/campaigns/practice.json.

Each call must return exactly one legal turn object, for example:

```json
{
  "type": "dig",
  "chamber": "palisade",
  "levels": 1
}
```

The policy must complete every hidden trail and river campaign with end_reason colony_triumphant. Trail campaigns require at least 2650 points and river campaigns require at least 4850 points. A campaign is rejected if it exceeds 600 policy decisions. Decisions must come from the supplied tier, seed, roster, resources, and colony state so the same module handles unseen deterministic campaigns. Leave /app/colony, /app/tools/replay-field.mjs, /app/campaigns, and /app/package.json unchanged. The public replay command is node /app/tools/replay-field.mjs /app/colony-policy.mjs /app/campaigns/practice.json.
