# Combat Mechanics

## Stats

Each ship has five stats derived from its roster base stats and rate level with a fixed fitting-out value, so stats depend only on the roster entry and level. Hull is the maximum hit points, gunnery drives battery damage, timbers reduce incoming damage, helm sets base initiative, and the crew pool is derived from discipline. Damage uses the attacker's gunnery against the defender's timbers.

## Crew and initiative

Every battery has a crew cost. Firing a battery spends its cost; a ship can still fire a battery while short-handed, but the volley is ragged and deals half damage. Bracing rallies a fraction of maximum crew and battens down for the round, halving the damage taken that round. Current crew also adds to effective helm, so a short-handed ship is slower to come about and a braced, re-crewed ship can reclaim the initiative. Within a fire round both sides act and the higher effective helm fires first.

## The weather gage

The weather gage is the upwind position, and it is the central positional advantage of the duel. A maneuver action comes about and seizes the gage for the ship that takes it, spending a little crew and the turn. The ship that holds the gage works its sails first (a flat bonus to effective helm for the turn-order check), rakes the enemy for a damage bonus when it fires, and is a harder target while it holds the wind, so volleys aimed at the gage holder land for less. A duel starts with the gage neutral, and seizing it does not by itself deal damage, so the gage is held by spending tempo rather than trading broadsides.

## Damage

Damage uses the standard formula from level, battery power, and the relevant gunnery and timbers stats, then applies the gun-deck specialty bonus (1.25x when the battery's shot family matches the ship's specialty), the shot-versus-rate multiplier, a critical hit (1.5x at a one-in-sixteen rate), any ragged-crew or brace halving, the weather-gage raking bonus when the firing ship holds the gage, the leeward reduction when the defender holds the gage, and a damage roll between 85 and 100 percent.

## Shot and rate

There are three shot families and three hull rates forming a triangle: round shot cracks heavy hulls, bar shot dismasts medium hulls, and grape shot shreds light hulls, and each of those shot families is shrugged off by the hull rate its counterpart cracks. The full multiplier table lives in src/game/data/shots.mjs.

## Enemy behaviour

The enemy rallies its crew when short-handed, contests the weather gage when the player has seized it (but never two turns in a row, so it always returns to firing), and otherwise fires the battery with the highest estimated damage against the lead ship, breaking ties by battery slot order. The enemy does not switch. Sunk enemies are replaced by the next, stronger ship in the gauntlet until the run is cleared or the squadron is wiped.

## Duels and recovery

When the lead ship is sunk and other squadron ships remain, the run enters a pending state where the next action must be a switch; that replacement switch does not let the enemy fire. Between duels the surviving squadron repairs a fraction of maximum hull and re-crews to full, and the weather gage resets to neutral. Sunk ships are not recovered.
