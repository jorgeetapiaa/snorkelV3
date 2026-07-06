# Duel Mechanics

## Stats

Each duelist has five stats derived from its roster base stats and level with a fixed conditioning value, so stats depend only on the roster entry and level. Vitality is the maximum hit points, might drives strike damage, guard reduces incoming damage, speed sets base initiative, and the ki pool is derived from spirit. Damage uses the attacker's might against the defender's guard.

## Stances

Every strike is thrown from one of three stances, high, mid, or low, and every guard is held in one of those stances. A duelist is committed to a stance for the round: the stance of the form it strikes with, the stance it guards in, or its previous stance if it breathes. The stances form a triangle: high beats mid, mid beats low, and low beats high. A strike thrown from a stance that beats the stance the defender is committed to lands for extra damage, a strike into the same stance is neutral, and a strike into the stance that beats it is turned aside for reduced damage. The multiplier table lives in src/game/data/stances.mjs.

## Ki and initiative

Every form has a ki cost. Striking spends its cost; a duelist can still throw a form while short on ki, but the strike is rushed and deals half damage. Guarding recovers some ki and breathing recovers more. Current ki also adds to effective tempo, so a duelist low on ki is slower and one that has recovered can reclaim the initiative. When both sides strike in the same round the higher effective tempo strikes first.

## Damage

Damage uses the standard formula from level, form power, and the relevant might and guard stats, then applies the school style bonus (1.25x when the form's stance matches the duelist's school), the stance-triangle multiplier, a critical hit (1.5x at a one-in-sixteen rate), any rushed halving, and a damage roll between 85 and 100 percent.

## Guarding, parries, and the riposte

Guarding halves the damage of a strike that lands that round. When the stance guarded beats the stance of the incoming strike the strike is parried: it is turned aside by the stance triangle and reduced further by the guard, and the guarding duelist immediately answers with a riposte, a counter-strike with its best form at a bonus multiplier. Breathing raises no guard, so a duelist caught breathing takes extra damage from a strike that round.

## Opponent behaviour

The challenger breathes to recover when it is too low on ki to strike, and otherwise throws the form with the highest estimated damage against the active duelist, breaking ties by form slot order. The challenger does not guard or switch. Defeated challengers are replaced by the next, stronger challenger in the gauntlet until the run is cleared or the dojo is wiped.

## Duels and recovery

When the active duelist is defeated and other dojo members remain, the run enters a pending state where the next action must be a switch; that replacement switch does not let the challenger strike. Between duels the surviving dojo recovers a fraction of maximum vitality, refills ki to full, and resets to the mid stance. Defeated duelists are not revived.
