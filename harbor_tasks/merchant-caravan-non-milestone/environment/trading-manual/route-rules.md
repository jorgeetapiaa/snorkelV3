# Caravan ledger rules

A scenario describes a directed road network, local markets, starting capital, cargo capacity, and a destination. The caravan begins at origin with starting_coins, an empty hold, and no visited towns other than the origin.

## Market entries

Each good has a positive integer weight. A town may quote an ask, a bid, both, or neither for a good. Ask is the per-unit price paid by the caravan when buying. Bid is the per-unit price received by the caravan when selling. A null ask means the town does not sell that good, and a null bid means it does not buy that good.

Market supply and demand are unlimited. Purchases use whole positive quantities, cannot spend more coins than the ledger holds, and cannot raise total cargo weight above cargo_capacity. Sales use whole positive quantities and cannot exceed the quantity aboard.

## Roads and completion

Roads are directed. A travel transaction must depart from the current town, name a listed destination, and pay the road's exact toll from the coin ledger. A town, including the origin, may occur only once in a route. Each travel counts as one leg, and the total cannot exceed max_legs.

A completed itinerary ends at destination with every cargo quantity equal to zero. Its final coin balance must be at least minimum_final_coins. Cargo has no value until sold.

## Files

scenario.schema.json defines every scenario field. itinerary.schema.json defines the closed output object and the three transaction variants. The public delta-crossing files show one replayable ledger, while /app/bin/replay-caravan reports the computed summary for any matching pair of JSON files.
