# Spread beneath the old forest

Play the frontier seasons under /app by adding /app/frontier-player.mjs. This ESM module is your colony and must export planSeason. The field calls it once with a complete campaign object and replays the returned plan. The same export must handle unseen campaigns with different patch graphs, roots, nutrients, hardness, weather, blight, turn counts, and score floors. Return the campaign_id from each deal and one ordered entry for every turn. The export may return the plan directly or as a promise.

A season is won only when its replay ends frontier_fruited. Keep the heartwood alive, hold a connected colony on every required root after the last weather event, stay within each turn's operation_limit, and clear minimum_score. The growth, reinforcement, fruiting, frost, blight, connectivity, and scoring rules are recorded in /app/field-guide/frontier-handbook.md. Campaign and plan shapes are under /app/schemas.

Practice forests are under /app/campaigns and the plan shape is shown in /app/examples. Check your colony by passing any practice file to node /app/tools/replay-frontier.mjs /app/frontier-player.mjs CAMPAIGN_PATH. Treat the supplied frontier engine, replay field, schemas, handbook, campaigns, examples, and /app/package.json as the game board and leave them as found.
