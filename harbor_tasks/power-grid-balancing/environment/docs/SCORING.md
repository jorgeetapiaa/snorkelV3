# Scoring Model

Each hidden scenario is played with the same submitted strategy. Served load earns balance points, renewable and hydro dispatch earn bonuses, and intervals without load shedding earn a clear bonus.

Thermal and gas dispatch incur marginal costs. Storage cycling incurs a small wear cost. Shed load applies a large penalty. The final score is the sum of all scenario scores in the seeded tournament.

The public state includes forecasts and asset limits, but not the hidden renewable realizations before submission.
