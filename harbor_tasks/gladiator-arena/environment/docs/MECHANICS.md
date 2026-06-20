# Combat Mechanics

## Stats

Each gladiator has five stats derived from its roster base stats and level with a fixed conditioning value, so stats depend only on the roster entry and level. Vigor is the maximum hit points, power drives technique damage, guard reduces incoming damage, speed sets base initiative, and the stamina pool is derived from grit. Damage uses the attacker's power against the defender's guard.

## Stamina and initiative

Every technique has a stamina cost. Throwing a technique spends its cost; a gladiator can still throw a technique while short on stamina, but the blow is fatigued and deals half damage. Bracing recovers a fraction of maximum stamina and guards for the round, halving the damage taken that round. Current stamina also adds to effective speed, so a winded fighter is slower and a braced, recovered fighter can reclaim the initiative. Within an attack round both sides act and the higher effective speed strikes first.

## Damage

Damage uses the standard formula from level, technique power, and the relevant power and guard stats, then applies the signature style bonus (1.25x when the technique weapon matches the gladiator's signature weapon), the weapon-versus-armor multiplier, a critical hit (1.5x at a one-in-sixteen rate), any fatigue or brace halving, and a damage roll between 85 and 100 percent.

## Weapon and armor

There are three weapon types and three armor classes forming a triangle: slash beats light armor, pierce beats heavy armor, and blunt beats medium armor, and each of those weapons is resisted by the armor its counterpart beats. The full multiplier table lives in src/game/data/styles.mjs.

## Opponent behaviour

The opponent braces to recover when it is winded, and otherwise throws the technique with the highest estimated damage against the active gladiator, breaking ties by technique slot order. The opponent does not switch. Defeated opponents are replaced by the next, stronger opponent in the gauntlet until the run is cleared or the troupe is wiped.

## Bouts and recovery

When the active gladiator is knocked out and other troupe members remain, the run enters a pending state where the next action must be a switch; that replacement switch does not let the opponent attack. Between bouts the surviving troupe recovers a fraction of maximum vigor and refills stamina to full. Knocked-out gladiators are not revived.
