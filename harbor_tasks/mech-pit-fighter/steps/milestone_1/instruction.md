Write solver files in /app for the Node.js 22 ESM mech pit fighter combat simulator under /app/src. A seeded run is initialized before the solver is invoked with: node /app/solver.mjs <base_url>. Leave /app/src and /app/package.json unchanged.

You pilot a lance of mechs through a tournament gauntlet, fighting enemy mechs one bout at a time. You drive the run over the HTTP API: GET /state returns the full lance and the current enemy with their chassis classes, specialty weapon classes, levels, stats, heat, armor, structure, and weapon loadouts, and POST /action takes one turn. An action is a JSON object whose type is fire, vent, twist, or switch. A fire shoots the active mech's weapon at the given integer index, a switch makes the lance mech at the given index active, a vent sheds heat and guards for the round, and a twist restores armor and guards for the round; vent and twist ignore the index. Each turn the enemy also acts, the higher effective gyro firing first, and wrecking an enemy advances to the next, tougher one. Between bouts the surviving lance repairs some structure, refits armor to full, and vents all heat. When your active mech is wrecked you must send a switch action to bring in a replacement before doing anything else. The run ends when your whole lance is wrecked or the final enemy is wrecked, and the score persists either way.

Combat couples a heat economy to initiative and a two-layer hull to defense: firing a weapon adds heat, heat dissipates a little each turn, and crossing the heat cap forces a shutdown where the mech can only vent or switch out until it reboots. Running hot also lowers effective gyro. Incoming fire hits armor before structure, twisting restores armor and halves the damage taken that round, and structure only repairs between bouts. Damage also depends on a small weapon-versus-chassis triangle and a specialty targeting bonus. The mechanics and scoring are documented in /app/docs, the weapon-chassis chart, weapon catalogue, and mech roster live under /app/src/game/data, and the action and state shapes are in /app/schemas. The action payload is:

```json
{
  "type": "fire",
  "index": 0
}
```

The seeded run is already started, so the solver should read /state rather than starting a new game. Passing runs end with status complete.

For this milestone, implement /app/solver.mjs for level 1, an eight-bout gauntlet with a lance of three. Play well enough using heat management, weapon-chassis matchups, armor twists, and switching that the final score reported in /state is at least 4200.
