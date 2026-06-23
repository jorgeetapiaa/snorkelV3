# Wizard Duel Simulator

This repository contains a small HTTP simulator for a deterministic arcane combat gauntlet. A coven of mages duels a sequence of challengers one bout at a time. Each turn the active mage either casts an instant spell, channels a heavy spell, meditates to recover mana and guard, or swaps a fresh mage into the duel, and the challenger responds with its own choice.

Spellcraft couples a mana economy to initiative: heavier spells cost more mana, meditating rallies mana, and a mage's current mana raises its effective focus, so which mage weaves first can swing with the mana on hand. A small element-versus-ward triangle decides damage multipliers and a mage's specialty element adds a mastery bonus. The signature mechanic is channeling: a channeled spell forfeits initiative and resolves last in the turn, hitting far harder, but if the caster takes enough damage that turn the channel is interrupted and the mana is wasted, so a well-timed burst can break an enemy's nuke and a reckless channel can be punished.

The simulator is deterministic for a given level, seed, and sequence of actions: every accuracy check, damage roll, and critical hit is keyed to its position in the duel rather than drawn from a consumed stream, so a run is fully reproducible. A run is driven over the HTTP API. Runtime logs are diagnostic and the HTTP responses are the authoritative state.

The source under src/ is organised as follows: src/server.mjs is the HTTP layer, src/game/levels.mjs holds the per-level configuration, src/game/combat.mjs is the turn-resolution engine, src/game/stats.mjs holds the stat, mana, and damage formulas, src/game/data holds the element-ward chart, spell catalogue, and mage roster, and src/game/index.mjs builds and runs a gauntlet.
