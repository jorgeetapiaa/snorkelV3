# Samurai Duel Solvers

Write solver scripts in /app for the seeded samurai duel gauntlet simulator under /app/src. Combat rules and the HTTP API are in /app/docs, and do not modify anything under /app/src or /app/package.json.

Implement /app/solver.mjs for level 1 and /app/solver2.mjs for level 2. Each runs as node /app/solverN.mjs <base_url> on a fresh seeded run and should finish with status complete at a final score of at least 4650 on level 1 and 9750 on level 2.
