These files are intentionally misleading:
- /app/logs/decoy_log.txt: contains a fake "Run Z" and dramatic commentary.
  The real puzzle state evolution is defined ONLY by /app/game_log.txt.
  The verifier will explicitly check that solutions do NOT incorporate Run Z
  into any outputs (routes, stats, band windows, or anomalies).
Agents that trust everything in /app/logs/ at face value will fail.
