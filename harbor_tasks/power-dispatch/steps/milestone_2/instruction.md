Add /app/solver2.mjs for the power dispatch simulator. Keep using the same server API and schedule payload shape from the previous milestone, and leave /app/src and /app/package.json unchanged.

This solver targets level 2, a regional balancing area with solar and wind, a large slow-ramping nuclear baseload, a mid-cost combined-cycle gas unit, and a fast gas peaker over a 24 hour horizon. Dispatch the larger fleet cost-effectively while covering demand so the net score reported in /state is at least 174000.
