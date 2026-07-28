# Caravan captain's almanac

Each campaign is a directed map of towns, local markets, starting coins, cargo capacity, and a destination. A caravan begins at its origin with an empty hold.

## Trading and market impact

Each good has a positive integer weight. A town may quote an ask, a bid, both, or neither for a good, and each quote also carries an impact value. Ask is the base per-unit price paid when buying. Bid is the base per-unit price gained when selling. A null ask means the town does not sell that good, and a null bid means it does not buy that good.

Markets react to volume within a single visit. The impact value is how much each successive unit moves the price. Counting the units of one good you have already traded at the town this visit, the next unit bought costs ask plus impact times that count, and the next unit sold pays bid minus impact times that count. Buying more of a good this visit therefore costs more per unit, and selling more pays less per unit. A town refuses a sale once the per-unit price would fall to zero or below. These per-good tallies start fresh each time the caravan arrives in a town.

Trades use whole positive quantities. A purchase cannot spend more coins than the caravan owns or raise total cargo weight above cargo_capacity. A sale cannot exceed the quantity aboard.

## Travel and victory

Roads are directed. A travel move must leave the current town on a listed road and pay a toll. The toll is the road's listed toll plus toll_weight_step times the total weight of cargo aboard at the moment of travel, so a heavier caravan pays more to cross. No town, including the origin, may be visited twice. Each road uses one leg, and the season allows at most max_legs legs.

A campaign is won at destination with an empty hold and at least minimum_final_coins. Cargo has no value until sold.

## Captain commands

Use /app/bin/caravan campaigns to see every contract and its current result. Use /app/bin/caravan show CAMPAIGN to inspect the current town, market with impact values, outgoing roads with their effective tolls, current cargo, per-good trade tallies for this visit, and target.

Trading commands are /app/bin/caravan buy CAMPAIGN GOOD QUANTITY and /app/bin/caravan sell CAMPAIGN GOOD QUANTITY. Travel with /app/bin/caravan travel CAMPAIGN DESTINATION. Town names containing spaces may be written normally after the campaign id. Use /app/bin/caravan reset CAMPAIGN to erase that campaign's moves and begin it again.

Every accepted move is appended to /app/save/journal.jsonl. The scoreboard replays that journal, so directly editing state cannot bypass the market, impact, road, toll, capacity, or coin rules.
