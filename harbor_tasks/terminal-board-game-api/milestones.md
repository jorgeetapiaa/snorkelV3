1. Design game board and API skeleton: expose createGame, placeShips, fireShot; provide health/register/create/join/get-game endpoints with JSON responses.
2. Implement game logic and rules with persistence: enforce board/fleet constraints and turn rules, create SQLite schema at /app/data/games.db, and pin dependencies.
3. Add interactive user features: complete placement/shooting lifecycle, persist shot history, expose /scores and /games/:gameId/history, and update scores at game end.
