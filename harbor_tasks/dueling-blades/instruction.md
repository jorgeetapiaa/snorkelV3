Write /app/solver.mjs for the Node.js 22 ESM fencing duel simulator under /app/src. A seeded run is initialized before the solver is invoked with: node /app/solver.mjs <base_url>. Leave /app/src and /app/package.json unchanged.

You control a squad of fencers dueling a gauntlet of opponents one bout at a time. You drive the run over the HTTP API: GET /state returns the full squad and the current opponent with their defensive stance, signature line, levels, stats, composure, and blade actions, and POST /action takes one exchange. An action is a JSON object whose type is lunge, parry, or switch, with an integer index. A lunge uses the active fencer's blade action at the given index, a parry guards in the stance at the given index (0 quarte, 1 sixte, 2 octave) and recovers composure, and a switch makes the squad member at the given index active. Each exchange the opponent also acts, the higher effective tempo going first, and defeating an opponent advances to the next, tougher one. Between bouts the surviving squad recovers some vitality and refills composure. When your active fencer falls you must send a switch action to bring in a replacement before doing anything else. The run ends when your whole squad falls or the final opponent is defeated, and the score persists either way.

Combat couples a composure economy to initiative: heavier blade actions cost more composure, lunging without enough composure lands a weakened touch, parrying restores composure and halves the damage taken that round, and current composure raises effective tempo. A parry that reads the opponent's attacking line, meaning the parry stance resists that line, negates the touch entirely and earns a riposte that strikes first and hits harder on your next lunge. Damage also depends on a line-versus-stance triangle and a signature-line style bonus. The mechanics and scoring are documented in /app/docs, the line-stance chart, blade catalogue, and fencer roster live under /app/src/game/data, and the action and state shapes are in /app/schemas. The action payload is:

```json
{
  "type": "lunge",
  "index": 0
}
```

The seeded run is already started, so the solver should read /state rather than starting a new game. Play well enough using composure management, line-versus-stance matchups, parry reads, and switching that the run ends with status complete and the final score reported in /state is at least 9750.
