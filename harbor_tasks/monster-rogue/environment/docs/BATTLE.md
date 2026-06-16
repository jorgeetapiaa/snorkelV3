# Battle Mechanics

## Stats

Each monster has six stats derived from its species base stats and level with a fixed individual value, so stats depend only on species and level. Hit points use the standard hit-point formula; the other five stats use the standard non-hit-point formula. Physical moves use the attacker's attack against the defender's defense, while special moves use special attack against special defense.

## Damage

Damage uses the standard formula from level, move power, and the relevant attack and defense stats, then applies same-type attack bonus (1.5x when the move type matches one of the user's types), the type effectiveness multiplier, a critical hit (1.5x at a one-in-sixteen rate), and a damage roll between 85 and 100 percent. A move whose type is fully resisted to zero deals no damage and applies no secondary effect.

## Type effectiveness

The full eighteen-type chart is used. A move can be doubly effective or doubly resisted against dual-type monsters, and some matchups deal no damage at all. The type chart lives in src/game/data/typechart.mjs.

## Turn order and status

Within a turn both sides choose a move and the faster battler acts first, using effective speed; paralysis halves speed and gives a one-in-four chance to lose the turn. Moves can inflict burn, poison, or paralysis with a listed chance, subject to type immunities. Burn halves physical damage and chips one sixteenth of maximum hit points each turn; poison chips one eighth each turn; both chips apply at end of turn. A switch uses the player's turn, after which the enemy attacks.

## Enemy behaviour

The enemy chooses the legal move with the highest estimated damage against the current player monster, breaking ties by move slot order. The enemy does not switch. Defeated enemies are replaced by the next, stronger enemy in the gauntlet until the run is cleared or the party is wiped.
