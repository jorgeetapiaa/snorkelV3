Write solver files in /app for the Node.js 22 ESM tank-platoon skirmish simulator under /app/src. Each solver is invoked against its own fresh seeded run with: node /app/solver.mjs <base_url>. Leave /app/src and /app/package.json unchanged.

You command a platoon of tanks through a gauntlet of enemy vehicles, one engagement at a time, and you drive the run over the HTTP API: GET /state returns your platoon, the active tank, the current enemy, the roster ahead, and the combat model, and POST /action takes one action for the active tank. The action type is one of fire_ap, fire_he, smoke, hull_down, flank, spot, or switch, and a switch also carries the index of the tank to bring to the front. After your action the current enemy returns fire. Destroying an enemy advances to the next, tougher one; between engagements your surviving tanks repair some health and are partly resupplied. When the active tank is knocked out you must switch to a live tank before doing anything else. The run ends when the whole platoon is lost or the last enemy is destroyed, and the score persists either way.

Gunnery turns on penetration and armor facing. An armor-piercing shot only hurts a target if the gun out-penetrates the armor it strikes: a clean penetration deals full damage, a marginal one half, and a bounce nothing, and shots hit the enemy's thick front unless you flank for its soft side. High explosive ignores most armor and tears through soft targets like infantry but is soaked by heavy plate. Going hull-down presents only your turret and raises your concealment, so a well-armored turret shrugs off guns that would gut your hull; spotting reveals a hidden enemy so you can hit it; smoke blocks fire both ways for a couple of turns; and each tank carries a limited load of rounds. The mechanics and scoring are documented in /app/docs, the tank templates and enemy model live in /app/src/game/data, and the action and state shapes are in /app/schemas. The action payload is:

```json
{
  "type": "fire_ap"
}
```

The seeded run is already started when a solver is invoked, so read /state rather than starting a new game. Passing runs end with status complete.

Write two solvers, one per skirmish, each reading /state to discover which level it is on. Implement /app/solver.mjs for level 1, an eight-engagement gauntlet, reaching a final score of at least 1600. Implement /app/solver2.mjs for level 2, an eleven-engagement gauntlet against a heavier enemy, reaching at least 2900. Each solver is run on its own as node /app/solverN.mjs <base_url> against a fresh seeded run of its level.
