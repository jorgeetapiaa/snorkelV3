# Mechanics

## The gauntlet

A level fixes the platoon the player commands and the ordered gauntlet of enemy vehicles. The platoon carries its tanks across the whole skirmish, one tank engaging at a time as the active tank. Destroying the current enemy advances to the next; between engagements every surviving tank repairs a fraction of its health and is partly resupplied with ammunition. The run ends when the whole platoon is knocked out, when an engagement drags past the turn cap, or when the last enemy is destroyed, and the score persists either way. The per-level configuration lives in src/game/levels.mjs.

## Tanks and the platoon

Each tank has a hull armor value, which is its exposed profile in the open, and a thicker turret armor value, which is all the enemy can hit while the tank is hull-down. It has a gun penetration and separate armor-piercing and high-explosive damage, an accuracy, optics that improve spotting, a gun cooldown in turns between shots, and a limited load of AP, HE, and smoke rounds. The platoon mixes classes: an all-round medium, a heavy with the armor and penetration to trade frontally but a slow gun, and a fast, sharp-eyed scout whose weak gun cannot crack heavy frontal plate. The class stats are in src/game/data/tanks.mjs.

## Firing, penetration, and armor facing

A shot first rolls to hit. The active tank's hit chance rises with a steadied aim from spotting and falls with the target's concealment; the enemy's hit chance against the active tank falls with the tank's concealment and rises while it is flanking in the open. On a hit, armor-piercing rounds compare the gun's penetration to the armor faced: a clean penetration deals full damage, a marginal one deals half, and anything less bounces for nothing. High-explosive rounds ignore most armor and are devastating against soft or thinly plated targets but are soaked by heavy plate, and armor-piercing rounds over-penetrate soft targets for reduced effect. By default a shot strikes the enemy's frontal armor; maneuvering to a flank puts shots into the far thinner side armor, at the cost of breaking cover. The exact formulas and constants are in src/game/combat.mjs and are reported in the state under combat_model.

## Stances, concealment, and spotting

Taking a hull-down position raises the tank's concealment and means return fire strikes its turret rather than its hull, so a hull-down tank behind good turret armor shrugs off guns that would punch through its hull. Firing reveals the tank through its muzzle flash and lowers its concealment for that exchange. Popping smoke hides the tank and blocks line of sight both ways, so no one fires through it for a couple of turns. Flanking means moving in the open, which drops concealment and lets the enemy hit more easily while the maneuver is underway. Spotting reveals a concealed enemy, lowering its concealment so it can be hit reliably, and steadies the next shot; the scout's optics make it the best spotter.

## Ammunition and switching

Each tank carries limited AP, HE, and smoke, replenished only partly between engagements, so ammunition is a resource to spend deliberately. The gun cannot fire again until its cooldown elapses, so heavy guns spend some turns reloading. When the active tank is knocked out the player must rotate a live tank to the front before doing anything else, and a tank may be switched to the front at any time to bring the right gun or armor to bear or to pull a damaged tank out of the line. The turn resolution lives in src/game/index.mjs.
