Write solver files in /app for the Node.js 22 ESM naval duel combat simulator under /app/src. A seeded run is initialized before the solver is invoked with: node /app/solver.mjs <base_url>. Leave /app/src and /app/package.json unchanged.

You command a squadron of warships fighting a gauntlet of enemy ships one duel at a time. You drive the run over the HTTP API: GET /state returns the full squadron and the current enemy with their hull rate, specialty shot family, levels, stats, crew, and batteries, and POST /action takes one turn. An action is a JSON object whose type is fire, maneuver, brace, or switch. A fire action discharges the lead ship's battery at the given integer index, a maneuver comes about to seize the weather gage and ignores the index, a brace rallies the crew and battens down for the round and ignores the index, and a switch brings the squadron ship at the given index up to lead the line. Each turn the enemy also acts, the higher effective helm firing first, and sinking an enemy advances to the next, tougher one. Between duels the surviving squadron repairs some hull and re-crews. When your lead ship is sunk you must send a switch action to bring up a replacement before doing anything else. The run ends when your whole squadron is sunk or the final enemy is sunk, and the score persists either way.

Gunnery couples a crew economy to initiative: heavier loadouts cost more crew, firing without enough crew lands a ragged half-strength volley, bracing restores crew and halves the damage taken that round, and current crew raises effective helm. Damage also depends on a small shot-versus-rate triangle and a specialty-shot gun-deck bonus. The weather gage is the central positional edge: the ship that holds it fires first, rakes the enemy for extra damage, and is a harder target, and it is seized with a maneuver and contested by the enemy. The mechanics and scoring are documented in /app/docs, the shot-rate chart, battery catalogue, and ship roster live under /app/src/game/data, and the action and state shapes are in /app/schemas. The action payload is:

```json
{
  "type": "fire",
  "index": 0
}
```

The seeded run is already started, so the solver should read /state rather than starting a new game. Passing runs end with status complete.

For this milestone, implement /app/solver.mjs for level 1, an eight-ship gauntlet fought with a squadron of three. Play well enough using crew management, the weather gage, shot-rate matchups, and switching that the final score reported in /state is at least 4200.
