# Win the hidden bazaar seasons

The caravan game under /app deals a complete bazaar season to your player. Create /app/caravan-player.mjs as a Node.js ESM program that reads one season JSON object from standard input and writes one itinerary JSON object to standard output. Write no other output to standard output.

Win every hidden season by reaching its destination with no cargo and at least minimum_final_coins. Every buy, sell, and travel move must be legal, the caravan may use no more than max_legs roads, and it may not visit a town twice. The itinerary summary must exactly match the final state produced by replaying its moves.

The game rules are in /app/field-guide/bazaar-almanac.md, and the season and itinerary shapes are in /app/schemas. A public season and successful replay are under /app/campaigns and /app/examples. You can check a run with /app/tools/replay-bazaar. Leave those game assets and /app/bazaar-engine unchanged.
