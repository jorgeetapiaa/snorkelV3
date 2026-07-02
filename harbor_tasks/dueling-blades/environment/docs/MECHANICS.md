# Combat Mechanics

## Stats

Each fencer has five stats derived from its roster base stats and level with a fixed conditioning value, so stats depend only on the roster entry and level. Vitality is the maximum hit points, finesse drives touch damage, defense reduces incoming damage, speed sets base initiative, and the composure pool is derived from endurance. Damage uses the attacker's finesse against the defender's defense.

## Composure and initiative

Every blade action has an effort cost. Lunging spends its cost; a fencer can still lunge while short on composure, but the touch is fatigued and deals half damage. Parrying recovers a fraction of maximum composure and guards for the round, halving the damage taken that round. Current composure also adds to effective tempo, so a winded fencer is slower and a parried, recovered fencer can reclaim the initiative. Within a lunge-versus-lunge exchange both sides act and the higher effective tempo strikes first.

## Damage

Damage uses the standard formula from level, blade power, and the relevant finesse and defense stats, then applies the signature style bonus (1.25x when the blade action's line matches the fencer's signature line), the line-versus-stance multiplier, a critical hit (1.5x at a one-in-sixteen rate), any fatigue or guard halving, the riposte bonus when applicable, and a damage roll between 85 and 100 percent.

## Lines and stances

There are three attack lines and three defensive stances forming a triangle: thrust beats octave, cut beats quarte, and feint beats sixte, and each of those lines is resisted by the stance its counterpart beats. The full multiplier table lives in src/game/data/lines.mjs.

## Parry reads and ripostes

A parry names a stance. If the chosen parry stance resists the opponent's attacking line that exchange, the parry reads the blade cleanly: the incoming touch is negated entirely and the parrying fencer earns a riposte. A fencer holding a riposte who lunges on the next exchange strikes first regardless of tempo and deals a 1.5x riposte bonus; the riposte is spent by that lunge or cleared if the fencer switches out. A parry that does not read the line still recovers composure and guards, halving the incoming touch.

## Opponent behaviour

The opponent parries in its home stance to recover when it is winded, and otherwise lunges with the blade action of highest estimated damage against the active fencer, breaking ties by blade slot order. The opponent does not switch. Defeated opponents are replaced by the next, stronger opponent in the gauntlet until the run is cleared or the squad is wiped.

## Bouts and recovery

When the active fencer falls and other squad members remain, the run enters a pending state where the next action must be a switch; that replacement switch does not let the opponent attack. Between bouts the surviving squad recovers a fraction of maximum vitality and refills composure to full. Fallen fencers are not revived.
