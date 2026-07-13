# Mechanics

## The run

A level fixes a number of raids and the ordered roster of enemies. The colony carries its castes, its chambers, and its queen across the whole run. Before each raid the colony may spend forage to dig chambers and spend food to raise brood, and then it advances to fight the current raid. Repelling a raid earns score, forage, and food; losing the queen or being overrun ends the run. The per-level configuration lives in src/game/levels.mjs.

## Chamber tree

Chambers are organised into three galleries, fortress, chemical, and network, each a path of three depths. A depth-two chamber requires at least one level in its gallery's depth-one chamber, and a depth-three chamber requires its gallery's depth-two chamber. The tree is gated by a specialization lock-out: the moment the colony digs any level of a depth-two or depth-three chamber, that gallery becomes its specialization and the deeper chambers of the other two galleries are sealed for the rest of the run. Every gallery's depth-one chamber stays available, so a colony can dip shallowly into all three galleries but can only go deep down one.

Digging a chamber costs more for each level already held: taking a chamber from level L to level L+1 costs L+1 forage, so pouring forage into a single chamber yields steeply diminishing value and spreading across chambers and brood is more efficient. Fortress chambers add armor, damage reduction, and unit toughness. Chemical chambers add flat colony damage, damage equal to a percentage of the raid's maximum health each round, and a flat damage-over-time that ignores armor. Network chambers add initiative, an extra-strike multiplier, and an opening burst. The exact per-level effects are in src/game/data/chambers.mjs and are reported in the state.

## Castes and the queen

Food gathered between raids is spent to raise brood. Foragers drive the economy but do not fight: forage income scales with the square root of the forager count, so forage has diminishing returns, and food income has a flat base. Soldiers are the colony's damage and the front line that absorbs casualties. Majors are expensive but spawn soldiers back into the line mid-battle, buff the colony's offense, and shield the queen. A colony that neglects any caste falters. The caste costs and roles are in src/game/data/castes.mjs.

The queen is a single protected entity with her own health pool, not a caste count. She does not fight, but the run ends the instant her health reaches zero. Between raids that are repelled she recovers a fixed amount of health up to her maximum.

Food does not carry over cleanly. After each repelled raid the food already in storage first spoils by the level's spoilage fraction, then the raid's food income is added, and finally a granary storage cap discards any surplus, so hoarding food across raids is wasteful and forage is never subject to spoilage.

## How a raid resolves

Each raid is one of three archetypes drawn from the seed. Beetles are powerful attackers whose heavy blows deal extra damage, making fortress defenses important. Swarms punish a colony that acts after them with an amplified rush, which makes network initiative especially valuable. Termites have a large health pool and reinforced armor against ordinary attacks, while chemical percentage damage and damage-over-time still bypass that armor. A raid is described in aggregate by its health, the damage it deals to the colony each round, its armor, and its speed.

A raid runs in rounds up to the round cap. Each round the faster side acts first, decided by the colony's initiative against the raid's speed. The colony's offense is its soldier count times per-soldier attack times the extra-strike multiplier times the major buff, reduced by the raid's armor, plus the percentage and damage-over-time which ignore armor and plus the opening burst on the first round. The raid's attack, reduced by the colony's damage reduction and armor, becomes a casualty pool that removes units, soldiers first and then the majors that guard the throne; once both soldiers and majors are gone the leftover pool strikes the queen's health directly, while foragers stay deep in the tunnels and take no combat losses. At the end of each round majors spawn soldiers back toward the raid's starting count. The raid is repelled when the enemy health reaches zero while the queen still lives; if the queen's health hits zero the colony is lost, and if the round cap passes with the enemy still standing the colony is overrun. The full resolution lives in src/game/combat.mjs.
