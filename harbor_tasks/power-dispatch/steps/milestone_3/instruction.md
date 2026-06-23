Add /app/solver3.mjs for the power dispatch simulator. Keep using the same server API and schedule payload shape from the earlier milestones, and leave /app/src and /app/package.json unchanged.

This solver targets level 3, a national grid day with solar and wind, two slow baseload units, a mid-cost gas unit, and a fast peaker over a 24 hour horizon. Plan the ramps ahead so cheap baseload carries as much load as possible and expensive peaking is used only when needed, covering demand so the net score reported in /state is at least 272000.
