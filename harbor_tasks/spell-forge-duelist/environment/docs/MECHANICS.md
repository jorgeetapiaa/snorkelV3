# Mechanics

## The gauntlet

A level fixes a number of bouts and the ordered roster of challengers the mage faces. The mage carries a single pool of health across the whole gauntlet. Before each bout the mage forges a spellbook; then the bout is resolved automatically. Defeating a challenger advances to the next, tougher one; between bouts the mage recovers a fixed fraction of its maximum health. The run ends when the mage is defeated or the final challenger falls, and the score persists either way. The per-level configuration lives in src/game/levels.mjs.

## Forging a spellbook

A spellbook is an ordered list of spells, at most book_size of them. Each spell is one base rune plus at most max_mods distinct modifier runes. The book is submitted with a forge action and stays in place until it is forged again, so it can be reused or replaced between bouts. The full rune catalogue is also reported in the state and lives in src/game/data/runes.mjs.

A base rune sets a spell's element, its raw power, its mana cost, and its cooldown in rounds. Light bases are cheap and recharge every round; heavy bases hit far harder but cost more mana and sit on a longer cooldown. The neutral force base ignores elemental resistance and never triggers reactions.

Modifier runes add mana cost and change behaviour. amplify raises power. pierce ignores the target's armor and softens its elemental resistance toward neutral. hasten shortens the cooldown by one round. kindle makes every hit apply the base element's lingering status. twin makes the spell strike twice in one cast, each strike at reduced power, giving two chances to lay auras and trigger reactions. Carrying amplify and twin on the same spell makes it unstable and cuts its total power; carrying pierce and kindle together focuses the brand for a small power bonus and a longer status. The exact multipliers and mana costs are in src/game/data/runes.mjs.

## Elements, auras, and reactions

There are three reactive elements, fire, frost, and storm, plus the neutral force. Whenever a non-neutral spell lands it leaves an aura of its element on the target for a few rounds. When a different reactive element then lands while an aura is present, the aura is consumed and a reaction fires: the incoming hit is multiplied by the reaction's burst, and two of the three pairings also inflict a lingering status. Fire and frost react as vaporize, a large burst. Storm and fire react as overload, a burst plus a burn. Frost and storm react as superconduct, a burst plus a shock. A hit of the same element as the current aura does not react and simply refreshes the aura. The reaction table and status definitions are in src/game/data/elements.mjs and are also reported in the state.

## Statuses

Burn deals a fixed fraction of its triggering hit as damage at the start of each of the target's rounds while it lasts. Chill reduces the target's effective speed while active, which can flip the turn order. Shock raises all damage the target takes while active. A status can come from a reaction or from a kindle modifier, and reapplying it refreshes its duration.

## How a duel resolves

Each challenger has health, armor, a speed, a per-element resistance multiplier, and its own attack. A challenger is weak to one reactive element, meaning it takes extra damage from it, resistant to another, meaning it takes less, and neutral to the third; force damage ignores these multipliers entirely.

A duel runs in rounds up to the round cap. At the start of every round the target's burn ticks, statuses and auras count down, cooldowns count down, and the mage regains mana up to its maximum. Then the two sides act in order of effective speed, the faster acting first, with the mage winning ties. When the mage acts it looks at its book in order and takes the first spell that is off cooldown; if that spell's mana cost is within the current mana it is cast, otherwise the mage channels instead and simply regains extra mana that round. Casting puts the spell on cooldown and spends its mana. A cast resolves its strikes in order against the challenger.

Each strike computes damage from the spell's per-strike power: the target's resistance to that element is applied, then the target's armor is subtracted as a flat amount, then any reaction burst multiplies the result, and finally shock, if active, raises it. pierce removes the armor step and moves the resistance multiplier halfway back toward neutral for that strike. A challenger attacks its target for its attack power reduced by the mage's armor on the rounds its own attack is ready. The duel ends the moment either side's health reaches zero; if the round cap is reached first, the mage is judged to have failed to close out the bout. The full resolution lives in src/game/duel.mjs.
