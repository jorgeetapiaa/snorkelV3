# Dispatch Constraints

A dispatch schedule assigns an integer megawatt output to every generator for each hour of the horizon. A schedule is only accepted when it satisfies every constraint below; an infeasible schedule is rejected and not scored.

## Capacity

Each hourly output must be between 0 and the generator capacity.

## Ramp-up

A generator cannot raise its output between consecutive hours by more than its ramp_up limit. The output before the first hour is the generator init_output. Ramping down is unrestricted, so a generator may drop to any lower output, including zero, in a single hour.

## Renewable availability

Renewable generators publish an hourly availability ceiling. Their output in a given hour cannot exceed that hour's availability. Renewables have zero marginal cost, and unused renewable headroom is simply curtailed at no charge.

## Notes

Baseload generators are cheap but ramp slowly, so they cannot chase a sharp demand swing on their own. Fast generators can ramp quickly but are expensive. Meeting a steep demand ramp therefore requires planning which units carry the load through each part of the day.
