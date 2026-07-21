# Raise the next flight

Create /app/hatchery-policy.mjs as a Node.js ESM policy module for the deterministic dragon hatchery game. It must export functions named chooseCare and chooseResponse. Each game day the replay field calls chooseCare with a frozen morning observation, applies that care plan, then calls chooseResponse with a frozen crisis observation. Each call must return one matching action object.

Keep every dragon alive, hatch at least the campaign target, and clear its score floor. Care plans must assign every living dragon exactly once while respecting food, staff, and pen capacity. Crisis responses must use the current event and available supplies. Decisions must derive from the supplied day, weather, roster, eggs, stores, and hatchery state so the same policy handles unseen campaigns.

Rules and action shapes are in /app/keeper-guide and /app/schemas. A public campaign is in /app/campaigns/practice.json. Leave /app/hatchery, /app/tools/replay-hatchery.mjs, /app/keeper-guide, /app/schemas, /app/campaigns, and /app/package.json unchanged. The public replay command is node /app/tools/replay-hatchery.mjs /app/hatchery-policy.mjs /app/campaigns/practice.json.
