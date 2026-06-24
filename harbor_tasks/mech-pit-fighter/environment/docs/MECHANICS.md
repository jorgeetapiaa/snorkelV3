# Combat Mechanics

## Stats

Each mech has six stats derived from its roster base stats and tonnage level with a fixed refit value, so stats depend only on the roster entry and level. Structure is the underlying hit points, armor is a front-facing pool that soaks damage before structure, firepower drives weapon damage, plating reduces incoming damage, gyro sets base initiative, and the heat capacity is derived from cooling. Damage uses the attacker's firepower against the defender's plating.

## Heat and initiative

Every weapon adds heat when fired. Heat dissipates by a fraction of the heat capacity each turn for every mech, including benched ones. If a mech's heat reaches its capacity it overheats and shuts down: while shut down it cannot fire and may only vent or switch out. Venting sheds a large amount of heat, reboots the mech, and guards for the round. Current heat also lowers effective gyro, so a mech running hot is slower on the trigger and likely to act last. A benched mech reboots on its own as it cools, but the mech in the pit must vent to reboot, so overheating in the pit costs a turn. Within a fire exchange both sides act and the higher effective gyro fires first.

## Armor and structure

Damage lands on the active mech's armor facing first. Armor absorbs damage point for point until it is stripped, after which the overflow reduces structure. A mech is wrecked when its structure reaches zero. Twisting presents a fresh facing, restoring a fraction of maximum armor and guarding for the round (halving the damage taken that round). Armor is also refit to full between bouts, but structure only repairs partially between bouts and never mid-bout, so protecting structure with armor and twists is how a mech survives a long gauntlet.

## Damage

Damage uses the standard formula from level, weapon damage, and the relevant firepower and plating stats, then applies the targeting-computer bonus (1.25x when the weapon's class matches the mech's specialty), the weapon-versus-chassis multiplier, a critical hit (1.5x at a one-in-sixteen rate), the guard halving when the defender vented or twisted that round, and a damage roll between 85 and 100 percent. The result is dealt to armor first and then structure.

## Weapon and chassis

There are three weapon classes and three chassis classes forming a triangle: ballistic punches through heavy chassis, energy melts light chassis, and missile saturates medium chassis, and each of those weapon classes is shrugged off by the chassis its counterpart cracks. The full multiplier table lives in src/game/data/chassis.mjs.

## Enemy behaviour

The enemy reboots when shut down, vents when it is running too hot, and otherwise fires the weapon with the highest estimated damage against the active mech, breaking ties by weapon slot order. The enemy does not switch and does not twist. Wrecked enemies are replaced by the next, stronger mech in the gauntlet until the run is cleared or the lance is wrecked.

## Bouts and recovery

When the active mech is wrecked and other lance mechs remain, the run enters a pending state where the next action must be a switch; that replacement switch does not let the enemy fire. Between bouts the surviving lance repairs a fraction of maximum structure, refits armor to full, and vents all heat. Wrecked mechs are not recovered.
