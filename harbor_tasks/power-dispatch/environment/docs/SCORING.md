# Scoring

The score is the net value of the dispatch over the whole horizon, summed hour by hour.

Each hour, total supply is the sum of generator outputs. Demand served is the smaller of supply and demand, and it earns the energy price per megawatt-hour.

Any demand that supply fails to cover is unserved energy and is charged the value-of-lost-load penalty per megawatt-hour, which is far larger than any generator cost, so blackouts are very costly.

Any supply beyond demand is over-generation and is charged the spill penalty per megawatt-hour.

Every generator is charged its marginal cost for the energy it produces. The hourly net is revenue minus generation cost minus unserved and spill penalties, and the score is the sum across the horizon. Each level publishes a minimum_score that a good dispatch is expected to reach.
