Write solver files in /app for the Node.js 22 ESM wizard duel combat simulator under /app/src. A seeded run is initialized before the solver is invoked with: node /app/solver.mjs <base_url>. Leave /app/src and /app/package.json unchanged.

You command a coven of mages dueling a gauntlet of challengers one bout at a time. You drive the run over the HTTP API: GET /state returns the full coven and the current challenger with their wards, specialty elements, levels, stats, mana, and spellbooks, and POST /action takes one turn. An action is a JSON object whose type is cast, channel, meditate, or switch. A cast uses the active mage's instant spell at the given integer index, a channel commits the heavy spell at the given index, a switch makes the coven member at the given index active, and a meditate restores mana and guards for the round and ignores the index. Each turn the challenger also acts, the higher effective focus weaving first, and defeating a challenger advances to the next, tougher one. Between bouts the surviving coven recovers some vitality and refills mana. When your active mage falls you must send a switch action to bring in a replacement before doing anything else. The run ends when your whole coven falls or the final challenger is defeated, and the score persists either way.

Combat couples a mana economy to initiative: heavier spells cost more mana, casting an instant spell without enough mana lands a miscast that deals half damage and recoils onto the caster, meditating restores mana and halves the damage taken that round, and current mana raises effective focus. Channeling is the heavy play: a channeled spell forfeits initiative and resolves last in the turn for big damage, but if its caster takes at least interrupt_fraction of maximum vitality in damage that turn the channel is interrupted and the mana is wasted, so a burst can break a channel. Damage also depends on a small element-versus-ward triangle and a specialty mastery bonus. The mechanics and scoring are documented in /app/docs, the element-ward chart, spell catalogue, and mage roster live under /app/src/game/data, and the action and state shapes are in /app/schemas. The action payload is:

```json
{
  "type": "cast",
  "index": 0
}
```

The seeded run is already started, so the solver should read /state rather than starting a new game. Passing runs end with status complete.

For this milestone, implement /app/solver.mjs for level 1, an eight-challenger gauntlet with a coven of three. Play well enough using mana management, element-ward matchups, channeling, interrupts, and switching that the final score reported in /state is at least 4200.
