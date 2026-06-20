Write solver files in /app for the Node.js 24 ESM gladiator arena combat simulator under /app/src. A seeded run is initialized before the solver is invoked with: node /app/solver.mjs <base_url>. Leave /app/src and /app/package.json unchanged.

You control a troupe of gladiators fighting a gauntlet of opponents one bout at a time. You drive the run over the HTTP API: GET /state returns the full troupe and the current opponent with their armor, signature weapon, levels, stats, stamina, and techniques, and POST /action takes one turn. An action is a JSON object whose type is attack, brace, or switch. An attack uses the active gladiator's technique at the given integer index, a switch makes the troupe member at the given index active, and a brace recovers stamina and guards for the round and ignores the index. Each turn the opponent also acts, the higher effective speed going first, and defeating an opponent advances to the next, tougher one. Between bouts the surviving troupe recovers some vigor and refills stamina. When your active gladiator is knocked out you must send a switch action to bring in a replacement before doing anything else. The run ends when your whole troupe is knocked out or the final opponent is defeated, and the score persists either way.

Combat couples a stamina economy to initiative: heavier techniques cost more stamina, swinging without enough stamina lands a weakened blow, bracing restores stamina and halves the damage taken that round, and current stamina raises effective speed. Damage also depends on a small weapon-versus-armor triangle and a signature-weapon style bonus. The mechanics and scoring are documented in /app/docs, the weapon-armor chart, technique catalogue, and gladiator roster live under /app/src/game/data, and the action and state shapes are in /app/schemas. The action payload is:

```json
{
  "type": "attack",
  "index": 0
}
```

The seeded run is already started, so the solver should read /state rather than starting a new game. Passing runs end with status complete.

For this milestone, implement /app/solver.mjs for level 1, an eight-opponent gauntlet with a troupe of three. Play well enough using stamina management, weapon-armor matchups, and switching that the final score reported in /state is at least 4200.
