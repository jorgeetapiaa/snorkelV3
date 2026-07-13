# Limited Forge Arena Rulebook

An arena scenario contains one mage, an ordered challenger roster, recovery rules, and a forge budget shared by the full gauntlet. The mage begins at maximum health. Health carries between bouts, followed by recovery equal to the floored recovery fraction of maximum health. Recovery cannot raise health above the maximum.

A schedule has one entry for every bout. A non-null book equips a newly forged ordered spellbook and consumes one forge. A null book keeps the previously equipped book. The opening entry therefore needs a book, and later replacements must fit within the scenario forge limit.

## Duel order

Each bout resets mana, spell cooldowns, elemental auras, and statuses. At the start of a round, burn deals damage, durations and cooldowns decrease, and the mage regenerates mana. Speed then determines turn order, with the mage winning ties. Chill lowers challenger speed while it is active.

On a mage turn, the first spell in book order whose cooldown is zero is selected. If the mage cannot pay that spell's mana cost, no later spell is considered and the mage channels to regenerate mana. Otherwise the spell is cast, its mana is spent, and its cooldown starts. This makes spellbook order part of the plan.

Challenger attacks deal attack power minus mage armor, with a minimum of one damage. A challenger attacks whenever its attack cooldown reaches zero. The bout ends immediately when either side reaches zero health. Failing to win before the round cap stalls the campaign.

## Spell damage

Elemental damage is multiplied by the matching challenger resistance before armor is subtracted. Force ignores elemental resistance. Pierce ignores armor and moves an elemental resistance multiplier halfway toward 1. Damage is floored after reaction and shock multipliers, with a minimum of one before those multipliers.

Fire, frost, and storm hits leave a three-round aura. A different reactive element consumes the aura. Fire plus frost produces a 1.8 damage burst. Fire plus storm produces a 1.5 burst and three rounds of burn. Frost plus storm produces a 1.4 burst and two rounds of shock. Burn deals 35 percent of its triggering hit each round, shock raises incoming damage by 30 percent, and chill lowers speed by 4.

## Campaign result

Every victory adds the challenger's bounty. The final score is total collected bounty plus remaining mage health. The replay implementation in /app/src/arena/gauntlet-replay.mjs is the authoritative deterministic engine.
