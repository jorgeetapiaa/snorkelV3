# Clear every clockwork timetable

The deterministic railway game already lives under /app. Create /app/signal-policy.ts as a TypeScript ESM policy module that exports a function named dispatchTick. Before each clock tick the replay field calls that function with the current railway observation and expects one dispatch object matching /app/schemas/dispatch.schema.json.

Play every hidden campaign to end_reason timetable_cleared and meet the minimum_score shown in its observation. Every train must leave the railway before max_ticks without entering a closed or occupied block, colliding with another train, requesting conflicting junction settings, or exceeding switch_change_budget. Trains advance simultaneously when their ids appear in the dispatch clear array.

Movement, junction, deadline, and scoring rules are in /app/field-guide/signalmaster-handbook.md. The observation shape is in /app/schemas, with a public campaign and dispatch under /app/campaigns and /app/examples. Leave /app/railway, /app/tools, /app/field-guide, /app/schemas, /app/campaigns, /app/examples, and /app/package.json unchanged. The public replay command is node --experimental-strip-types /app/tools/replay-railway.ts /app/signal-policy.ts /app/campaigns/practice.json.
