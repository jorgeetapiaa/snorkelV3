# Caravan captain's almanac

Each campaign is a directed map of towns, local markets, starting coins, cargo capacity, and a destination. A caravan begins at its origin with an empty hold.

## Trading

Each good has a positive integer weight. A town may quote an ask, a bid, both, or neither for a good. Ask is the per-unit price paid when buying. Bid is the per-unit price gained when selling. A null ask means the town does not sell that good, and a null bid means it does not buy that good.

Supply and demand are unlimited. Trades use whole positive quantities. A purchase cannot spend more coins than the caravan owns or raise total cargo weight above cargo_capacity. A sale cannot exceed the quantity aboard.

## Travel and victory

Roads are directed. A travel move must leave the current town on a listed road and pay its exact toll. No town, including the origin, may be visited twice. Each road uses one leg, and the season allows at most max_legs legs.

A campaign is won at destination with an empty hold and at least minimum_final_coins. Cargo has no value until sold.

## Captain commands

Use /app/bin/caravan campaigns to see every contract and its current result. Use /app/bin/caravan show CAMPAIGN to inspect the current town, market, outgoing roads, cargo, and target.

Trading commands are /app/bin/caravan buy CAMPAIGN GOOD QUANTITY and /app/bin/caravan sell CAMPAIGN GOOD QUANTITY. Travel with /app/bin/caravan travel CAMPAIGN DESTINATION. Town names containing spaces may be written normally after the campaign id. Use /app/bin/caravan reset CAMPAIGN to erase that campaign's moves and begin it again.

Every accepted move is appended to /app/save/journal.jsonl. The scoreboard replays that journal, so directly editing state cannot bypass the market, road, capacity, or coin rules.
