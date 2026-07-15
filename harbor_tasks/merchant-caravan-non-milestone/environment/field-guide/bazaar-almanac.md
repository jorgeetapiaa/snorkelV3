# Bazaar season rules

A season is a directed map of towns, local markets, starting coins, cargo capacity, and a destination. The caravan begins at origin with starting_coins, an empty hold, and the origin marked as visited.

## Trading

Each good has a positive integer weight. A town may quote an ask, a bid, both, or neither for a good. Ask is the per-unit price paid when buying. Bid is the per-unit price gained when selling. A null ask means the town does not sell that good, and a null bid means it does not buy that good.

Supply and demand are unlimited. Moves use whole positive quantities. A buy cannot spend more coins than the caravan owns or raise total cargo weight above cargo_capacity. A sell cannot exceed the quantity aboard.

## Travel and victory

Roads are directed. A travel move must leave the current town on a listed road and pay its exact toll. No town, including the origin, may be visited twice. Each road uses one leg, and the season allows at most max_legs legs.

A winning itinerary reaches destination, carries no cargo, and has at least minimum_final_coins. Cargo has no value until sold. The summary must report the final town, number of roads used, and coins remaining after all moves.

The JSON shapes are in /app/schemas. The public season and example itinerary show a complete winning replay. Run /app/tools/replay-bazaar with the season path and itinerary path to check a game locally.
